// From server/: node --test tests/underground-pass-boxes.test.cjs (after yarn build).
//
// Underground Pass's message boxes, item boxes and menus: busy (varbit 12393) and the fade stay up as long as the box is,
// and go however it closes: Continue (rsprox.com 8034ff95 t637, t1706, t1736, t1774), a walk (c8df92f4 t2715), Escape, a
// teleport, a death or another feature's box. Real clicks, real packets, real plugins, cache and map.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const H = require("./between-a-rock-harness.cjs");
const { AreaManager } = require("../dist/game/model/areas/AreaManager");
const QuestRuntime = require("../plugins/quests/QuestRuntime");
const { STAGE, ITEM, BITS_ATTRIBUTE } = require("../plugins/quests/undergroundpass/Common.UndergroundPass");
const Upper = require("../plugins/quests/undergroundpass/Upper.UndergroundPass");
const Maze = require("../plugins/quests/undergroundpass/Maze.UndergroundPass");
const Lair = require("../plugins/quests/undergroundpass/Lair.UndergroundPass");

const BUSY = 12393, ATMOSPHERE = (161 << 16) | 1, FULL_WELL = 0x1ffff, LUMBRIDGE = [3222, 3218, 0];
let core;
const upass = () => QuestRuntime.getRegisteredQuests().findLast((entry) => entry.key === "underground_pass");

before(async () => {
  core = await H.boot();
  for (const [x, y] of [[2433, 3313], [2495, 9716], [2375, 9610], [2371, 9666], [2397, 9605], [2430, 9675], [2418, 9681],
    [2382, 9668], [2370, 9718], [2173, 4725], [2150, 4546], [2336, 9794], [2451, 9688], [2482, 9715], LUMBRIDGE]) {
    core.RegionManager.loadMapFiles(x, y);
  }
});
after(() => H.shutdown());

function player(t, { stage, at, bits = 0, items = [] }) {
  const f = H.actor(t, { at, items });
  upass().setStage(f.player, stage);
  f.player.setAttribute(BITS_ATTRIBUTE, bits);
  // At the packets themselves: closing a chatbox is a call inside another.
  const sender = f.player.getPacketSender(), varbit = sender.sendVarbit.bind(sender);
  f.busy = [];
  sender.sendVarbit = (id, value, ...rest) => { if (id === BUSY) f.busy.push({ tick: f.tick, value }); return varbit(id, value, ...rest); };
  return f;
}
const step = (f, count = 1) => { for (let i = 0; i < count; i++) { H.tick(f); AreaManager.process(f.player); } };
const isBusy = (f) => f.busy.at(-1)?.value === 1;
const faded = (f) => f.player.getPacketSender().getSubInterfaceAt(ATMOSPHERE) !== undefined;
const spot = (tile) => new core.Location(...tile);

