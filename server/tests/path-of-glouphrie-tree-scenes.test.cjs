"use strict";

/** The Path of Glouphrie: the spirit tree's nightmare and its healing, as rsprox.net 1694 times them (ticks 3812 to 3899). */
const { after, before, test } = require("node:test");
const assert = require("node:assert/strict");
const h = require("./quest-capture-harness.cjs");
const s = require("./helpers/path-of-glouphrie-scenes.cjs");
const { refusesTeleports } = require("./helpers/eyes-of-glouphrie-teleports.cjs");

const TREE = 49598, TREE_TILE = [2338, 3110], CHIME = 28577, AT = [2340, 3109, 0];
const SENSING = "Alright, let me try to sense";
const NIGHTMARE = [["PLAYER", "What's going on?", 575], ["PLAYER", "Hazelmere?", 575], ["PLAYER", "Help me!", 596]];

h.key = "the_path_of_glouphrie";
before(() => h.setup([[2339, 3111]], { definitions: true }));
after(() => h.teardown());

const beside = (t, stage, items = [CHIME]) => {
  const f = h.actor(t, { stage, at: AT, items, done: ["tree_gnome_village"], attributes: { "the-path-of-glouphrie:migration": 2 } });
  s.watch(f);
  return f;
};
const plain = (text) => text?.replace("<col=000080>", "");
/** Talks to the tree and continues until `line` is up. */
async function talkTo(f, line) {
  await h.clickObject(f, TREE, TREE_TILE);
  for (let i = 0; i < 80; i++) {
    const shown = h.shown(f);
    if (plain(shown?.text)?.startsWith(line)) return;
    if (shown) await h.continueLine(f);
    else h.tick(f);
  }
  assert.fail(`never said "${line}": ${JSON.stringify(f.said.slice(-3))}`);
}
const live = (f) => s.varbit(f, s.STAGE);
async function heal(t) {
  const f = beside(t, 36);
  await h.dispatch(f, { type: "item_on_object", widgetId: 149 << 16, itemId: CHIME, slot: 0, objectId: TREE, x: TREE_TILE[0], y: TREE_TILE[1] });
  for (let i = 0; i < 10 && !f.cut.some(([, kind, id]) => kind === "song" && id === 767); i++) h.tick(f);
  f.start = f.tick - 2;
  return f;
}

test("Hazelmere senses what ails the tree: the nightmare, and on to the chime in the same talk", async (t) => {
  const f = beside(t, 28);
  await talkTo(f, SENSING);
  assert.equal(live(f), 32);
  await h.continueLine(f);
  const from = f.tick;
  f.cut.length = 0;
  assert.deepEqual(await s.play(f, NIGHTMARE), [9, 0, 0]); // 3813, 3822
  assert.deepEqual(s.sent(f, from, "song", "overlay"), [[2, "song", 147], [3, "overlay", 850], [f.tick - from, "song", 771]]);
  assert.equal(live(f), 34);
  assert.deepEqual([s.varbit(f, s.CUTSCENE), f.player.getMovementQueue().isMovementBlocked()], [0, false]);
  assert.ok(plain(h.shown(f)?.text).startsWith("Right, all done."), "on the tick it lifts (3828)");
  for (let i = 0; i < 60 && !plain(h.shown(f)?.text)?.startsWith("Use your crystal chime"); i++) await h.continueLine(f);
  assert.equal(live(f), 36);
});

test("without a chime he sends the player for one, and that counts as well", async (t) => {
  const f = beside(t, 28, []);
  f.player.setAttribute("quest.the_path_of_glouphrie.bits", 1 << 1);
  await talkTo(f, "Bring a crystal chime here");
  assert.equal(live(f), 36);
});

test("a player who walks out of the nightmare's talk starts it again; one who left after it goes on", async (t) => {
  const f = beside(t, 28);
  await talkTo(f, SENSING);
  f.player.moveTo(new h.core.Location(3222, 3218, 0));
  h.ticks(f, 2);
  await h.continueLine(f);
  h.ticks(f, 10);
  assert.deepEqual([h.stage(f), s.where(f.player)], [30, [3222, 3218, 0]]);
  s.assertFree(f);
  f.player.moveTo(new h.core.Location(...AT));
  h.ticks(f, 2);
  await talkTo(f, "What's going on?");
  const g = beside(t, 34);
  await talkTo(g, "I sense that you haven't yet");
  assert.equal(h.stage(g), 36);
});

for (const way of s.WAYS_OUT) {
  test(`${way} in the nightmare lets the player go, and the tree tells it again`, async (t) => {
    const f = beside(t, 28);
    await talkTo(f, "Hazelmere?");
    if (h.stage(f) < 30) await h.continueLine(f).then(() => talkTo(f, "What's going on?"));
    s.takeOut(f, way);
    assert.equal(h.stage(f), 30);
  });
}

async function inTheNightmare(t) {
  const f = beside(t, 28);
  await talkTo(f, SENSING);
  await h.continueLine(f);
  s.until(f, "What's going on?");
  return f;
}
test("teleports are refused in the nightmare, and a logout is saved by the tree", async (t) => {
  const f = await inTheNightmare(t);
  await refusesTeleports(f, h.tick);
  assert.deepEqual([s.logOut(f), h.stage(f)], [AT, 30]);
});

test("a forced move out of the nightmare lets the player go, and the tree tells it again", async (t) => {
  const f = await inTheNightmare(t), { ForceMovement, ForceMovementTask, Location, TaskManager } = h.core;
  TaskManager.submit(new ForceMovementTask(f.player, 2, new ForceMovement(f.player.getLocation().clone(), new Location(0, -1, 0), 0, 60, 2, 0)));
  h.ticks(f, 8);
  assert.notDeepEqual(s.where(f.player), AT);
  s.assertFree(f);
  assert.equal(h.stage(f), 30);
});

test("the chime heals the tree, tick for tick", async (t) => {
  const f = await heal(t);
  assert.deepEqual(s.where(f.player), [2339, 3108, 0]);
  while (h.stage(f) === 36 && f.tick < f.start + 60) h.tick(f);
  assert.equal(f.tick - f.start, 28, "38 as the screen goes dark (3862 to 3890)");
  s.until(f, "Thank you, tree whisperer.");
  assert.equal(f.tick - f.start, 34, "3896");
  assert.deepEqual([s.where(f.player), f.player.getPrivateArea(), s.varbit(f, s.CUTSCENE)], [[2339, 3108, 0], null, 0]);
  assert.deepEqual(s.sent(f, f.start, "move", "look", "sound", "song"), [
    [2, "song", 767], [3, "move", 2339, 3101, 620], [3, "look", 2339, 3114, 260], [7, "sound", 7524, 0], [31, "song", 767],
  ]);
  assert.ok(f.animations.some(({ id }) => id === 10433));
  assert.equal(f.player.getInventory().getAmount(CHIME), 1);
});

for (const way of s.WAYS_OUT) {
  test(`${way} in the healing lets the player go, and the chime works again`, async (t) => {
    const f = await heal(t);
    h.ticks(f, 6);
    s.takeOut(f, way);
    assert.deepEqual([h.stage(f), f.player.getInventory().getAmount(CHIME)], [36, 1]);
  });
}

test("teleports are refused, and a logout is saved by the tree", async (t) => {
  const f = await heal(t);
  await refusesTeleports(f, h.tick);
  assert.deepEqual([s.logOut(f), h.stage(f)], [AT, 36]);
});
