// Run after `yarn build`: node --test tests/cold-war-clicks.test.cjs
// What Cold War's guard must leave alone: a click from a distance walks there and then does what it says, Talk-to answers over
// another feature's box, and a box that opens during a walk outlives the steps already on their way. Real packets.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const { h, ZOO, ICEBERG, FARM, setup, ready } = require("./helpers/cold-war.cjs");
const { OTHER_BOXES, each, box } = require("./helpers/tears-of-guthix-interrupts.cjs");

before(async () => {
  h.key = "cold_war";
  await setup();
});
after(() => h.teardown());

const at = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY(), f.player.getLocation().getZ()];
const blocked = (f) => f.player.getMovementQueue().isMovementBlocked();
const option = (npc, f, name) => (npc.getCurrentDefinition?.(f.player) ?? npc.getDefinition()).getActions().indexOf(name) + 1;
const until = (f, done, limit = 14) => {
  for (let i = 0; i < limit && !done(); i++) h.tick(f);
  return done();
};
const DISTANCES = [2, 3, 5];

test("Larry's Talk-to, Tuxedo-time and Travel, the penguins' and the sheep's: from two, three and five tiles away", async () => {
  const talks = [
    ["Talk-to", 829, { stage: 15, tile: ICEBERG }],
    ["Tuxedo-time", 829, { stage: 105, tile: ICEBERG }],
    ["Travel", 829, { stage: 15, tile: ICEBERG }],
    ["Talk-to", 844, { stage: 75, tile: ICEBERG, suit: true }],
    ["Talk-to", 731, { stage: 45, tile: FARM, suit: true }],
  ];
  for (const [name, id, how] of talks) for (const away of DISTANCES) await each(async (t) => {
    const f = await ready(t, how), [px, py, pz] = how.tile, label = `${name} on ${id}, ${away} away`;
    const npc = h.spawn(f, id, id === 731 ? [px - away, py, pz] : [px, py + away, pz]);
    npc.getMovementQueue().setBlockMovement(true);
    // The sheep's option comes with its own definition for a player in the suit.
    const clickType = id === 731 ? 3 : option(npc, f, name);
    assert.ok(clickType > 0, label);
    await f.connection.dispatch([{ type: "npc_option", index: npc.getIndex(), clickType }]);
    assert.ok(until(f, () => h.shown(f) !== null || (name === "Travel" && blocked(f))), `${label}: answered`);
    if (name === "Travel") assert.ok(until(f, () => at(f).join() === "2706,3735,0", 16), `${label}: sails`);
  });
});

test("the quest's objects, from two, three and five tiles away", async () => {
  const things = [
    ["the snow patch", { stage: 5, tile: ICEBERG, move: [2667, 3993, 1] }, [21246, 2664, 3990], [0, 1], (f) => h.shown(f)?.text === "This looks like a good spot for a bird hide."],
    ["the boat", { stage: 25, tile: ICEBERG, move: [2657, 3988, 1] }, [21175, 2654, 3985], [1, 0], blocked],
    ["the outpost's hall door", { stage: 90, tile: ICEBERG, suit: true, move: [2658, 10371, 0] }, [21171, 2658, 10370], [0, 1], blocked],
    ["the booth", { stage: 120, tile: ICEBERG, suit: true, move: [2655, 10406, 0], attributes: { "cold-war:kgp": 2 } }, [21055, 2655, 10407], [0, -1], blocked],
    ["the chasm", { stage: 130, tile: [2656, 10423, 0] }, [21035, 2657, 10423], { 2: [2655, 10422], 3: [2654, 10421], 5: [2652, 10420] }, blocked], // the way 93016b8b t3801-3808 comes
  ];
  for (const [name, how, [id, x, y], way, done] of things) for (const away of DISTANCES) await each(async (t) => {
    const f = await ready(t, how), [px, py, pz] = how.move ?? how.tile;
    const [sx, sy] = Array.isArray(way) ? [px + way[0] * (away - 1), py + way[1] * (away - 1)] : way[away];
    f.player.moveTo(new h.core.Location(sx, sy, pz));
    h.ticks(f, 2);
    await f.connection.dispatch([{ type: "object_option", id, x, y, clickType: 1 }]);
    assert.ok(until(f, () => done(f)), `${name}, ${away} away: from ${at(f)}`);
  });
});

test("Talk-to answers over another feature's open box, and over a line of its own", async () => {
  for (const [what, open] of [...Object.entries(OTHER_BOXES), ["its own line", null]]) await each(async (t) => {
    const f = await ready(t, { stage: 5, tile: ZOO }), npc = h.spawn(f, 827, [ZOO[0] + 1, ZOO[1], ZOO[2]]);
    if (open) open(f);
    else await h.talk(f, npc);
    h.tick(f);
    const owner = box(f)[1];
    assert.notEqual(box(f)[0], -1, what);
    await f.connection.dispatch([{ type: "npc_option", index: npc.getIndex(), clickType: 1 }]);
    h.ticks(f, 3);
    assert.ok(h.shown(f) !== null && box(f)[1] !== owner, `${what}: Larry answers`);
    assert.notEqual(h.shown(f).text, "An unrelated line.", what);
  });
});

test("a box that opens during a walk stays while its steps run out, and a new walk click ends it", async (t) => {
  const f = await ready(t, { stage: 5, tile: ICEBERG, move: [2660, 3989, 1] });
  await f.connection.dispatch([{ type: "move", worldX: 2660, worldY: 3994, modifierFlags: 0, run: false }]);
  h.ticks(f, 2);
  const from = at(f).join();
  h.PM.emitObjectInteraction({ player: f.player, objectId: 21179, option: "Inspect", clickType: 1, location: { x: 2664, y: 3990, z: 1 }, handled: false,
    object: { getId: () => 21179, getDefinition: () => h.core.ObjectDefinition.forId(21179), getLocation: () => new h.core.Location(2664, 3990, 1) } });
  const line = "This looks like a good spot for a bird hide.";
  for (let i = 0; i < 6; i++) {
    assert.equal(h.shown(f)?.text, line, `tick ${i}, at ${at(f)}`);
    h.tick(f);
  }
  assert.notEqual(at(f).join(), from, "the walk went on");
  await f.connection.dispatch([{ type: "move", worldX: at(f)[0] + 1, worldY: at(f)[1], modifierFlags: 0, run: false }]);
  h.ticks(f, 2);
  assert.equal(h.shown(f), null);
});

test("a right move of the greeting made while walking has its line, which stays", async (t) => {
  const f = await ready(t, { stage: 45, tile: FARM, suit: true });
  await h.talk(f, h.spawn(f, 731, [FARM[0] + 1, FARM[1], FARM[2]]), 3);
  for (let i = 0; i < 20 && f.player.getPacketSender().getVarbit(3308) !== 1; i++) h.shown(f) ? await h.continueLine(f) : h.tick(f);
  await f.connection.dispatch([{ type: "move", worldX: FARM[0] - 3, worldY: FARM[1], modifierFlags: 0, run: false }]);
  h.tick(f);
  await f.connection.dispatch([{ type: "widget_action", widgetId: (223 << 16) | 4, groupId: 223, childId: 4, buttonNum: 1, opId: 1, slot: -1 }]);
  assert.ok(until(f, () => h.shown(f) !== null), "its line");
  const { text } = h.shown(f);
  h.ticks(f, 5);
  assert.equal(h.shown(f)?.text, text);
});
