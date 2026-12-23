// Run after `yarn build`: node --test tests/observatory-quest-telescope.test.cjs
// Looking through the Observatory's telescope, against five rsprox.com recordings on normal worlds
// (docs/quests/observatory-quest/README.md): 36c98a27a4b94de0876a59342c1129e2 t9507-9517; the other four agree.
// Real packets, every plugin, the real cache and map.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const TELESCOPE = { type: "object_option", id: 25591, x: 2440, y: 3159, clickType: 1 };
const TILE = "2439,3160,1", MIDDLE = "2441,3161";
const LOOKS = 6849, INTERFACE = 552, MODEL = (INTERFACE << 16) | 7, CLOSE = (INTERFACE << 16) | 8, SCOPE_LOOKED = 3836, BUSY = 12393;
const CANCER_MODEL = 27067; // 76224f498a3f477ba7cd59ff7be580f8 t13427
const MESSAGE = "You look through the telescope.";
let core;

h.tick = function turn(f) {
  f.tick++;
  core.World.processCycle++;
  core.TaskManager.process();
  f.player.process();
  h.PM.emitPlayerProcess({ player: f.player });
  f.player.getSession().flushClient(core.World.processCycle);
  f.player.resetUpdating();
};

before(async () => {
  h.key = "observatory_quest";
  await h.setup([[2439, 3160]], { definitions: true });
  core = h.core;
});
after(h.teardown);

function actor(t, at, { stage = 6 } = {}) {
  const f = h.actor(t, { stage, at, done: [], attributes: { "quest.observatory_quest.constellation": "Cancer" } });
  f.player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets());
  f.player.setRunning(true);
  const sender = f.player.getPacketSender(), model = sender.sendInterfaceRawModel.bind(sender);
  f.models = [];
  sender.sendInterfaceRawModel = (...args) => { f.models.push({ tick: f.tick, args }); return model(...args); };
  h.ticks(f, 4);
  f.calls.length = f.messages.length = f.animations.length = 0;
  return f;
}
const spot = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY(), f.player.getLocation().getZ()].join();
const facing = (f) => [f.player.getPositionToFace()?.getX(), f.player.getPositionToFace()?.getY()].join();
const looked = (f) => f.messages.filter(({ text }) => text === MESSAGE).map(({ tick }) => tick);
const varbit = (f, id) => f.calls.filter(({ name, args }) => name === "sendVarbit" && args[0] === id).map(({ tick, args }) => ({ tick, value: args[1] }));
const WALK = { type: "move", worldX: 2437, worldY: 3163, modifierFlags: 0, run: true };
const click = (f, ...packets) => f.connection.dispatch(packets);

test("standing at it: a turn to its middle after two ticks, the look after three, the stars after five, busy until they close (36c98a27 t9508-9517)", async (t) => {
  const f = actor(t, [2439, 3160, 1]);
  await click(f, TELESCOPE);
  h.tick(f);
  const op = f.tick;
  h.tick(f);
  assert.notEqual(facing(f), MIDDLE);
  h.tick(f);
  assert.deepEqual([facing(f), looked(f)], [MIDDLE, []]);
  h.tick(f);
  assert.deepEqual(looked(f), [op + 3]);
  assert.deepEqual(f.animations, [{ tick: op + 3, id: LOOKS }]);
  h.tick(f);
  assert.deepEqual(f.models, []);
  h.tick(f);
  assert.deepEqual(f.models, [{ tick: op + 5, args: [MODEL, CANCER_MODEL] }]);
  assert.equal(f.player.getInterfaceId(), INTERFACE);
  assert.deepEqual(varbit(f, SCOPE_LOOKED), [{ tick: op + 5, value: 1 }]);
  h.ticks(f, 3);
  assert.deepEqual(varbit(f, BUSY), [{ tick: op + 1, value: 1 }]);
  await click(f, { type: "widget_action", widgetId: CLOSE, groupId: INTERFACE, childId: 8, slot: -1, buttonNum: 1 });
  h.tick(f);
  assert.notEqual(f.player.getInterfaceId(), INTERFACE);
  assert.equal(f.player.getPacketSender().getVarbit(BUSY), 0);
});

test("two tiles away with run on, the player walks them and looks on the same tick (76224f49 t13422-13427)", async (t) => {
  const f = actor(t, [2439, 3162, 1]);
  await click(f, TELESCOPE);
  h.tick(f);
  const op = f.tick, path = [spot(f)];
  while (!looked(f).length && f.tick < op + 10) { h.tick(f); path.push(spot(f)); }
  assert.deepEqual([looked(f), spot(f)], [[op + 3], TILE]);
  assert.ok(path.includes("2439,3161,1"), "a tile at a time");
  h.ticks(f, 2);
  assert.equal(f.models[0].tick, op + 5);
});

for (const [from, at] of [["the stairs (6fda120d t1727-1736)", [2442, 3159, 1]], ["the east side", [2443, 3163, 1]], ["the west (077a870d t10401-10410)", [2437, 3161, 1]]]) {
  test(`from ${from}: the look comes from the same tile, three ticks on or the tick after a longer walk`, async (t) => {
    const f = actor(t, at);
    await click(f, TELESCOPE);
    let arrived = null;
    for (let i = 0; i < 25 && !looked(f).length; i++) {
      h.tick(f);
      if (arrived === null && spot(f) === TILE) arrived = f.tick;
    }
    assert.equal(spot(f), TILE);
    assert.deepEqual(looked(f), [from === "the east side" ? arrived + 1 : varbit(f, BUSY)[0].tick + 2]);
    h.ticks(f, 2);
    assert.equal(f.models.length, 1);
  });
}

test("clicks are ignored until the stars are up: another View, a walk", async (t) => {
  const f = actor(t, [2439, 3162, 1]);
  await click(f, TELESCOPE, TELESCOPE);
  for (let i = 0; i < 4; i++) {
    h.tick(f);
    await click(f, i % 2 ? TELESCOPE : WALK);
  }
  h.ticks(f, 2);
  assert.deepEqual([looked(f).length, f.models.length, spot(f)], [1, 1, TILE]);
  h.ticks(f, 6);
  assert.equal(looked(f).length, 1);
});

test("a teleport or a death before the stars shows none and leaves nothing on", async (t) => {
  for (const leave of [(f) => f.player.moveTo(new core.Location(3222, 3218, 0)), (f) => f.player.appendDeath()]) {
    for (const ticks of [2, 5]) {
      const f = actor(t, [2439, 3160, 1]);
      await click(f, TELESCOPE);
      h.ticks(f, ticks);
      leave(f);
      h.ticks(f, 16);
      assert.deepEqual(f.models, []);
      assert.equal(f.player.getPacketSender().getVarbit(BUSY), 0);
      const from = spot(f);
      await click(f, { type: "move", worldX: f.player.getLocation().getX() + 2, worldY: f.player.getLocation().getY(), modifierFlags: 0, run: false });
      h.ticks(f, 4);
      assert.notEqual(spot(f), from, "and clicks work again");
    }
  }
});

test("before the lens is fitted it shows nothing", async (t) => {
  const f = actor(t, [2439, 3162, 1], { stage: 5 });
  await click(f, TELESCOPE);
  h.ticks(f, 8);
  assert.deepEqual([looked(f), f.models], [[], []]);
});
