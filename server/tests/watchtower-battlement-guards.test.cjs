// Run after `yarn build`: node --test tests/watchtower-battlement-guards.test.cjs
//
// The battlement of Gu'Tanoth and its guards, tick by tick, as five public rsprox.com recordings on normal worlds show them
// (docs/quests/watchtower/README.md, "The battlement"). Clicks are the client's packets; each tick moves before it answers,
// as the world's does. C = c526cb2390354bd5854b3d1e4a3718ce, E = 950ecc9a156649e2a304a68641c635e9,
// O = 34f6e1d09bac451abee0e0fa56a32c06, F = ff8c0d43d434436d80cd6e16bd4dec33, N = 4949afde480443119f8ff0991f42f31e.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

h.key = "watchtower";
h.tick = h.worldTick;
before(() => h.setup([[2507, 3011], [2500, 3016], [2507, 3020]]));
after(() => h.teardown());

const WALL = 2832, GUARD = 4371, BITS = "quest.watchtower.bits", FED = 1 << 11;
const CALL = "A nearby guard calls you over.";
const FIRST = "Oi! Where do you think you are going? You are for the cooking pot!";
const AGAIN = "Stop, creature! Oh it's you. Well, what have you got for us, then?";
const LAST = "Well, well, look at this. My favourite: rock cake! Okay, we will let it through.";

/** A player at `at` with the guards at `guards`; `log` gets [tick, what] from the next `mark` on. */
function actor(t, { at, guards = [], fed = false, asked = true, cake = false, stage = 4, run = true }) {
  const f = h.actor(t, { at: [...at, 0], stage });
  // After the stage, which sets the quest's varbits anew.
  if (asked) f.player.setAttribute("watchtower:varbits", { ...f.player.getAttribute("watchtower:varbits"), 3120: 1 });
  if (fed) f.player.setAttribute(BITS, FED);
  if (cake) f.player.getInventory().add(new h.core.Item(h.core.ItemIdentifiers.ROCK_CAKE, 1), false);
  f.player.setRunning(run);
  f.guards = guards.map((tile) => h.spawn(f, GUARD, [...tile, 0]));
  h.ticks(f, 3);
  f.log = [];
  const force = f.player.setForceMovement.bind(f.player);
  f.player.setForceMovement = (move) => {
    if (move) {
      const start = move.getStart(), end = move.getEnd();
      f.log.push([f.tick - f.zero, `climbs ${start.getX()},${start.getY()} ${start.getX() + end.getX()},${start.getY() + end.getY()} ${move.getSpeed()},${move.getReverseSpeed()}`]);
    }
    return force(move);
  };
  mark(f);
  return f;
}
const tile = (f) => `${f.player.getLocation().getX()},${f.player.getLocation().getY()}`;
function mark(f) {
  f.zero = f.tick;
  f.log.length = f.messages.length = f.calls.length = f.animations.length = 0;
  f.last = tile(f);
  f.line = h.shown(f)?.text;
}
/** One tick, its steps and lines added to the log. */
function tick(f) {
  h.tick(f);
  const now = f.tick - f.zero, line = h.shown(f)?.text;
  if (f.messages.some((m) => m.tick === f.tick && m.text === CALL)) f.log.push([now, "called"]);
  if (tile(f) !== f.last) f.log.push([now, `at ${f.last = tile(f)}`]);
  if (line && line !== f.line) f.log.push([now, line]);
  f.line = line;
}
const ticks = (f, count) => { for (let i = 0; i < count; i++) tick(f); };
const send = (f, packet) => f.connection.dispatch([packet]);
const clickWall = (f, y = 3011) => send(f, { type: "object_option", id: WALL, x: 2507, y, clickType: 1 });
const walk = (f, x, y) => send(f, { type: "move", worldX: x, worldY: y, modifierFlags: 0, run: false });
const cakes = (f) => f.player.getInventory().getAmount(h.core.ItemIdentifiers.ROCK_CAKE);
const fed = (f) => (Number(f.player.getAttribute(BITS)) & FED) !== 0;
const climbed = (f) => f.log.some(([, what]) => what.startsWith("climbs"));
const free = (f) => {
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false, "not held");
  assert.equal(f.player.getForceMovement() ?? null, null, "no move left");
};
/** Talks on to the guard's last line, which takes the cake. */
async function toLastLine(f) {
  for (let i = 0; i < 20 && h.shown(f)?.text !== LAST; i++) await h.continueLine(f);
  assert.equal(h.shown(f)?.text, LAST);
  assert.equal(cakes(f), 0);
}
async function close(f) {
  mark(f);
  const group = f.player.getPacketSender().getChatboxGroupId();
  await send(f, { type: "dialogue_continue", widgetId: (group << 16) | 5, childIndex: -1 });
}
async function given(t, { at, guard }) {
  const f = actor(t, { at, guards: [guard], cake: true });
  await h.talk(f, f.guards[0]);
  await toLastLine(f);
  return f;
}

