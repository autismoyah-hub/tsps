"use strict";

/**
 * The Path of Glouphrie's scenes under every click a held player can still make, a forced move and every window that can open over them:
 * each plays on to its end, gives what it gives once, and lets the player go. Leaving one is in the tests of each scene.
 */
const { after, before, test } = require("node:test");
const assert = require("node:assert/strict");
const x = require("./helpers/enakhras-lament-exits.cjs");
const s = require("./helpers/path-of-glouphrie-scenes.cjs");

const { h, send, each } = x;
const BITS = "quest.the_path_of_glouphrie.bits", MIGRATED = { "the-path-of-glouphrie:migration": 2 };
const CHIME = 28577, TREE = 49598, DISCS = [9622, 9597, 9608];

h.key = "the_path_of_glouphrie";
before(() => h.setup([[2774, 4256], [2534, 3169], [2537, 3166], [2460, 3476], [2335, 5417], [2391, 9825], [2339, 3111], [1520, 4319], [1392, 4383], [2677, 3086]], { definitions: true }));
after(() => h.teardown());

const button = (groupId, childId, slot = -1, itemId = -1) => ({ type: "widget_action", widgetId: (groupId << 16) | childId, groupId, childId, buttonNum: 1, slot, itemId });
const object = (id, at, clickType = 1) => ({ type: "object_option", id, x: at[0], y: at[1], clickType });
const chapter = (index) => ({
  at: [2776, 4253, 0], stage: 14, attributes: { [BITS]: (1 << 1) | [0, 1 << 8, (1 << 8) | (1 << 9)][index] }, ends: index === 2 ? 16 : 14, home: [2776, 4253, 0],
  start: async (f) => { await h.dispatch(f, object(49673, [2776, 4252])); h.ticks(f, 2); await h.dispatch(f, button(854, [5, 9, 13][index])); },
});
const SCENES = {
  "the machine": {
    at: [2775, 4256, 0], stage: 16, items: DISCS, attributes: { "the-path-of-glouphrie:machine-discs": [9611, 9613, 9611] }, ends: 18, home: [2775, 4256, 0],
    start: async (f) => {
      await h.dispatch(f, object(49662, [2774, 4256]));
      h.ticks(f, 4);
      for (const [index, id] of DISCS.entries()) {
        await h.dispatch(f, button(852, 0, f.player.getInventory().getSlotForItemId(id), id));
        await h.dispatch(f, button(848, 19 + index));
      }
      await h.dispatch(f, button(848, 26));
    },
  },
  "chapter 1": chapter(0), "chapter 2": chapter(1), "chapter 3": chapter(2),
  "the healing": {
    at: [2340, 3109, 0], stage: 36, items: [CHIME], ends: 38, home: [2339, 3108, 0],
    start: (f) => h.dispatch(f, { type: "item_on_object", widgetId: 149 << 16, itemId: CHIME, slot: f.player.getInventory().getSlotForItemId(CHIME), objectId: TREE, x: 2338, y: 3110 }),
  },
  "the guards and the rescue": { at: [1520, 4319, 1], stage: 46, ends: 48, home: [2677, 3086, 1], start: (f) => h.dispatch(f, object(49909, [1521, 4319])) },
};

async function begin(t, scene) {
  const f = h.actor(t, { at: scene.at, stage: scene.stage, items: scene.items ?? [], done: ["tree_gnome_village"], attributes: { ...MIGRATED, ...scene.attributes } });
  x.equip(f);
  h.ticks(f, 2);
  await scene.start(f);
  for (let i = 0; i < 12 && !f.player.getPrivateArea(); i++) h.tick(f);
  assert.ok(f.player.getPrivateArea(), "the scene is on");
  return f;
}
/** Goes on with its lines until it is over: the stage it ends on, and the player home and free. */
async function finish(f, scene, what) {
  for (let i = 0; i < 700 && (f.player.getPrivateArea() || s.varbit(f, s.CUTSCENE) !== 0); i++) {
    if (h.shown(f)?.text) await h.continueLine(f);
    else h.tick(f);
  }
  assert.deepEqual([f.player.getPrivateArea(), s.varbit(f, s.CUTSCENE), f.player.getMovementQueue().isMovementBlocked()], [null, 0, false], what);
  assert.deepEqual([h.stage(f), s.where(f.player)], [scene.ends, scene.home], what);
}
/** Into the middle of it: past its first line, or some ticks on where it has none. */
async function intoIt(f) {
  h.ticks(f, 8);
  if (h.shown(f)?.text) await h.continueLine(f);
}

