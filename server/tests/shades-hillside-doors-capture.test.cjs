// Run after `yarn build`: node --test tests/shades-hillside-doors-capture.test.cjs
// The Shade Catacombs' wooden doors against rsprox.com ea2716803db74e4eaff10031ee015b01 (t54-t56 and five more),
// 5da7a0577277491b8173df00b3aa4767 (t75-t77, t96-t98) and ed8f50f43012463eaa6831e80b7f2fee (t7036-t7038):
// both leaves open together and close 2 ticks later, each one a loc_add_change (no loc_del). Real packets, real
// plugins, cache and map; what the client is sent is decoded from the frames.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const LOC_ADD_CHANGE = 134, LOC_DEL = 135;
const VARROCK_TELEPORT = 8007, INVENTORY_WIDGET = 3214;
const RIGHT = [3484, 3320], LEFT = [3485, 3320];
let core, id;

before(async () => {
  h.key = "shades_of_mortton";
  await h.setup([RIGHT]);
  core = h.core;
  id = (name) => core.CacheDefinitions.getLocId(name);
});
after(() => h.teardown());

/** Which of the pair stand open now, right then left. */
const open = () => [["shadelairdooropenr", RIGHT], ["shadelairdooropenl", LEFT]]
  .map(([name, [x, y]]) => core.MapObjects.get(id(name), new core.Location(x, y, 0), null) != null);
const closed = () => [["shadelairentrancer", RIGHT], ["shadelairentrancel", LEFT]]
  .map(([name, [x, y]]) => core.MapObjects.get(id(name), new core.Location(x, y, 0), null) != null);

/** Every door change a client nearby is sent, as [tick of `clock`, loc id, x, y]; a removal has the id "del". */
function watchLocs(f, clock) {
  f.locs = [];
  const session = f.player.getSession(), send = session.sendClientPacket.bind(session);
  session.sendClientPacket = (frame) => {
    const add = frame[0] === LOC_ADD_CHANGE;
    if (add || frame[0] === LOC_DEL) {
      const at = add ? 4 : 2; // opcode, length, then the id of an added loc
      const [x, y] = [frame.readUInt16BE(at), frame.readUInt16BE(at + 2)];
      if (y === RIGHT[1] && (x === RIGHT[0] || x === LEFT[0])) f.locs.push([clock.tick, add ? frame.readUInt16BE(2) : "del", x, y]);
    }
    return send(frame);
  };
}
/** The recorded pair of changes for one swing, `at` ticks: open, and closed `held` ticks later. */
const swing = (at, held = 2) => [
  [at, 4135, ...RIGHT], [at, 4134, ...LEFT], [at + held, 4133, ...RIGHT], [at + held, 4132, ...LEFT],
];
const ordered = (locs) => [...locs].sort((a, b) => a[0] - b[0] || b[1] - a[1]);
const where = (f) => { const at = f.player.getLocation(); return [at.getX(), at.getY()]; };

function actor(t, x, key, y = 3322, items = []) {
  const f = h.actor(t, { stage: 85, done: ["priest_in_peril"], at: [x, y, 0], items: [...(key ? [core.ItemIdentifiers.BRONZE_KEY_RED] : []), ...items] });
  for (let i = 0; i < 10 && f.player.busy(); i++) h.tick(f);
  return f;
}
async function click(f, leaf, times = 1) {
  const [name, [x, y]] = leaf === "right" ? ["shadelairentrancer", RIGHT] : ["shadelairentrancel", LEFT];
  await f.connection.dispatch(Array.from({ length: times }, () => ({ type: "object_option", id: id(name), x, y, clickType: 1 })));
  for (let i = 0; i < 5; i++) {
    h.tick(f);
    if (f.messages.some((m) => /key/.test(m.text))) return;
  }
}

