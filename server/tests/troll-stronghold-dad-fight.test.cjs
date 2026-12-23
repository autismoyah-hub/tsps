// Run after `yarn build`: node --test tests/troll-stronghold-dad-fight.test.cjs
//
// Dad's fight, from the first Attack to his surrender, against the four public rsprox.com recordings of the quest
// (docs/quests/troll-stronghold/README.md). Real packets, every plugin, cache and map; the hits go through CombatFactory.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { AreaManager } = require("../dist/game/model/areas/AreaManager");
const { CombatFactory } = require("../dist/game/content/combat/CombatFactory");
const { PendingHit } = require("../dist/game/content/combat/hit/PendingHit");

const ACCEPTED_VARBIT = 3, BEATEN_VARBIT = 5;
const ACCEPTED = "troll-stronghold:dad-accepted";
const ANSWER = "Tiny human brave. Dad squish!";
const YIELD = "Stop! You win. Not hurt Dad.";
const FIGHT_SOUND = 167;
const LUMBRIDGE = [3222, 3218, 0];
let core;

before(async () => {
  h.key = "troll_stronghold";
  await h.setup([[2897, 3618], [2911, 3612], [2916, 3629]], { definitions: true });
  core = h.core;
});
after(() => h.teardown());

/** A tick in World's order: the player steps before the walk to a loc looks for its arrival. */
function tick(f, count = 1) {
  for (let i = 0; i < count; i++) {
    f.tick++;
    core.World.processCycle++;
    core.TaskManager.process();
    f.connection.processTurnPackets();
    f.player.getMovementQueue().beginCycle();
    f.player.getMovementQueue().process();
    core.TaskManager.processWalkTo(f.player.getIndex());
    AreaManager.process(f.player);
    h.PM.updatePlayerZones(f.player);
    f.player.getSession().flushClient(core.World.processCycle);
    f.player.resetUpdating();
  }
}
/** Attack, clicked and read on the next tick. */
async function attackClick(f) {
  await f.connection.dispatch([{ type: "npc_option", index: f.dad.getIndex(), clickType: 2 }]);
  tick(f);
}
const move = (f, [x, y]) => f.connection.dispatch([{ type: "move", worldX: x, worldY: y, modifierFlags: 0, run: false }]);
const varbits = (f) => f.calls.filter(({ name, args }) => name === "sendVarbit" && [ACCEPTED_VARBIT, BEATEN_VARBIT].includes(args[0]))
  .map(({ args }) => args.slice(0, 2));
const fighting = (f) => ({ dad: f.dad.getCombat().getTarget() === f.player, player: f.player.getCombat().getTarget() === f.dad });
async function continueLine(f) {
  const group = f.player.getPacketSender().getChatboxGroupId();
  await f.connection.dispatch([{ type: "dialogue_continue", widgetId: (group << 16) | 5, childIndex: -1 }]);
  tick(f);
}

function actor(t, options = {}) {
  const f = h.actor(t, { stage: 10, at: [2905, 3612, 0], done: ["death_plateau"], ...options });
  f.dad = h.spawn(f, core.NpcIdentifiers.DAD, [2911, 3612, 0]);
  f.arrow = null;
  f.roars = [];
  const sender = f.player.getPacketSender();
  for (const [name, note] of [
    ["sendEntityHint", (npc) => { f.arrow = npc; }],
    ["clearHintArrow", () => { f.arrow = null; }],
    ["sendAreaSound", (id, x, y) => { if (id === FIGHT_SOUND) f.roars.push([f.tick, x, y]); }],
  ]) {
    const send = sender[name].bind(sender);
    sender[name] = (...args) => { note(...args); return send(...args); };
  }
  tick(f, 6); // a fresh login is busy for its first ticks
  f.calls.length = 0;
  t.after(() => { f.dad.getCombat().reset(); f.player.getCombat().reset(); });
  return f;
}

/** Melee hits of [player, damage], landing in one turn of Dad's. */
function hit(f, ...hits) {
  core.World.processCycle++;
  for (const [player, damage] of hits) {
    const pending = new PendingHit(player, f.dad, CombatFactory.getMethod(player));
    pending.setTotalDamage(damage);
    CombatFactory.executeHit(pending);
  }
  f.dad.getCombat().getHitQueue().process(core.World.getProcessCycle());
}