test("standing at the wall: called in the tick the click counts, the player goes to the guard, who talks as they arrive (O t2021-2023, F t1890-1892)", async (t) => {
  const f = actor(t, { at: [2506, 3012], guards: [[2498, 3013], [2503, 3010]], cake: true });
  await clickWall(f, 3012);
  ticks(f, 4);
  assert.deepEqual(f.log, [[1, "called"], [2, "at 2505,3011"], [2, AGAIN]]);
});

test("walking up to the wall: called two ticks after arriving, the talk in the same tick when one run reaches the guard (E t17235-17237)", async (t) => {
  const f = actor(t, { at: [2505, 3011], guards: [[2502, 3011]], asked: false });
  await clickWall(f);
  ticks(f, 5);
  assert.deepEqual(f.log, [[1, "at 2506,3011"], [3, "called"], [3, "at 2504,3011"], [3, FIRST]]);
});

test("the nearer guard calls, also when both are four tiles off (C t6579-6580)", async (t) => {
  const f = actor(t, { at: [2506, 3011], guards: [[2502, 3014], [2502, 3012]], asked: false });
  await clickWall(f);
  ticks(f, 4);
  assert.deepEqual(f.log, [[1, "called"], [2, "at 2504,3012"], [2, FIRST]]);
  assert.equal(f.player.getInteractingMobile?.() ?? f.guards[1], f.guards[1]);
});

for (const [name, at, guard, steps, arrives] of [
  ["two runs from the guard (C t6629-6633)", [2502, 3014], [2500, 3014], ["at 2504,3012", "at 2506,3011"], 2],
  ["one run from the guard (E t17276-17278)", [2504, 3011], [2502, 3011], ["at 2506,3011"], 1],
  ["one step from the guard (O t2037-2039, F t1907-1909)", [2505, 3011], [2503, 3010], ["at 2506,3011"], 1],
]) {
  test(`the cake given, the player goes back and climbs two ticks after arriving: ${name}`, async (t) => {
    const f = await given(t, { at, guard });
    assert.ok(fed(f));
    await close(f);
    ticks(f, arrives + 6);
    assert.deepEqual(f.log, [...steps.map((step, i) => [i + 1, step]), [arrives + 2, "climbs 2506,3011 2508,3011 30,90"], [arrives + 4, "at 2508,3011"]]);
    assert.deepEqual(f.animations.filter(({ id }) => id === 839).map((a) => a.tick - f.zero), [arrives + 2]);
    assert.deepEqual(f.calls.filter((c) => c.name === "sendSoundEffect" && c.args[0] === 2453).map((c) => c.tick - f.zero), [arrives + 2]);
    free(f);
  });
}

test("the cake used on the guard ends in the same climb", async (t) => {
  const f = actor(t, { at: [2505, 3011], guards: [[2503, 3010]], cake: true });
  await send(f, { type: "item_on_npc", targetIndex: f.guards[0].getIndex(), itemId: h.core.ItemIdentifiers.ROCK_CAKE, slot: 0, widgetId: 149 << 16 });
  for (let i = 0; i < 5 && !h.shown(f); i++) tick(f);
  await toLastLine(f);
  await close(f);
  ticks(f, 7);
  assert.equal(tile(f), "2508,3011");
});

