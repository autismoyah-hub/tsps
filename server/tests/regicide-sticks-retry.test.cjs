// Pass on Isafdar's stick traps clicked again before the first step, through the connection's own queue: the server's timers run
// before the turn's clicks. Against rsprox.com 8085242c t2266-t2277 and bc569379 t7899-t7911, and rsprox.net 2972 t8037-t8042.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const h = require("./quest-capture-harness.cjs");
const { Server } = require("../dist/Server");

const BITS = "quest.regicide.varp329";
const PASS = { type: "object_option", id: 3922, x: 2235, y: 3181, clickType: 1 };
const SPRUNG = "You set off the trap as you pass.", PASSED = "You manage to skillfully pass the trap.";
let core;

before(async () => {
  h.key = "regicide";
  await h.setup([[2235, 3181], [2200, 3169], [3213, 3424]]);
  core = h.core;
});
after(() => h.teardown());

/** East of the sticks (x 2235-2237), one tile off. `roll.value`: 0 passes, 0.999 fails. */
function actor(t, { at = [2238, 3181, 0], failures = 0 } = {}) {
  const roll = { value: 0.999 };
  t.mock.method(Math, "random", () => roll.value);
  const f = h.actor(t, { stage: 8, at, done: ["underground_pass"], attributes: { [BITS]: failures << 12 } });
  for (const [skill, level] of [[core.Skill.AGILITY, 60], [core.Skill.HITPOINTS, 40]]) {
    f.player.getSkillManager().setMaxLevels(skill, level);
    f.player.getSkillManager().setCurrentLevel(skill, level, false);
  }
  const { connection } = f;
  f.player.getSession().setTurnPacketProcessor(
    () => connection.processTurnPackets(), () => connection.hasTurnInput(), () => connection.lastQueuedWorldClick(), () => connection.holdsWorldClick());
  tick(f);
  return Object.assign(f, { roll });
}
/** One tick, the packets waiting in the queue as it begins. */
function tick(f, ...packets) {
  f.connection.turnPackets.push(...packets);
  h.worldTick(f);
  f.player.getCombat().getHitQueue().process(core.World.processCycle);
}
const x = (f) => f.player.getLocation().getX();
const tile = (f) => { const at = f.player.getLocation(); return [at.getX(), at.getY(), at.getZ()]; };
const failures = (f) => (Number(f.player.getAttribute(BITS)) >>> 12) & 7;
const said = (f, text) => f.messages.filter((message) => message.text === text).length;
/** Clicks once and goes on to the tick the failure is counted in. */
function fail(f) {
  const had = failures(f);
  tick(f, PASS);
  for (let i = 0; i < 4 && failures(f) === had; i++) tick(f);
  assert.deepEqual([failures(f), x(f)], [had + 1, 2238], "counted, and not on the sticks yet");
}
const free = (f) => assert.deepEqual([f.player.getMovementQueue().isMovementBlocked(), f.player.getPacketSender().getVarbit(12393) > 0], [false, false]);

test("a failure not clicked again: the step, the spring and the hit a tick apart", (t) => {
  const f = actor(t);
  fail(f);
  tick(f);
  assert.deepEqual([x(f), said(f, SPRUNG)], [2237, 0]);
  tick(f);
  assert.deepEqual([x(f), said(f, SPRUNG), f.player.getHitpoints()], [2238, 1, 40]);
  tick(f); tick(f);
  assert.equal(f.player.getHitpoints(), 32);
  free(f);
});

test("clicked again and failed again, each tick: the trap springs when it would have, and one failure is counted", (t) => {
  const f = actor(t);
  fail(f);
  tick(f, PASS);
  assert.deepEqual([x(f), failures(f), said(f, SPRUNG)], [2237, 1, 0]);
  tick(f, PASS);
  assert.deepEqual([x(f), failures(f), said(f, SPRUNG)], [2238, 1, 1]);
  for (let i = 0; i < 6; i++) tick(f);
  assert.deepEqual([failures(f), said(f, SPRUNG), f.player.getHitpoints()], [1, 1, 32]);
  free(f);
});