for (const [leaf, times] of [["right", 1], ["left", 1], ["left", 2]]) {
  test(`the ${leaf} leaf clicked ${times === 1 ? "once" : "twice in a tick"}: both open together and close 2 ticks later`, async (t) => {
    const f = actor(t, leaf === "right" ? 3484 : 3485, true), near = actor(t, 3487, false);
    assert.deepEqual([open(), closed()], [[false, false], [true, true]]);
    await click(f, leaf, times);
    const seen = [], from = f.tick;
    watchLocs(near, f);
    for (let i = 0; i < 6; i++) {
      h.tick(f);
      seen.push(open());
      if (i < 2) assert.deepEqual(closed(), [false, false], "the closed leaves are gone while the open ones stand");
    }
    assert.deepEqual(ordered(near.locs), swing(from + 1), "sent to a player nearby");
    assert.deepEqual(seen, [[true, true], [true, true], [false, false], [false, false], [false, false], [false, false]]);
    assert.deepEqual(closed(), [true, true]);
    assert.deepEqual([f.player.getLocation().getX(), f.player.getLocation().getY()], [3493, 9725], "and the player is inside");
  });
}

test("without a key neither opens", async (t) => {
  const f = actor(t, 3485, false);
  await click(f, "left");
  h.ticks(f, 3);
  assert.deepEqual([open(), closed()], [[false, false], [true, true]]);
});

test("a player who logs out as they swing still leaves both closed", async (t) => {
  const f = actor(t, 3484, true), other = actor(t, 3486, false);
  await click(f, "right");
  h.tick(f);
  assert.deepEqual(open(), [true, true]);
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  core.World.getPlayers().remove(f.player);
  h.ticks(other, 3);
  assert.deepEqual([open(), closed()], [[false, false], [true, true]]);
});

// Between the unlocking and the doors (1 tick), or between the doors and the way in (2 ticks), the player is gone.
const LEAVES = {
  "lands from a teleport": (f) => { f.player.moveTo(new core.Location(3222, 3218, 0)); return [3222, 3218]; },
  "breaks a teleport tablet": async (f) => {
    await f.connection.dispatch([{ type: "inventory_action", itemId: VARROCK_TELEPORT, slot: 1, widgetId: INVENTORY_WIDGET, option: "Break" }]);
    h.tick(f);
    assert.equal(f.player.isTeleportingReturn(), true, "the tablet's teleport has begun");
  },
  "walks off": async (f) => {
    await f.connection.dispatch([{ type: "move", worldX: 3482, worldY: 3323, modifierFlags: 0, run: false }]);
    h.tick(f);
    assert.notDeepEqual(where(f), [3484, 3322]);
  },
  dies: (f) => { f.player.setHitpoints(0); },
  "logs out": (f) => {
    h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    core.World.getPlayers().remove(f.player);
  },
};
const inside = ([x, y]) => x === 3493 && y === 9725;
for (const [name, leave] of Object.entries(LEAVES)) {
  // A click made as the doors swing is only read after the player is inside, so those two have the first tick only.
  for (const after of name === "walks off" || name === "breaks a teleport tablet" ? [0] : [0, 1]) {
    test(`a player who ${name} ${after} ticks after unlocking is not taken inside, and the doors end closed`, async (t) => {
      const f = actor(t, 3484, true, 3322, [VARROCK_TELEPORT]), other = actor(t, 3486, false);
      await click(f, "right");
      if (after) h.tick(f);
      assert.deepEqual(open(), after ? [true, true] : [false, false]);
      const landed = await leave(f);
      for (let i = 0; i < 8; i++) {
        h.tick(name === "logs out" ? other : f);
        assert.equal(inside(where(f)), false, `${i + 1} ticks on`);
      }
      if (landed) assert.deepEqual(where(f), landed);
      if (name === "logs out") assert.deepEqual(where(f), [3484, 3322]);
      assert.deepEqual([open(), closed()], [[false, false], [true, true]]);
    });
  }
}

/** A tick of the world with each of these players' turns in it. */
function tickAll(players) {
  for (const f of players) f.tick++;
  core.World.processCycle++;
  core.TaskManager.process();
  for (const f of players) {
    f.connection.processTurnPackets();
    core.TaskManager.processWalkTo(f.player.getIndex());
    f.player.getMovementQueue().process();
    f.player.getSession().flushClient(core.World.processCycle);
    f.player.resetUpdating();
  }
}