const TABS = { quests: 399, inventory: 149, spells: 218, settings: 116, music: 239 };
const CLICKS = { ...x.CLICKS, ...Object.fromEntries(Object.entries(TABS).map(([name, group]) => [`the ${name} tab`, () => button(group, 1)])) };
const WINDOWS = {
  "a bank": (f) => f.player.getBank(0).open(),
  "a make menu": (f) => f.player.getPacketSender().sendCreationMenu(new h.core.CreationMenu("What would you like to make?", [1985], { execute() {} })),
  "an amount prompt": (f) => { f.player.setEnteredAmountAction({ execute() {} }); f.player.getPacketSender().sendEnterAmountPrompt("How many?"); },
  "a text prompt": (f) => { f.player.setEnteredSyntaxAction({ execute() {} }); f.player.getPacketSender().sendEnterInputPrompt("Which one?"); },
};
const forcedMove = (f) => {
  const { ForceMovement, ForceMovementTask, Location, TaskManager } = h.core;
  TaskManager.submit(new ForceMovementTask(f.player, 2, new ForceMovement(f.player.getLocation().clone(), new Location(0, -1, 0), 0, 60, 2, 0)));
};

for (const [name, scene] of Object.entries(SCENES)) {
  test(`${name}: every click a held player can make leaves it to play on`, async () => {
    for (const [click, packet] of Object.entries(CLICKS)) await each(async (t) => {
      const f = await begin(t, scene);
      await intoIt(f);
      await send(f, packet(f));
      await finish(f, scene, click);
    });
  });

  test(`${name}: a forced move in it leaves it to play on and brings the player home`, () => each(async (t) => {
    const f = await begin(t, scene);
    await intoIt(f);
    forcedMove(f);
    await finish(f, scene, "a forced move");
  }));

  test(`${name}: a window over it does not strand the player`, async () => {
    for (const [window, open] of Object.entries(WINDOWS)) await each(async (t) => {
      const f = await begin(t, scene);
      await intoIt(f);
      open(f);
      h.ticks(f, 2);
      await finish(f, scene, window);
    });
  });
}

/** What opens the scenes, clicked from further off, over another feature's box and with a walk still under way. */
const opens = (groupId) => (f) => f.player.getPacketSender().isSubInterfaceOpen(groupId);
const DOORS = {
  "the lectern": { stage: 14, attributes: { [BITS]: 1 << 1 }, click: object(49673, [2776, 4252]), from: [[2776, 4253, 0], [2776, 4255, 0], [2779, 4255, 0]], up: opens(854) },
  "Yewnock's machine": { stage: 16, items: DISCS, click: object(49662, [2774, 4256]), from: [[2775, 4256, 0], [2777, 4256, 0], [2779, 4255, 0]], up: opens(848) },
  "the heavy door": { stage: 46, click: object(49909, [1521, 4319]), from: [[1520, 4319, 1], [1518, 4319, 1], [1516, 4319, 1]], up: (f) => f.player.getPrivateArea() !== null },
};
const OTHERS = {
  "another's message box": (f) => h.core.StatementDialogue.send(f.player, "Somebody else's box."),
  "another's menu": (f) => h.PM.createApi("PathOfGlouphrieSceneExits").sendMultiChatboxPrompt(f.player, "Somebody else's menu", "One", () => {}, "Two", () => {}),
};
for (const [name, door] of Object.entries(DOORS)) {
  test(`${name}: a click answers from a distance, over another's box and on a walk`, async () => {
    const play = (at, what, prepare = async () => {}) => each(async (t) => {
      const f = h.actor(t, { at, stage: door.stage, items: door.items ?? [], done: ["tree_gnome_village"], attributes: { ...MIGRATED, ...door.attributes } });
      h.ticks(f, 2);
      await prepare(f);
      await send(f, door.click);
      for (let i = 0; i < 25 && !door.up(f); i++) h.tick(f);
      assert.equal(door.up(f), true, what);
    });
    for (const at of door.from) await play(at, `from ${at}`);
    for (const [other, open] of Object.entries(OTHERS)) await play(door.from[0], other, async (f) => { open(f); h.tick(f); });
    const [toX, toY] = door.from[0];
    await play(door.from.at(-1), "on a walk", async (f) => { await send(f, { type: "move", worldX: toX, worldY: toY, modifierFlags: 0, run: false }); h.tick(f); });
  });
}