// ddea51bf t515, t522-523; eccb0e89 t479, t487-488; 13e499ba t7433, t7436-7437.
test("the first Attack: his answer, and the fight the tick after it is continued", async (t) => {
  const f = actor(t);
  await attackClick(f);
  assert.deepEqual(h.shown(f), { who: "Dad", text: ANSWER, npcId: core.NpcIdentifiers.DAD });
  assert.deepEqual(varbits(f), [[ACCEPTED_VARBIT, 1], [BEATEN_VARBIT, 0]]);
  tick(f, 7);
  assert.deepEqual(fighting(f), { dad: false, player: false }, "nobody fights while the line is up");
  assert.deepEqual([f.arrow, f.roars], [null, []]);
  await continueLine(f);
  assert.equal(h.shown(f), null);
  assert.deepEqual(fighting(f), { dad: false, player: false });
  tick(f);
  assert.deepEqual(fighting(f), { dad: true, player: true });
  assert.equal(f.arrow, f.dad);
  assert.deepEqual(f.roars, [[f.tick, 2911, 3612]]);
});

// 6246aaf5 t22032-22046: the line closed by something else; Dad comes, the player stands until the next Attack.
test("closing his answer starts Dad only, and the next Attack just attacks", async (t) => {
  const f = actor(t);
  await attackClick(f);
  tick(f, 2);
  await move(f, [2904, 3612]);
  tick(f, 2);
  assert.equal(h.shown(f), null);
  assert.deepEqual(fighting(f), { dad: true, player: false });
  await attackClick(f);
  assert.equal(h.shown(f), null, "no second answer");
  assert.equal(fighting(f).player, true);
  tick(f, 3);
  assert.equal(f.roars.length, 1);
});

test("taking up the challenge in his talk does the same", async (t) => {
  const f = actor(t, { at: [2910, 3612, 0] });
  await h.converse(f, () => h.talk(f, f.dad), ["I accept your challenge!"]);
  tick(f, 2);
  assert.deepEqual(varbits(f), [[ACCEPTED_VARBIT, 1], [BEATEN_VARBIT, 0]]);
  assert.equal(fighting(f).dad, true);
  assert.equal(f.arrow, f.dad);
});

test("an Attack clicked while walking stops the walk", async (t) => {
  const f = actor(t, { at: [2900, 3612, 0] });
  await move(f, [2907, 3612]);
  tick(f);
  await attackClick(f);
  const at = f.player.getLocation().getX();
  tick(f, 3);
  assert.equal(f.player.getLocation().getX(), at);
  assert.equal(h.shown(f).text, ANSWER);
});

// Fights on at 20: ddea51bf t606, eccb0e89 t596. Gives in at 19: 13e499ba t7474; 17: 6246aaf5 t22137; 10: eccb0e89 t601; 9: ddea51bf t611.
for (const [left, stops] of [[20, false], [19, true], [17, true], [10, true], [9, true]]) {
  test(`a hit that leaves him ${left} hitpoints ${stops ? "ends" : "doesn't end"} the fight`, (t) => {
    const f = actor(t, { at: [2910, 3612, 0], attributes: { [ACCEPTED]: true } });
    f.player.getCombat().attack(f.dad);
    f.dad.setHitpoints(left + 7);
    hit(f, [f.player, 7]);
    assert.equal(f.dad.getHitpoints(), left, "his bar shows what the hit left");
    assert.equal(h.stage(f), stops ? 20 : 10);
    assert.equal(h.shown(f)?.text, stops ? YIELD : undefined);
    if (!stops) return;
    assert.deepEqual(varbits(f).at(-1), [BEATEN_VARBIT, 1]);
    tick(f, 2);
    assert.deepEqual(fighting(f), { dad: false, player: false });
    assert.equal(f.dad.getHitpoints(), f.dad.getMaxHitpoints(), "ready for the next challenger");
    assert.equal(h.shown(f).text, YIELD);
  });
}

