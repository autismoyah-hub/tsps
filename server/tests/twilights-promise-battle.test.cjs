// Run after `yarn build`: node --test tests/twilights-promise-battle.test.cjs
//
// The cultist attack on the Teomat as the public recordings in docs/quests/twilights-promise/README.md show it (for
// example rsprox.com 7c529e18 ticks 2558-2700). Real packets, every plugin, the real combat, cache and map; the fighters
// are ticked as World.process ticks them.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const METZLI_ROOT = 13377, BESIDE_METZLI = [1449, 3193, 0];
const ITZLA = 12898, GUARDS = [12924, 12925, 12926, 12927], CULTISTS = [12918, 12919, 12920, 12921, 12922, 12923];
const SWINGS = { cultist: 386, guard: 401, itzla: 390 };
let core;

before(async () => {
  h.key = "twilights_promise";
  await h.setup([[1441, 3179], BESIDE_METZLI], { definitions: true });
  core = h.core;
});
after(() => h.teardown());

const fighting = (npc) => npc.isRegistered() && npc.getHitpoints() > 0;
const targetOf = (npc) => npc.getCombat().getTarget();

function tick(f) {
  h.tick(f);
  for (const npc of f.actors) if (npc.isRegistered()) npc.process();
  f.player.getCombat().getHitQueue().process(core.World.getProcessCycle());
}
const ticks = (f, count) => { for (let i = 0; i < count; i++) tick(f); };

/** A player on the tick the attack's copy of the Teomat loads (f.from). */
async function battle(t) {
  const f = h.actor(t, { stage: 44, at: BESIDE_METZLI, done: ["children_of_the_sun"] });
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  for (const skill of [core.Skill.HITPOINTS, core.Skill.DEFENCE]) {
    f.player.getSkillManager().setMaxLevels(skill, 99);
    f.player.getSkillManager().setCurrentLevel(skill, 99, false);
  }
  h.ticks(f, 3);
  const metzli = h.spawn(f, METZLI_ROOT, [1449, 3194, 0]);
  await f.connection.dispatch([{ type: "npc_option", index: metzli.getIndex(), clickType: 1 }]);
  for (let i = 0; i < 15 && !f.player.getPrivateArea(); i++) h.tick(f);
  f.from = f.tick;
  const queue = core.World.getAddNPCQueue(); // what World.process does with a queued spawn
  f.actors = [...core.World.getNpcs(), ...queue].filter((npc) => npc?.__questSceneOwner === f.player);
  for (const npc of f.actors) {
    if (queue.includes(npc)) { queue.splice(queue.indexOf(npc), 1); core.World.getNpcs().add(npc); }
    npc.swings = [];
    const animate = npc.performAnimation.bind(npc);
    npc.performAnimation = (animation) => { npc.swings.push([f.tick - f.from, animation.getId()]); return animate(animation); };
  }
  f.npcs.push(...f.actors);
  f.cultists = f.actors.filter((npc) => CULTISTS.includes(npc.getId()));
  f.guards = f.actors.filter((npc) => GUARDS.includes(npc.getId()));
  f.itzla = f.actors.find((npc) => npc.getId() === ITZLA);
  assert.equal(f.cultists.length, 8);
  assert.equal(f.guards.length, 4);
  return f;
}
const first = (npc, id) => npc.swings.find(([, animation]) => animation === id)?.[0];
const defeats = (f) => f.messages.filter(({ text }) => text.startsWith("Enemies Defeated:")).map(({ text }) => text);
const hit = (npc, damage) => npc.getCombat().getHitQueue().addPendingDamage([new core.HitDamage(damage, core.HitMask.RED)]);

test("the cultists strike as the screen comes back and the allies answer two ticks later, then every four ticks", async (t) => {
  const f = await battle(t);
  ticks(f, 12);
  const adjacent = f.cultists.filter((npc) => [12919, 12923].includes(npc.getId()));
  for (const npc of adjacent) assert.equal(first(npc, SWINGS.cultist), 2);
  for (const npc of f.guards) assert.deepEqual(npc.swings.filter(([, id]) => id === SWINGS.guard).map(([at]) => at).slice(0, 2), [4, 8]);
  assert.equal(first(f.itzla, SWINGS.itzla), 4);
  assert.equal(targetOf(f.guards.find((npc) => npc.getId() === 12925)).getId(), 12923, "the attacker beside him, not the one still running up");
  assert.equal(f.cultists.filter((npc) => targetOf(npc) === f.player).length, 1);
});

