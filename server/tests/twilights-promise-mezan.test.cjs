// Run after `yarn build`: node --test tests/twilights-promise-mezan.test.cjs
//
// Mezan's sparring match as the public recordings in docs/quests/twilights-promise/README.md show it (for example
// rsprox.com 7c529e18 ticks 1327-1415). Real packets, every plugin, the real combat, cache and map; the fighters are
// ticked as World.process ticks them.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const MEZAN_ROOT = 13396, FIGHTER = 12916, LOBBY = [1803, 9521, 0];
const HUD_NPC = 1683, HUD_HP = 6099, HUD_MAX = 6100, HUD_BOSS = 12401;
const MEZAN_HP = 100;
let core;

before(async () => {
  h.key = "twilights_promise";
  await h.setup([LOBBY, [1824, 3102]], { definitions: true });
  core = h.core;
});
after(() => h.teardown());

function tick(f) {
  h.tick(f);
  if (f.mezan?.isRegistered()) f.mezan.process();
  f.player.getCombat().getHitQueue().process(core.World.getProcessCycle());
}
const ticks = (f, count) => { for (let i = 0; i < count; i++) tick(f); };

/** A player on the tick the arena loads, one more talk after Mezan asked for the match. */
async function arena(t) {
  const f = h.actor(t, { stage: 20, at: LOBBY, done: ["children_of_the_sun"], attributes: { "quest.twilights_promise.recruits": 1 << 6 } });
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  for (const skill of [core.Skill.HITPOINTS, core.Skill.DEFENCE, core.Skill.ATTACK]) {
    f.player.getSkillManager().setMaxLevels(skill, 99);
    f.player.getSkillManager().setCurrentLevel(skill, 99, false);
  }
  await h.talk(f, h.spawn(f, MEZAN_ROOT, [1804, 9521, 0]));
  for (let i = 0; i < 10 && h.shown(f)?.who !== "menu"; i++) await h.continueLine(f);
  await h.choose(f, "I'm ready. Let's do this.");
  for (let i = 0; i < 6 && h.shown(f); i++) await h.continueLine(f);
  for (let i = 0; i < 6 && !f.player.getPrivateArea(); i++) h.tick(f);
  f.mezan = [...core.World.getNpcs(), ...core.World.getAddNPCQueue()].find((npc) => npc?.getId() === FIGHTER && npc.__questSceneOwner === f.player);
  const queue = core.World.getAddNPCQueue(); // what World.process does with a queued spawn
  if (queue.includes(f.mezan)) { queue.splice(queue.indexOf(f.mezan), 1); core.World.getNpcs().add(f.mezan); }
  f.npcs.push(f.mezan);
  const say = f.mezan.forceChat.bind(f.mezan);
  f.lines = [];
  f.mezan.forceChat = (text) => { f.lines.push([f.tick, text]); return say(text); };
  f.from = f.tick;
  return f;
}

/** A blow of the player's that lands on the next tick, for `damage`; 0 is a miss, or a spell's splash. */
const blow = (f, style, damage = 1) => core.CombatFactory.addPendingHit(
  new core.PendingHit(f.player, f.mezan, core.CombatFactory[`${style}_COMBAT`], { delay: 0, damage, rollAccuracy: false, handleAfterHitEffects: damage > 0 }));

const varbits = (f, id) => f.calls.filter(({ name, args }) => name === "sendVarbit" && args[0] === id).map(({ tick: at, args }) => [at - f.from, args[1]]);
const hudNpc = (f) => f.calls.filter(({ name, args }) => name === "sendConfig" && args[0] === HUD_NPC).map(({ tick: at, args }) => [at - f.from, args[1]]);
const prayerSounds = (f) => f.calls.filter(({ name, args }) => name === "sendSoundEffect" && [2675, 2676, 2677].includes(args[0])).map(({ tick: at, args }) => [at, args[0]]);

test("he comes for the player as the arena loads, and his health bar shows after four ticks", async (t) => {
  const f = await arena(t);
  const start = f.mezan.getLocation().getY();
  tick(f);
  assert.ok(f.mezan.getCombat().getTarget() === f.player);
  ticks(f, 2);
  assert.ok(f.mezan.getLocation().getY() < start, "on his way");
  assert.deepEqual(hudNpc(f), []);
  tick(f);
  assert.deepEqual(hudNpc(f), [[4, FIGHTER]]);
  assert.deepEqual(varbits(f, HUD_BOSS), [[4, 1]]);
  assert.deepEqual(varbits(f, HUD_MAX), [[4, MEZAN_HP]]);
  f.mezan.getCombat().getHitQueue().addPendingDamage([new core.HitDamage(7, core.HitMask.RED)]);
  tick(f);
  assert.equal(varbits(f, HUD_HP).at(-1)[1], MEZAN_HP - 7);
});