test("the arrow goes with his surrender", async (t) => {
  const f = actor(t);
  await attackClick(f);
  await continueLine(f);
  tick(f);
  assert.equal(f.arrow, f.dad);
  f.dad.setHitpoints(22);
  hit(f, [f.player, 5]);
  assert.equal(f.arrow, null);
});

test("a hit big enough to kill him ends it the same way", (t) => {
  const f = actor(t, { at: [2910, 3612, 0], attributes: { [ACCEPTED]: true } });
  f.dad.setHitpoints(25);
  hit(f, [f.player, 40]);
  assert.equal(h.stage(f), 20);
  assert.ok(f.dad.getHitpoints() > 0);
  assert.equal(h.shown(f).text, YIELD);
});

test("several hits in one tick: one surrender, for the player who hurt him most", (t) => {
  const f = actor(t, { at: [2910, 3612, 0], attributes: { [ACCEPTED]: true } });
  const other = actor(t, { at: [2910, 3613, 0], attributes: { [ACCEPTED]: true } });
  f.dad.setHitpoints(24);
  hit(f, [f.player, 6], [f.player, 3], [other.player, 4], [f.player, 30]);
  assert.deepEqual([h.stage(f), h.stage(other)], [20, 10]);
  assert.equal(h.shown(other), null);
  assert.equal(f.said.concat(h.shown(f)).filter(({ text }) => text === YIELD).length, 1);
  assert.equal(varbits(f).length, 2, "sent once");
  assert.ok(f.dad.getHitpoints() > 0);
  tick(f, 2);
  assert.equal(f.dad.getHitpoints(), f.dad.getMaxHitpoints());
  f.dad.setHitpoints(24);
  hit(f, [other.player, 6]);
  assert.equal(h.stage(other), 20, "and he gives in to the next one");
});

test("Prepare to die! still kills him", async (t) => {
  const f = actor(t, { at: [2910, 3612, 0], attributes: { [ACCEPTED]: true } });
  f.dad.setHitpoints(24);
  hit(f, [f.player, 6]);
  await h.converse(f, () => tick(f, 2), ["I'm not done yet! Prepare to die!"]);
  tick(f, 2);
  assert.equal(f.dad.getHitpoints(), 0);
});

const LEAVE = {
  "a teleport": (f) => core.TeleportHandler.teleport(f.player, new core.Location(...LUMBRIDGE), core.TeleportType.NORMAL, false),
  "being moved": (f) => f.player.moveTo(new core.Location(...LUMBRIDGE)),
  "a death": (f) => f.player.setHitpoints(0),
  "a logout": (f) => {
    h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    f.player.setRegistered(false);
  },
};
for (const [what, leave] of Object.entries(LEAVE)) {
  test(`${what} right after his answer: no fight`, async (t) => {
    const f = actor(t);
    await attackClick(f);
    await continueLine(f);
    leave(f);
    if (what !== "a logout") AreaManager.process(f.player);
    tick(f, 8);
    assert.deepEqual([f.dad.getCombat().getTarget() ?? null, f.roars, f.arrow], [null, [], null]);
  });
}

test("leaving the arena takes the arrow away", async (t) => {
  const f = actor(t);
  await attackClick(f);
  await continueLine(f);
  tick(f);
  f.player.moveTo(new core.Location(...LUMBRIDGE));
  tick(f, 2);
  assert.equal(f.arrow, null);
});

test("the player's tasks cancelled under his answer: the next Attack attacks", async (t) => {
  const f = actor(t);
  await attackClick(f);
  core.TaskManager.cancelTasks(f.player);
  await continueLine(f);
  tick(f, 2);
  await attackClick(f);
  assert.equal(h.shown(f), null);
  assert.equal(fighting(f).player, true);
});

test("the varbits at login", (t) => {
  for (const [stage, attributes, accepted, beaten] of [[10, {}, 0, 0], [10, { [ACCEPTED]: true }, 1, 0], [20, {}, 1, 1], [50, {}, 1, 1]]) {
    const f = actor(t, { stage, attributes });
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
    assert.deepEqual(varbits(f), [[ACCEPTED_VARBIT, accepted], [BEATEN_VARBIT, beaten]], `stage ${stage}`);
  }
});