const doorClick = (name, [x, y]) => ({ type: "object_option", id: id(name), x, y, clickType: 1 });
const told = (f) => f.messages.filter((m) => /^You use your Shade key/.test(m.text)).map((m) => m.tick);

test("a second player who reaches them while they stand open gets nothing and does not hold them; their next click opens them", async (t) => {
  const a = actor(t, 3484, true), b = actor(t, 3485, true, 3323), near = actor(t, 3487, false);
  a.tick = b.tick = near.tick = 0;
  watchLocs(near, near);
  await a.connection.dispatch([doorClick("shadelairentrancer", RIGHT)]);
  await b.connection.dispatch([doorClick("shadelairentrancel", LEFT)]);
  for (let i = 0; i < 8; i++) tickAll([a, b, near]);
  const [first] = told(a);
  assert.deepEqual([told(b), inside(where(a)), inside(where(b))], [[], true, false]);
  assert.deepEqual(ordered(near.locs), swing(first + 1));
  await b.connection.dispatch([doorClick("shadelairentrancel", LEFT)]);
  for (let i = 0; i < 6; i++) tickAll([a, b, near]);
  assert.deepEqual([told(b).length, inside(where(b))], [1, true]);
  assert.deepEqual(ordered(near.locs).slice(4), swing(told(b)[0] + 1));
});

test("two openings a tick apart: both leaves stay open 2 ticks from the later one, and nothing is sent twice", async (t) => {
  // The first opening takes the shut leaves away, so no click gets here; the second goes straight to the handler.
  const { entrance } = require("../plugins/minigames/shadesofmortton/Catacombs.ShadesOfMortton.js");
  const a = actor(t, 3484, true), b = actor(t, 3485, true), near = actor(t, 3487, false);
  a.tick = b.tick = near.tick = 0;
  watchLocs(near, near);
  const left = core.MapObjects.get(id("shadelairentrancel"), new core.Location(...LEFT, 0), null);
  await a.connection.dispatch([doorClick("shadelairentrancer", RIGHT)]);
  tickAll([a, b, near]);
  const [first] = told(a);
  assert.equal(first, 1);
  tickAll([a, b, near]);
  entrance({ player: b.player, object: left });
  for (let i = 0; i < 6; i++) tickAll([a, b, near]);
  assert.deepEqual(ordered(near.locs), swing(first + 1, 3));
  assert.deepEqual([inside(where(a)), inside(where(b))], [true, true]);
  assert.deepEqual([open(), closed()], [[false, false], [true, true]]);
});

test("an opened chest takes the closed one's place for its 4 ticks, then the closed one is back", async (t) => {
  const X = 3461, Y = 9694; // a silver chest of the map (shades-of-mortton.test.cjs)
  core.RegionManager.loadMapFiles(X, Y);
  const at = (name) => core.MapObjects.get(id(name), new core.Location(X, Y, 0), null) != null;
  const closedName = ["bloodred", "brown", "crimson", "black", "purple"].map((colour) => `shadechest_silver_${colour}`).find((name) => id(name) != null && at(name));
  assert.ok(closedName, "the map has its closed chest");
  const f = actor(t, 3484, false);
  f.player.getInventory().add(new core.Item(core.CacheDefinitions.getObjId(closedName.replace("shadechest", "shadekey")), 1), false);
  const object = core.MapObjects.get(id(closedName), new core.Location(X, Y, 0), null);
  h.PM.emitObjectInteraction({ player: f.player, object, objectId: object.getId(), definition: object.getDefinition(), clickType: 1, option: "open", location: { x: X, y: Y, z: 0 }, handled: false });
  const seen = [];
  for (let i = 0; i < 6; i++) { seen.push(at(closedName)); h.tick(f); }
  assert.deepEqual(seen, [false, false, false, false, true, true]);
});