for (const [style, sound] of [["MELEE", 2676], ["RANGED", 2677], ["MAGIC", 2675]]) {
  test(`his call on protection from ${style.toLowerCase()} is heard`, async (t) => {
    const f = await arena(t);
    ticks(f, 5);
    for (let i = 0; i < 3; i++) { blow(f, style); ticks(f, 2); }
    assert.deepEqual(prayerSounds(f), []);
    blow(f, style);
    tick(f);
    const landed = f.tick;
    assert.equal(f.mezan.getHitpoints(), MEZAN_HP - 4, "the fourth lands unblocked");
    assert.deepEqual(prayerSounds(f), []);
    tick(f);
    assert.deepEqual(prayerSounds(f), [[landed + 1, sound]]);
    assert.equal(f.lines.at(-1)[0], landed + 1);
  });
}

test("beaten by the fourth blow in a style, he still calls on his god; by an earlier one he does not", async (t) => {
  for (const [blows, calls] of [[4, 1], [3, 0]]) {
    const f = await arena(t);
    ticks(f, 5);
    for (let i = 1; i < blows; i++) { blow(f, "MELEE"); ticks(f, 2); }
    blow(f, "MELEE", MEZAN_HP);
    ticks(f, 3);
    assert.equal(f.lines.length, calls);
    assert.deepEqual(prayerSounds(f).map(([, id]) => id), calls ? [2676] : []);
    assert.ok(!f.mezan.__tpProtecting, "no protection for a beaten man");
  }
});

test("a splash does not count toward the four; a miss with a weapon does", async (t) => {
  const f = await arena(t);
  ticks(f, 5);
  const strike = (style, damage) => { blow(f, style, damage); ticks(f, 2); };
  for (const damage of [1, 1, 1, 0]) strike("MAGIC", damage);
  assert.deepEqual(prayerSounds(f), [], "three spells and a splash");
  strike("MAGIC", 1);
  assert.deepEqual(prayerSounds(f).map(([, id]) => id), [2675]);
  for (const damage of [1, 0, 1, 0]) strike("MELEE", damage);
  assert.deepEqual(prayerSounds(f).map(([, id]) => id), [2675, 2676]);
});

test("a player who dies as he is beaten wakes where the death takes them, and he has no words for them", async (t) => {
  for (const offset of [-1, 0, 1, 2]) { // the player's last blow against his own, in ticks
    const f = await arena(t);
    ticks(f, 5);
    const die = () => f.player.getCombat().getHitQueue().addPendingDamage([new core.HitDamage(99, core.HitMask.RED)]);
    if (offset < 0) { die(); tick(f); }
    f.mezan.setHitpoints(0);
    const moves = [];
    const moveTo = f.player.moveTo.bind(f.player);
    f.player.moveTo = (to, ...rest) => { moves.push([to.getX(), to.getY()]); return moveTo(to, ...rest); };
    for (let i = 0; i < 20; i++) {
      if (i === offset) die();
      tick(f);
    }
    assert.ok(moves.length, `${offset}: the respawn`);
    assert.deepEqual(moves.filter(([x, y]) => x === LOBBY[0] && y === LOBBY[1]), [], `${offset}: not to the lobby`);
    assert.ok(!f.said.some(({ text }) => text.startsWith("You fought well")), `${offset}: ${JSON.stringify(f.said.slice(-2))}`);
    assert.equal(f.mezan.isRegistered(), false, `${offset}: the arena is gone`);
  }
});

test("the bar goes with the fade as he falls", async (t) => {
  const f = await arena(t);
  ticks(f, 5);
  const at = f.tick;
  f.mezan.setHitpoints(0);
  ticks(f, 3);
  assert.deepEqual(hudNpc(f).at(-1), [at + 2 - f.from, -1]);
  assert.deepEqual(varbits(f, HUD_BOSS).at(-1), [at + 2 - f.from, 0]);
});

test("leaving by the arena's exit takes the bar away, and one who leaves before it shows never sees it", async (t) => {
  for (const before of [6, 2]) {
    const f = await arena(t);
    ticks(f, before);
    f.player.moveTo(new core.Location(...LOBBY));
    ticks(f, 6);
    assert.equal(hudNpc(f).at(-1)?.[1] ?? -1, -1);
    assert.equal(f.mezan.isRegistered(), false);
  }
});