test("the fighters' hitpoints and hits: guards 28 and up to 4, Itzla 80 and up to 6", async (t) => {
  const f = await battle(t);
  for (const npc of f.guards) assert.deepEqual([npc.getMaxHitpoints(), npc.getCurrentDefinition().getMaxHit()], [28, 4]);
  assert.deepEqual([f.itzla.getMaxHitpoints(), f.itzla.getCurrentDefinition().getMaxHit()], [80, 6]);
});

test("a guard can fall, and his attackers find someone else two ticks later", async (t) => {
  const f = await battle(t);
  ticks(f, 6);
  const guard = f.guards.find((npc) => npc.getId() === 12924);
  const attackers = f.cultists.filter((npc) => targetOf(npc) === guard);
  assert.equal(attackers.length, 2);
  hit(guard, 28);
  for (let i = 0; i < 3 && guard.getHitpoints() > 0; i++) tick(f);
  assert.equal(guard.getHitpoints(), 0);
  ticks(f, 4);
  for (const npc of attackers) assert.ok(targetOf(npc) === f.player || fighting(targetOf(npc)), "on to another");
  assert.ok(guard.swings.some(([, id]) => id === 836), "he falls");
  assert.deepEqual(defeats(f), []);
});

test("an ally whose cultist falls takes on another, and the kill counts", async (t) => {
  const f = await battle(t);
  ticks(f, 6);
  const beaten = targetOf(f.itzla);
  hit(beaten, 25);
  ticks(f, 6);
  assert.deepEqual(defeats(f), ["Enemies Defeated: 1/8"]);
  assert.ok(targetOf(f.itzla) !== beaten);
  assert.ok(fighting(targetOf(f.itzla)));
});

test("a cultist the player hits turns on them", async (t) => {
  const f = await battle(t);
  ticks(f, 6);
  const cultist = f.cultists.find((npc) => npc.getId() === 12923);
  assert.ok(targetOf(cultist) !== f.player);
  core.CombatFactory.addPendingHit(new core.PendingHit(f.player, cultist, core.CombatFactory.MELEE_COMBAT, { delay: 0, damage: 1, rollAccuracy: false }));
  ticks(f, 2);
  assert.ok(targetOf(cultist) === f.player);
});

test("Itzla never falls", async (t) => {
  const f = await battle(t);
  ticks(f, 6);
  hit(f.itzla, 80);
  ticks(f, 5);
  assert.equal(f.itzla.isRegistered(), true);
  assert.ok(f.itzla.getHitpoints() > 70);
  assert.ok(fighting(targetOf(f.itzla)));
});

test("the eight fall one after another, whoever beats them, and the aftermath follows three ticks after the last", async (t) => {
  const f = await battle(t);
  ticks(f, 6);
  for (const npc of f.cultists) {
    hit(npc, 25);
    ticks(f, 1);
  }
  assert.deepEqual(defeats(f), [1, 2, 3, 4, 5, 6, 7, 8].map((count) => `Enemies Defeated: ${count}/8`));
  assert.equal(h.stage(f), 44);
  for (let i = 0; i < 4 && h.stage(f) < 46; i++) tick(f);
  assert.equal(h.stage(f), 46);
});

