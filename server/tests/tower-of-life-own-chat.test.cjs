// Run after `yarn build`: node --test tests/tower-of-life-own-chat.test.cjs
//
// Every scene of Tower of Life and the mind puzzle, with their chat lost on each of their ticks: closed, or replaced by one
// that has nothing to do with them. The scene goes, nothing more of it comes and the other chat stays as it is. Ours: no
// public recording shows it. Real packets, every plugin and the real transcripts.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const { h, setup, actor, tileOf, done, SCENES } = require("./helpers/tower-of-life-interruptions.cjs");

const CUTSCENE_VARBIT = 542, MINIMAP_VARBIT = 6719, SCARE_VARBIT = 3359;
const STATEMENT_BOX = 229;
const OTHER = "Nothing to do with the tower.";
const TOP_FLOOR = [2649, 3220, 3], WAY_OUT = [2648, 3221, 2], COPIES = 6400;
const CAGED = 6155;
const AFTER = 25;

before(setup);
after(h.teardown);

const hasChat = (f) => f.player.getDialogueManager().isActive() || f.player.getPacketSender().getChatboxGroupId() >= 0;
const closeChat = (f) => f.player.getPacketSender().sendInterfaceRemoval();
function openStatement(f) {
  const { DialogueChainBuilder, StatementDialogue } = h.core;
  f.player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(new StatementDialogue(0, OTHER)));
}
/** `left`: the group of the chat that must stay up, and the words of its chain's box. */
const LOSSES = {
  closed: { lose: closeChat, left: [-1, undefined] },
  "closed, and a statement opened at once": { lose: (f) => { closeChat(f); openStatement(f); }, left: [STATEMENT_BOX, OTHER] },
  "replaced by a statement": { lose: openStatement, left: [STATEMENT_BOX, OTHER] },
  "replaced by a box without a chain": { lose: (f) => { closeChat(f); h.core.StatementDialogue.send(f.player, OTHER); }, left: [STATEMENT_BOX, undefined] },
};

/** What a scene shows and plays, counted from here on. */
function sceneSends(f) {
  const sent = [], sender = f.player.getPacketSender();
  for (const name of ["sendSound", "sendGraphic", "sendCameraMoveTo", "sendCameraLookAt", "mountSubInterface"]) {
    const original = sender[name].bind(sender);
    sender[name] = (...args) => { sent.push(name); return original(...args); };
  }
  return sent;
}

function assertLetGo(f, [group, words], label) {
  const { faded, camera, overlay, tabs, varbits } = f.view;
  assert.deepEqual({ faded, camera, overlay, tabs }, { faded: false, camera: false, overlay: false, tabs: true }, label);
  for (const id of [CUTSCENE_VARBIT, MINIMAP_VARBIT, SCARE_VARBIT]) assert.equal(varbits[id] ?? 0, 0, `${label}: varbit ${id}`);
  assert.equal(f.player.isUntargetable(), false, `${label}: targetable`);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false, `${label}: can walk`);
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), group, `${label}: the other chat`);
  assert.equal(h.shown(f)?.text, words, `${label}: its words`);
}

for (const [name, scene] of Object.entries(SCENES)) {
  for (const [how, { lose, left }] of Object.entries(LOSSES)) {
    test(`${name}: its chat ${how} on each tick ends it there`, async (t) => {
      let tried = 0;
      // Without a stage of its own to end on, the scene goes on after the last tick tried.
      for (let tick = 0; tick < (scene.last ?? scene.ticks + 1); tick++) {
        const label = `${name}, ${how} at +${tick}`;
        const f = actor(t, scene.stage, scene.options);
        await scene.start(f);
        h.ticks(f, tick);
        const at = tileOf(f);
        // The climb has no chat until its talk begins: there is none to close.
        if (left[0] < 0 && !hasChat(f)) {
          assert.equal(name, "the climb to the creation", label);
          done(f);
          continue;
        }
        tried++;
        lose(f);
        h.tick(f);
        const sent = sceneSends(f);
        h.ticks(f, AFTER);
        assert.equal(h.stage(f), scene.stage, label);
        assert.deepEqual(sent, [], label);
        assert.deepEqual(tileOf(f), at[0] >= COPIES ? WAY_OUT : at, label);
        assertLetGo(f, left, label);
        done(f);
      }
      assert.ok(tried > 0);
    });
  }
}

test("a scene that lost its chat plays again from its start", async (t) => {
  for (const name of ["the flight", "the scare's end", "the hand-off"]) {
    const scene = SCENES[name];
    const f = actor(t, scene.stage, scene.options);
    await scene.start(f);
    LOSSES["closed, and a statement opened at once"].lose(f);
    h.ticks(f, AFTER);
    await h.continueLine(f);
    await scene.start(f);
    h.ticks(f, scene.last);
    assert.equal(h.stage(f), scene.next, name);
    done(f);
  }
});

const MAGIC = ["With the aid of 5 fire runes.", "With the help of the magical dragonstones!", "Runecraft, enchant jewellery, perform alchemy.", "Turn them into bananas or peaches!"];

for (const [how, { lose, left }] of Object.entries(LOSSES)) {
  test(`the mind puzzle: its question ${how} takes the overlay and the camera with it`, async (t) => {
    for (const stage of [12, 14]) {
      for (let answered = 0; answered <= MAGIC.length; answered++) {
        const label = `${how}, from ${stage} after ${answered} answers`;
        const f = actor(t, stage, { at: TOP_FLOOR });
        await h.talk(f, h.spawn(f, CAGED, [2649, 3219, 3]));
        const queue = MAGIC.slice(0, answered);
        for (let i = 0; i < 100; i++) {
          const box = h.shown(f);
          if (box?.who === "menu" && !queue.length) break;
          if (box?.who === "menu") await h.choose(f, queue.shift());
          else if (box) await h.continueLine(f);
          else h.tick(f);
        }
        h.ticks(f, 3);
        assert.deepEqual([f.view.overlay, f.view.camera, h.shown(f)?.who], [true, true, "menu"], label);
        lose(f);
        h.tick(f);
        const sent = sceneSends(f);
        h.ticks(f, AFTER);
        assert.equal(h.stage(f), 14, label);
        assert.deepEqual(sent, [], label);
        assertLetGo(f, left, label);
        done(f);
      }
    }
  });
}