test("clicked again and passed: no step onto the trap, the crossing starts the tick after that click, and the failure stays counted", (t) => {
  const f = actor(t);
  fail(f);
  f.roll.value = 0;
  tick(f, PASS);
  assert.deepEqual([x(f), failures(f)], [2238, 1]);
  tick(f);
  assert.equal(x(f), 2237);
  for (let i = 0; i < 8; i++) tick(f);
  assert.deepEqual([x(f), said(f, SPRUNG), said(f, PASSED), f.player.getHitpoints()], [2234, 0, 1, 40]);
  free(f);
});

test("two clicks in one tick make one try", (t) => {
  const f = actor(t);
  tick(f, PASS, PASS);
  for (let i = 0; i < 8; i++) tick(f);
  assert.deepEqual([failures(f), said(f, SPRUNG), f.player.getHitpoints()], [1, 1, 32]);
});

test("a walk clicked before the step does not stop the trap", (t) => {
  const f = actor(t);
  fail(f);
  tick(f, { type: "move", worldX: 2240, worldY: 3181, modifierFlags: 0, run: false });
  for (let i = 0; i < 6; i++) tick(f);
  assert.deepEqual([said(f, SPRUNG), failures(f)], [1, 1]);
  free(f);
});

test("four failures one after the other count four, then a pass counts none (bc569379 t4151-t4171)", (t) => {
  const f = actor(t);
  for (let i = 1; i <= 4; i++) {
    fail(f);
    for (let n = 0; n < 5; n++) tick(f);
    assert.deepEqual([x(f), failures(f), said(f, SPRUNG)], [2238, i, i]);
    f.player.setHitpoints(40);
  }
  f.roll.value = 0;
  tick(f, PASS);
  for (let i = 0; i < 9; i++) tick(f);
  assert.deepEqual([x(f), failures(f), said(f, PASSED)], [2234, 4, 1]);
});

for (const [when, clicks] of [["in the same tick", (step, pass) => [[step, pass]]], ["in the tick after the step", (step, pass) => [[step], [pass]]]]) {
  test(`stepping onto the sticks and clicking Pass from there, ${when}: the walk does not spring them (2972 t8037-t8042)`, (t) => {
    const f = actor(t, { at: [2199, 3169, 0] });
    f.roll.value = 0;
    for (const packets of clicks({ type: "move", worldX: 2200, worldY: 3169, modifierFlags: 0, run: false }, { ...PASS, x: 2200, y: 3169 })) tick(f, ...packets);
    for (let i = 0; i < 8; i++) tick(f);
    assert.deepEqual([tile(f), said(f, SPRUNG), said(f, PASSED), f.player.getHitpoints()], [[2202, 3169, 0], 0, 1, 40]);
    free(f);
  });
}

/** In the tick between the answer and the step. */
const GONE = {
  "a teleport": (f) => f.player.moveTo(new core.Location(3213, 3424, 0)),
  "a death": (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
};
for (const [what, leave] of Object.entries(GONE)) for (const again of [false, true]) {
  test(`${what} before the step${again ? ", with another click waiting," : ""} ends the try`, (t) => {
    const f = actor(t);
    fail(f);
    leave(f);
    tick(f, ...(again ? [PASS] : []));
    for (let i = 0; i < 12; i++) tick(f);
    assert.equal(said(f, SPRUNG), 0);
    assert.ok(x(f) > 2240 || x(f) === 2238, tile(f).join());
  });
}

test("a logout before the step: the player is gone, the failure is kept, and nothing springs", (t) => {
  const f = actor(t);
  fail(f);
  f.player.requestLogout();
  core.World.process();
  assert.equal(f.player.isRegistered(), false);
  for (let i = 0; i < 4; i++) core.World.process();
  assert.deepEqual([tile(f), failures(f), said(f, SPRUNG)], [[2238, 3181, 0], 1, 0]);
});

test("a server stop before the step, called off: the save holds the count and the place, and the player can act again", async (t) => {
  const f = actor(t);
  fail(f);
  const log = t.mock.method(console, "error", () => {});
  let saved = null;
  await Server.gracefulShutdown("test", "exit", { afterPersist() { saved = [tile(f), failures(f)]; throw new Error("called off"); } });
  log.mock.restore();
  assert.deepEqual(saved, [[2238, 3181, 0], 1]);
  for (let i = 0; i < 8; i++) tick(f);
  free(f);
  f.player.setHitpoints(40);
  f.roll.value = 0;
  tick(f, PASS);
  for (let i = 0; i < 9; i++) tick(f);
  assert.deepEqual([x(f), said(f, PASSED)], [2234, 1]);
});