/** A scene that ends with a box: who clicks what, from where, and the box. */
const ENDINGS = {
  "the cave entrance": { stage: STAGE.KOFTIK, at: [2435, 3315, 0], loc: [Upper.LOC.CAVE_ENTRANCE, [2433, 3313]], text: Upper.TEXT.ENTER },
  "the tunnel out of the unicorn room": { stage: STAGE.BOULDER, at: [2375, 9610, 0], loc: [3219, [2375, 9611]], text: Maze.TEXT.TUNNEL },
  "the temple doors": { stage: STAGE.BOULDER, at: [2370, 9719, 0], bits: FULL_WELL | (1 << 23) | (1 << 22), loc: [3221, [2368, 9719]], text: Maze.TEXT.DOORS },
  "the tunnel down to the dwarves": { stage: STAGE.LAIR, at: [2150, 4546, 1], loc: [Lair.LOC.TUNNEL_DOWN, [2150, 4545]],
    text: "You climb down through the tunnel." },
};
async function toEnding(t, scene) {
  const f = player(t, scene);
  const [id, [x, y]] = scene.loc;
  await f.connection.dispatch([{ type: "object_option", id, x, y, clickType: 1 }]);
  for (let i = 0; i < 25 && H.shown(f)?.text !== scene.text; i++) step(f);
  assert.equal(H.shown(f)?.text, scene.text);
  return f;
}
const send = (packet) => async (f) => { await f.connection.dispatch([typeof packet === "function" ? packet(f) : packet]); };
const EXITS = {
  Continue: send({ type: "dialogue_continue", widgetId: (229 << 16) | 4, childIndex: -1 }),
  "a walk": send((f) => ({ type: "move", worldX: f.player.getLocation().getX() - 1, worldY: f.player.getLocation().getY(), modifierFlags: 0, run: false })),
  Escape: send({ type: "interface_close" }),
};
const TAKEN = {
  "a teleport": (f) => f.player.moveTo(spot(LUMBRIDGE)),
  "a teleport's cast": (f) => core.TeleportHandler.teleport(f.player, spot(LUMBRIDGE), core.TeleportType.NORMAL, false),
  "a death": (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
  "another feature's box": (f) => core.StatementDialogue.send(f.player, "Another feature's box."),
};

for (const [name, scene] of Object.entries(ENDINGS)) {
  test(`${name}: busy and the fade stay until the last box closes`, async (t) => {
    for (const [way, leave] of [...Object.entries(EXITS), ...Object.entries(TAKEN)]) {
      const f = await toEnding(t, scene);
      step(f, 2);
      assert.ok(isBusy(f), `${way}: busy while the box is up`);
      assert.ok(faded(f), `${way}: the fade is still up`);
      assert.equal(f.player.getMovementQueue().isMovementBlocked?.() ?? false, false, "free to walk off");
      await leave(f);
      // The player's own way out closes both on that tick; what takes them out of it, by the next.
      step(f, way in EXITS ? 1 : 2);
      if (way === "a teleport's cast") {
        assert.ok(isBusy(f), "the teleport's own busy stays up on the way");
        step(f, 6);
      }
      assert.equal(isBusy(f), false, `${way}: busy goes with the box`);
      assert.equal(faded(f), false, `${way}: so does the fade`);
      if (way === "another feature's box") {
        assert.equal(f.player.getPacketSender().getChatboxGroupId(), 229, "the other box stays");
        await EXITS.Continue(f);
        step(f);
        assert.equal(f.player.getPacketSender().getChatboxGroupId(), -1, "and its Continue closes it");
      }
    }
  });
}

test("an item box: busy the tick after it opens, until it closes (8034ff95 t1700-1706)", async (t) => {
  const f = player(t, { stage: STAGE.WELL, at: [2397, 9605, 0] });
  await f.connection.dispatch([{ type: "object_option", id: 3267, x: 2398, y: 9605, clickType: 2 }]);
  for (let i = 0; i < 6 && !H.shown(f); i++) step(f);
  assert.equal(H.shown(f)?.text, Maze.TEXT.RAILING);
  assert.equal(f.busy.length, 0);
  step(f);
  assert.ok(isBusy(f));
  await H.continueLine(f);
  assert.equal(isBusy(f), false);
  assert.equal(f.player.getInventory().getAmount(ITEM.RAILING), 1);
});

/** Menus and boxes with a question: left open, nothing of them is left. */
const QUESTIONS = {
  "a spear trap's menu": { at: [2429, 9675, 0], loc: [Upper.LOC.SPEAR_TRAP, [2430, 9675]] },
  "a flat rock's box": { at: [2418, 9680, 0], loc: [Upper.LOC.FLAT_ROCK, [2418, 9681]] },
  "the log trap's box": { at: [2383, 9668, 0], loc: [Upper.LOC.LOG_TRAP, Upper.LOC.LOG_TRAP_AT ?? [2382, 9668]] },
  "the pipe's box": { at: [2451, 9688, 0], loc: [Upper.LOC.PIPE, [2451, 9689]] },
};
for (const [name, scene] of Object.entries(QUESTIONS)) {
  test(`${name}: walked away from, busy goes and its answer does nothing`, async (t) => {
    for (const [way, leave] of [["a walk", EXITS["a walk"]], ["a teleport", TAKEN["a teleport"]], ["a death", TAKEN["a death"]]]) {
      const f = player(t, { stage: STAGE.BRIDGE, ...scene });
      const [id, [x, y]] = scene.loc;
      await f.connection.dispatch([{ type: "object_option", id, x, y, clickType: 1 }]);
      for (let i = 0; i < 8 && !H.shown(f); i++) step(f);
      const shown = H.shown(f);
      assert.ok(shown, "the question is up");
      step(f, 2);
      assert.ok(isBusy(f), "busy while it is up");
      const answer = shown.who === "menu" ? { type: "dialogue_continue", widgetId: H.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: 1 }
        : { type: "dialogue_continue", widgetId: (229 << 16) | 4, childIndex: -1 };
      await leave(f);
      await f.connection.dispatch([answer]);
      step(f, 2);
      assert.equal(isBusy(f), false, `${way}: busy goes`);
      assert.equal(H.shown(f), null, `${way}: no menu follows`);
      assert.ok(!f.messages.some(({ text }) => text === Upper.TEXT.DISARM_TRY), `${way}: nothing is tried`);
    }
  });
}