test("the wall with the guards fed: at once for a player who was standing (N t426), two ticks after the last step for one who walked (C t6811-6813)", async (t) => {
  const standing = actor(t, { at: [2506, 3012], fed: true });
  await clickWall(standing, 3012);
  ticks(standing, 4);
  assert.deepEqual(standing.log, [[1, "climbs 2506,3012 2508,3012 30,90"], [3, "at 2508,3012"]]);

  const back = actor(t, { at: [2510, 3012], fed: true });
  await send(back, { type: "move", worldX: 2508, worldY: 3011, modifierFlags: 0, run: true });
  ticks(back, 1);
  assert.equal(tile(back), "2508,3011");
  mark(back);
  await clickWall(back);
  ticks(back, 5);
  assert.deepEqual(back.log, [[2, "climbs 2508,3011 2506,3011 30,90"], [4, "at 2506,3011"]]);

  const walked = actor(t, { at: [2504, 3011], fed: true });
  await clickWall(walked);
  ticks(walked, 6);
  assert.deepEqual(walked.log, [[1, "at 2506,3011"], [3, "climbs 2506,3011 2508,3011 30,90"], [5, "at 2508,3011"]]);
});

test("after the quest nobody is called over, with or without a cake given", async (t) => {
  const f = actor(t, { at: [2506, 3011], guards: [[2503, 3010]], stage: 13 });
  await clickWall(f);
  ticks(f, 4);
  assert.deepEqual(f.log.map(([, what]) => what), ["climbs 2506,3011 2508,3011 30,90", "at 2508,3011"]);
});

test("the talk left by walking away, or the first talk ended, climbs nothing", async (t) => {
  const f = await given(t, { at: [2505, 3011], guard: [2503, 3010] });
  mark(f);
  await walk(f, 2506, 3013);
  ticks(f, 8);
  assert.equal(climbed(f), false);
  assert.ok(fed(f), "the cake counts");

  const g = actor(t, { at: [2505, 3011], guards: [[2503, 3010]], asked: false });
  await h.converse(g, () => h.talk(g, g.guards[0]), ["But I am a friend to ogres..."]);
  h.ticks(g, 6);
  assert.equal(climbed(g), false);
  assert.equal(tile(g), "2505,3011");
});

test("a step elsewhere, a teleport, a death and a real logout on any tick of the way back: no climb from afar, no hold, the cake counted", async (t) => {
  const { Location } = h.core;
  const exits = {
    step: (f) => walk(f, 2500, 3016),
    teleport: (f) => f.player.moveTo(new Location(2500, 3020, 0)),
    death: (f) => f.player.setHitpoints(0),
    logout: (f) => f.player.onLogout(),
  };
  for (const [name, leave] of Object.entries(exits)) for (let after = 0; after < 6; after++) {
    const f = await given(t, { at: [2502, 3014], guard: [2500, 3014] });
    await close(f);
    ticks(f, after);
    const before = climbed(f);
    await leave(f);
    ticks(f, 8);
    assert.ok(fed(f) && cakes(f) === 0, `${name} after ${after}: the cake`);
    if (!before && name !== "logout" && after < 3) assert.equal(climbed(f), false, `${name} after ${after}: climbs`);
    if (name === "teleport") assert.equal(tile(f), "2500,3020", `${name} after ${after}`);
    free(f);
  }
});

test("walked off, or taken off, while the guard is about to call: no call; clicked twice in a tick: one call, one climb", async (t) => {
  for (const leave of [(f) => walk(f, 2500, 3016), (f) => f.player.moveTo(new h.core.Location(2500, 3020, 0))]) {
    const f = actor(t, { at: [2505, 3011], guards: [[2503, 3014]], asked: false });
    await clickWall(f);
    ticks(f, 1);
    await leave(f);
    ticks(f, 6);
    assert.equal(f.log.some(([, what]) => what === "called"), false);
    assert.equal(h.shown(f), null);
  }
  const twice = actor(t, { at: [2506, 3011], guards: [[2503, 3010]], asked: false });
  await clickWall(twice);
  await clickWall(twice);
  ticks(twice, 5);
  assert.equal(twice.messages.filter((m) => m.text === CALL).length, 1);
  const impatient = actor(t, { at: [2505, 3011], guards: [[2503, 3010]], asked: false });
  for (let i = 0; i < 2; i++) { await clickWall(impatient); ticks(impatient, 1); }
  ticks(impatient, 5);
  assert.equal(impatient.messages.filter((m) => m.text === CALL).length, 1, "clicked again during the wait");
  assert.equal(h.shown(impatient)?.text, FIRST);
  const over = actor(t, { at: [2506, 3011], fed: true });
  await clickWall(over);
  await clickWall(over);
  ticks(over, 5);
  assert.equal(over.log.filter(([, what]) => what.startsWith("climbs")).length, 1);
  assert.equal(tile(over), "2508,3011");
});