test("the Teomat's five Neltas walk about the copy without options", async (t) => {
  const f = await battle(t);
  const at = (npc) => { const tile = f.player.getPrivateArea().toSource(npc.getLocation()); return [tile.getX(), tile.getY()]; };
  const neltas = [[13265, 1448, 3178], [13266, 1449, 3185], [13270, 1442, 3190], [13271, 1454, 3180], [13276, 1457, 3191]]
    .map(([id, x, y]) => ({ npc: f.actors.find((npc) => npc.getId() === id), x, y, steps: 0 }));
  for (const { npc, x, y } of neltas) {
    assert.deepEqual(at(npc), [x, y]);
    assert.equal(npc.getEnabledOps(), 0);
  }
  for (let i = 0; i < 60; i++) {
    const before = neltas.map(({ npc }) => at(npc));
    tick(f);
    neltas.forEach((nelta, n) => {
      const [x, y] = at(nelta.npc);
      if (x !== before[n][0] || y !== before[n][1]) nelta.steps++;
      assert.ok(Math.max(Math.abs(x - nelta.x), Math.abs(y - nelta.y)) <= 5, `${nelta.npc.getId()} at ${x},${y}`);
    });
  }
  for (const { npc, steps } of neltas) assert.ok(steps > 0, `${npc.getId()} walks`);
});

test("a player who leaves takes the fighters with them, and nothing goes on fighting", async (t) => {
  for (const leave of [
    (f) => f.player.moveTo(new core.Location(...BESIDE_METZLI)),
    (f) => h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() }),
  ]) {
    const f = await battle(t);
    ticks(f, 6);
    leave(f);
    ticks(f, 6);
    assert.equal(f.actors.filter((npc) => npc.isRegistered()).length, 0);
    assert.equal(h.stage(f), 44);
  }
});

/** The aftermath's copy on the tick it loads, with the Prince ticked as the world ticks him. */
async function aftermath(t) {
  const f = await battle(t);
  ticks(f, 6);
  for (const npc of f.cultists) hit(npc, 25);
  const find = () => [...core.World.getNpcs(), ...core.World.getAddNPCQueue()].find((npc) => npc?.getId() === 12897 && npc.__questSceneOwner === f.player);
  for (let i = 0; i < 12 && !find(); i++) tick(f);
  f.prince = find();
  const queue = core.World.getAddNPCQueue();
  if (queue.includes(f.prince)) { queue.splice(queue.indexOf(f.prince), 1); core.World.getNpcs().add(f.prince); }
  f.actors.push(f.prince);
  f.npcs.push(f.prince);
  f.at = (mobile) => { const tile = f.player.getPrivateArea().toSource(mobile.getLocation()); return [tile.getX(), tile.getY()]; };
  return f;
}

test("in the aftermath the player and the Prince walk up to Servius, a tile a tick, whatever the player clicks", async (t) => {
  for (const clicks of [false, true]) {
    const f = await aftermath(t);
    f.player.setRunning(true);
    const player = [f.at(f.player)], prince = [f.at(f.prince)], from = f.tick, turns = [];
    const face = f.player.setPositionToFace.bind(f.player);
    f.player.setPositionToFace = (to, ...rest) => {
      if (to) turns.push([f.tick - from, f.player.getPrivateArea().toSource(to)]);
      return face(to, ...rest);
    };
    for (let i = 0; i < 7; i++) {
      if (clicks) {
        const at = f.player.getLocation();
        await f.connection.dispatch([{ type: "move", worldX: at.getX() - 1, worldY: at.getY() - 1, modifierFlags: 0, run: true }]);
      }
      tick(f);
      player.push(f.at(f.player));
      prince.push(f.at(f.prince));
    }
    assert.deepEqual(player, [1447, 1447, 1447, 1448, 1449, 1450, 1451, 1451].map((x) => [x, 3173]));
    assert.deepEqual(prince, [3177, 3177, 3177, 3176, 3175, 3174, 3174, 3174].map((y) => [1453, y]));
    assert.deepEqual(turns.map(([at, to]) => [at, to.getX(), to.getY()]), [[7, 1456, 3171]]);
    assert.equal(f.player.getMovementQueue().isMovementBlocked(), true);
  }
});

test("a player who leaves as they walk up is let go, and walks no further", async (t) => {
  const f = await aftermath(t);
  ticks(f, 4);
  f.player.moveTo(new core.Location(...BESIDE_METZLI));
  ticks(f, 4);
  const at = f.player.getLocation();
  assert.deepEqual([at.getX(), at.getY()], BESIDE_METZLI.slice(0, 2));
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  assert.equal(f.prince.isRegistered(), false);
});
