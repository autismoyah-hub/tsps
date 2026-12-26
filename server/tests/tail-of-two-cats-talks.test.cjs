// Run after `yarn build`: node --test tests/tail-of-two-cats-talks.test.cjs
// A Tail of Two Cats: a line, box or menu left open goes on to nothing once its player is out of the talk.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const { h, NPC, REGIONS, actor, talkTo, group, kept, WAYS_OUT, WINDOWS, CLICKS } = require("./tail-of-two-cats-harness.cjs");

const hookErrors = [], { error } = console;
before(async () => {
  console.error = (...args) => {
    if (/hook failed|failed \(/.test(String(args[0]))) hookErrors.push(args.map(String).join(" "));
    error(...args);
  };
  await h.setup(REGIONS);
});
after(() => {
  h.teardown();
  console.error = error;
  assert.deepEqual(hookErrors, []);
});

/** Every box whose Continue moves the quest on: { stage, npc, the line before }. */
const BOXES = {
  "Bob's kittenhood (20)": { stage: 2, npc: NPC.BOB, shows: "Nothing! The furthest back I can remember" },
  "Robert the Strong, to Gertrude (25)": { stage: 3, npc: NPC.GERTRUDE, shows: "Hmm... Gertrude, do you know anything" },
  "\"Bob?!\", to Reldo (30)": { stage: 4, npc: NPC.RELDO, shows: "Bob?!" },
  "the Devourer, to Bob (35)": { stage: 5, npc: NPC.BOB, shows: "Well no... I was hypnotised!" },
  "\"We can't let Bob see him like this!\" (50)": { stage: 20, npc: NPC.UNFERTH, shows: "We can't let Bob see him like this!" },
  "the package under the bed (70)": { stage: 60, npc: NPC.UNFERTH, shows: "Before you go, I found the strangest thing." },
};
async function up(t, { stage, npc, shows }) {
  const f = actor(t, stage);
  await talkTo(f, npc, shows);
  return f;
}

for (const [name, box] of Object.entries(BOXES)) {
  test(`${name}: goes on for a player who stays`, async (t) => {
    const f = await up(t, box);
    await h.continueLine(f);
    assert.ok(h.stage(f) > box.stage);
  });

  test(`${name}: continued by a player taken out of it, nothing goes on`, async (t) => {
    for (const [how, leave] of Object.entries(WAYS_OUT)) for (const wait of [0, 2]) {
      const f = await up(t, box), was = kept(f), what = `${how}, ${wait ? "two ticks later" : "in the same tick"}`;
      leave(f);
      if (wait) h.ticks(f, wait);
      if (h.shown(f)) await h.continueLine(f);
      h.tick(f);
      assert.equal(h.shown(f), null, `${what}: no line or menu follows`);
      assert.ok(!f.player.getDialogueManager().isActive(), `${what}: no talk is left`);
      assert.equal(kept(f), was, what);
    }
  });

  test(`${name}: a click elsewhere or a logout moves nothing on`, async (t) => {
    for (const [click, packet] of Object.entries(CLICKS)) {
      const f = await up(t, box), was = kept(f);
      await f.connection.dispatch([packet(f)]);
      h.ticks(f, 2);
      assert.equal(kept(f), was, click);
      if (h.shown(f)) continue;
      await f.connection.dispatch([{ type: "dialogue_continue", widgetId: (231 << 16) | 5, childIndex: -1 }]);
      h.ticks(f, 2);
      assert.equal(kept(f), was, `${click}, then a Continue of the closed line`);
    }
    const f = await up(t, box), was = kept(f);
    f.player.onLogout();
    h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    f.player.setRegistered(false);
    h.ticks(f, 2);
    assert.equal(kept(f), was, "a logout");
  });

  test(`${name}: a window opened over it ends it and stays open`, async (t) => {
    for (const [window, [open, isUp]] of Object.entries(WINDOWS)) {
      const f = await up(t, box), was = kept(f);
      open(f);
      h.ticks(f, 2);
      assert.deepEqual([isUp(f), h.shown(f), f.player.getDialogueManager().isActive()], [true, null, false], window);
      assert.equal(kept(f), was, window);
    }
  });
}

test("Bob's voyage moves the player to Unferth's house, and his talk goes on to its last line", async (t) => {
  const f = actor(t, 50);
  await talkTo(f, NPC.BOB, "Wonderful!");
  for (let i = 0, idle = 0; i < 300 && idle < 130 && h.shown(f)?.text !== "Phew!"; i++) {
    if (h.shown(f)) { idle = 0; await h.continueLine(f); } else { idle++; h.tick(f); }
  }
  assert.deepEqual([h.shown(f)?.text, h.stage(f)], ["Phew!", 60]);
  await h.continueLine(f);
  h.ticks(f, 3);
  assert.deepEqual([h.shown(f), group(f)], [null, -1]);
});

test("another box in a talk's place stays, and its Continue is its own", async (t) => {
  const { DialogueChainBuilder, StatementDialogue, ActionDialogue } = h.core;
  for (const [name, box] of Object.entries(BOXES)) {
    const f = await up(t, box), was = kept(f);
    let went = 0;
    f.player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(new StatementDialogue(0, "Another box."))
      .add(new ActionDialogue(1, { execute() { went++; f.player.getPacketSender().sendInterfaceRemoval(); } })));
    h.ticks(f, 2);
    assert.equal(h.shown(f)?.text, "Another box.", name);
    await h.continueLine(f);
    h.tick(f);
    assert.deepEqual([went, h.shown(f), kept(f)], [1, null, was], name);
  }
});

const PICKER = 140, NURSE = (PICKER << 16) | 2;
const pickNurse = (f) => f.connection.dispatch([{ type: "dialogue_continue", widgetId: NURSE, childIndex: -1 }]);
const openPicker = async (t) => {
  const f = actor(t, 30);
  await talkTo(f, NPC.APOTHECARY, "Easy, make sure", ["Talk about A Tail of Two Cats."]);
  await h.continueLine(f);
  assert.equal(group(f), PICKER);
  return f;
};
test("the Apothecary's hats stay up for a player who stays, and give the one picked", async (t) => {
  const f = await openPicker(t);
  h.ticks(f, 5);
  assert.equal(group(f), PICKER);
  await pickNurse(f);
  h.tick(f);
  assert.equal(h.stage(f), 40);
});
test("the Apothecary's hats give nothing to a player taken away from them", async (t) => {
  for (const [how, leave] of Object.entries(WAYS_OUT)) {
    const f = await openPicker(t), was = kept(f);
    leave(f);
    h.ticks(f, 2);
    await pickNurse(f);
    h.ticks(f, 2);
    assert.deepEqual([kept(f), group(f)], [was, -1], how);
  }
});

test("inspecting the table finishes its message without leaving a dialogue or throwing in the start hook", async (t) => {
  const f = actor(t, 10, { at: [2920, 3557, 0] });
  await h.dispatch(f, { type: "object_option", id: 9435, x: 2920, y: 3556, clickType: 1 });
  assert.equal(f.messages.at(-1)?.text, "The table has an empty cake stand and empty milk glass on it.");
  assert.equal(f.player.getDialogueManager().isActive(), false);
  assert.deepEqual(hookErrors, []);
});
