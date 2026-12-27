// Run after `yarn build`: node --test tests/shadow-of-the-storm-demon.test.cjs
//
// #2577, Agrith-Naar's pull. Rsprox 572 (rev 227): at t1385 he casts (sequence 69) with projectile 143
// at the player, two tiles out of melee, with sounds 3006 and 3007; at t1388 the player is moved with
// spotanim 409 and sound 1851. So it travels for 3 ticks at this distance. The condition is the Wiki's
// quest page: out of melee with Protect from Magic. It is the only pull in 572 and 3333. His next attack
// is 6 ticks after it, the only evidence for the rate; this test doesn't pin one.
// Where it lands and what he does then: rev 243, normal world 664, e188f12e1a404689a9a9a723708f8d32 t14-t300. He stands still from
// t13 to t22 with the player 5 to 14 tiles off; t23 the player is put a tile east of his south-west one, and he steps off at once
// and goes after them, casting at 4 tiles (t26) and walking up without a cast within 2 (t27-t30).
process.env.DISABLE_PLAYER_BOTS = "1";
const assert = require("node:assert/strict");
const path = require("node:path");
const { before, after, test } = require("node:test");
require("../dist/Server").Server.installProductionPathResolver();
const { CachePipeline } = require("../dist/game/cache/CachePipeline");
const { PluginManager: PM } = require("../dist/plugins/PluginManager");
const { CombatFactory } = require("../dist/game/content/combat/CombatFactory");
const { Player } = require("../dist/game/entity/impl/player/Player");
const { PlayerSession } = require("../dist/net/PlayerSession");
const { ClientConnection } = require("../dist/net/NetworkBuilder");
const QuestRuntime = require("../plugins/quests/QuestRuntime");

const OUT_OF_MELEE = [2720, 4903, 2];
const IN_MELEE = [2720, 4902, 2];
const STAGE_SUMMONED = 120;

let core;
let next = 9200;

before(async () => {
  await CachePipeline.initialize(path.resolve(__dirname, ".."));
  PM.loadFromDirectory(path.resolve(__dirname, "../plugins"));
  core = PM.getCoreApi();
  core.RegionManager.init();
  core.RegionManager.loadMapFiles(OUT_OF_MELEE[0], OUT_OF_MELEE[1]);
  PM.emitServerStartup({});
});
after(() => PM.emitServerShutdown({}));

const quest = () => QuestRuntime.getRegisteredQuests().find((entry) => entry.name === "Shadow of the Storm");

function fight(t, tile, protectMagic) {
  const channel = {
    kind: "test", remoteAddress: "127.0.0.1", isOpen: () => true, send: () => true,
    close() {}, onData() {}, onError() {}, onClose() {},
  };
  const p = new Player(new PlayerSession(channel));
  p.setIndex(next++);
  p.setUsername("demonqa" + p.getIndex());
  p.setRegistered(true);
  p.setLocation(new core.Location(tile[0], tile[1], tile[2]));
  p.needsPlacement = false;
  const c = new ClientConnection(channel);
  c.player = p;
  t.after(() => {
    PM.emitPlayerLogout({ player: p, username: p.getUsername() });
    p.setRegistered(false);
    core.TaskManager.cancelTasks(p.getIndex());
    core.TaskManager.cancelTasks(p);
  });
  quest().setStage(p, STAGE_SUMMONED);
  p.getInventory().add(new core.Item(core.ItemIdentifiers.SILVERLIGHT_2), false);
  PM.emitPlayerLogin({ player: p, username: p.getUsername(), isNewAccount: false });
  const demon = [...core.World.getNpcs()].find((npc) => npc.getOwner?.() === p && npc.getId() === core.NpcIdentifiers.AGRITH_NAAR);
  assert.ok(demon, "control: the fight restores the demon");
  p.setLocation(new core.Location(tile[0], tile[1], tile[2]));
  p.getPrayerActive()[core.PrayerHandler.PROTECT_FROM_MAGIC] = protectMagic;

  const projectiles = [];
  const createProjectile = core.Projectile.createProjectile.bind(core.Projectile);
  const holder = {};
  t.mock.method(core.Projectile, "createProjectile", (...args) => { projectiles.push(args[2]); return (holder.last = createProjectile(...args)); });
  const graphics = [];
  const performGraphic = p.performGraphic.bind(p);
  t.mock.method(p, "performGraphic", (graphic) => { graphics.push(graphic.getId()); return performGraphic(graphic); });
  const sounds = [];
  const sender = p.getPacketSender();
  const sendAreaSound = sender.sendAreaSound.bind(sender);
  t.mock.method(sender, "sendAreaSound", (id, ...rest) => { sounds.push(id); return sendAreaSound(id, ...rest); });
  return { p, demon, method: CombatFactory.getMethod(demon), projectiles, graphics, sounds, get lastProjectile() { return holder.last; } };
}

const at = (f) => [f.p.getLocation().getX(), f.p.getLocation().getY(), f.p.getLocation().getZ()];

const tileOf = (npc) => [npc.getLocation().getX(), npc.getLocation().getY()];
/** Whole ticks of the fight, his movement and attacks included; what he did in each. */
function rounds(f, count, before = () => {}) {
  const seen = [];
  for (let i = 0; i < count; i++) {
    before(i);
    const casts = f.projectiles.length, from = tileOf(f.demon);
    core.World.processCycle++;
    core.TaskManager.process();
    f.demon.process();
    // The end of a world tick: one who was moved in it is placed, and can be fought again.
    for (const mobile of [f.demon, f.p]) mobile.setNeedsPlacement(false);
    const to = tileOf(f.demon);
    seen.push({ cast: f.projectiles.length > casts, step: Math.max(Math.abs(to[0] - from[0]), Math.abs(to[1] - from[1])) });
  }
  return seen;
}
const moveTo = (f, x, y) => f.p.setLocation(new core.Location(x, y, 2));
/** His steps off the player, which are a random side each (Combat.stepOffDirection), all to the south: between the two torches there. */
const southward = (f) => { f.demon.getCombat().stepOffDirection = () => [0, -1]; };
/** How far the player is from his 3x3. */
function apart(f) {
  const [x, y] = tileOf(f.demon), [px, py] = at(f), gap = (low, p) => Math.max(low - p, p - (low + 2), 0);
  return Math.max(gap(x, px), gap(y, py));
}

function ticks(count) {
  for (let i = 0; i < count; i++) core.TaskManager.process();
}

test("the pull is cast, travels for three ticks, and then puts the player under him, a tile east of his south-west one", (t) => {
  const f = fight(t, OUT_OF_MELEE, true);
  f.method.start(f.demon, f.p);
  assert.deepEqual(f.projectiles, [143], "the grab's projectile, not Fire Blast's");
  assert.deepEqual(f.sounds, [3006, 3007], "the cast's sound, and the landing's");
  assert.deepEqual(at(f), OUT_OF_MELEE, "not moved on the cast");
  ticks(2);
  assert.deepEqual(at(f), OUT_OF_MELEE, "not moved while it travels");
  assert.deepEqual(f.graphics, []);
  ticks(1);
  assert.deepEqual(at(f), [tileOf(f.demon)[0] + 1, tileOf(f.demon)[1], 2], "moved when it lands");
  assert.deepEqual(f.graphics, [409]);
  assert.deepEqual(f.sounds, [3006, 3007, 1851]);
});

test("a player who walks into melee while it travels is not moved", (t) => {
  const f = fight(t, OUT_OF_MELEE, true);
  f.method.start(f.demon, f.p);
  f.p.setLocation(new core.Location(...IN_MELEE));
  ticks(3);
  assert.deepEqual(at(f), IN_MELEE);
  assert.deepEqual(f.graphics, []);
});

test("control: out of melee without Protect from Magic he casts Fire Blast, and nobody moves", (t) => {
  const f = fight(t, OUT_OF_MELEE, false);
  f.method.start(f.demon, f.p);
  assert.deepEqual(f.projectiles, [130]);
  ticks(3);
  assert.deepEqual(at(f), OUT_OF_MELEE);
});

/** Each graphic on the player with its delay, each sound with its delay. */
function spyLanding(t, f) {
  const shown = [];
  t.mock.method(f.p, "performGraphic", (graphic) => { shown.push([graphic.getId(), graphic.getDelay()]); });
  const heard = [];
  const sender = f.p.getPacketSender();
  const sendSoundEffect = sender.sendSoundEffect.bind(sender);
  t.mock.method(sender, "sendSoundEffect", (id, loops, delay, ...rest) => { heard.push([id, delay]); return sendSoundEffect(id, loops, delay, ...rest); });
  return { shown, heard };
}

function rollUntil(f, accurate, spy) {
  for (let i = 0; i < 5000; i++) {
    spy.shown.length = 0;
    spy.heard.length = 0;
    const [pending] = f.method.hits(f.demon, f.p);
    if (pending.isAccurate() === accurate) return pending;
  }
  assert.fail(`control: no ${accurate ? "accurate" : "missed"} roll in 5000`);
}

test("rsprox t2513: a Fire Blast that lands shows firebolt_impact (128) and fireblast_hit (156) as the projectile lands", (t) => {
  const f = fight(t, OUT_OF_MELEE, false);
  const onHim = [];
  t.mock.method(f.demon, "performGraphic", (graphic) => { onHim.push(graphic.getId()); });
  f.method.start(f.demon, f.p);
  assert.deepEqual(f.sounds, [155], "t2513: fireblast_cast_and_fire as an area sound on the cast");
  assert.deepEqual(onHim, [], "no cast graphic on him (none in the capture's 45 casts)");
  const timing = f.lastProjectile.getTiming();
  assert.equal(timing.startCycleOffset, 51);
  const spy = spyLanding(t, f);
  const hit = rollUntil(f, true, spy);
  const landing = timing.endCycleOffset;
  assert.ok(spy.shown.some(([id, delay]) => id === 128 && delay === landing), JSON.stringify(spy.shown));
  assert.ok(spy.heard.some(([id, delay]) => id === 156 && delay === landing), JSON.stringify(spy.heard));
  assert.equal(hit.getDelay?.() ?? hit.delay, core.Projectile.ticksToLand(landing));
});

test("rsprox t2235 (43 splashes): a missed Fire Blast splashes (85, spellfail 227) with no hitsplat", (t) => {
  const f = fight(t, OUT_OF_MELEE, false);
  f.method.start(f.demon, f.p);
  const landing = f.lastProjectile.getTiming().endCycleOffset;
  const spy = spyLanding(t, f);
  const miss = rollUntil(f, false, spy);
  assert.equal(miss.getHits().length, 0, "no hitsplat, not even a 0");
  assert.ok(spy.shown.some(([id, delay]) => id === 85 && delay === landing), JSON.stringify(spy.shown));
  assert.ok(spy.heard.some(([id, delay]) => id === 227 && delay === landing), JSON.stringify(spy.heard));
  assert.ok(!spy.shown.some(([id]) => id === 128));
});

test("control: in melee there is no pull", (t) => {
  const f = fight(t, IN_MELEE, true);
  f.method.start(f.demon, f.p);
  assert.deepEqual(f.projectiles, []);
  ticks(3);
  assert.deepEqual(at(f), IN_MELEE);
});

test("e188f12e t13-t22: until he has pulled the player he stands where he was summoned, and casts at any distance", (t) => {
  for (const tile of [[2720, 4884, 2], [2720, 4886, 2], [2719, 4894, 2], IN_MELEE]) {
    const f = fight(t, tile, false);
    f.p.setHitpoints(5000);
    f.demon.getCombat().attack(f.p);
    const seen = rounds(f, 24);
    assert.deepEqual(tileOf(f.demon), [2719, 4899], `from ${tile}`);
    assert.equal(seen.filter((r) => r.cast).length >= 5, tile !== IN_MELEE, "casts from afar, blows beside him");
  }
});

test("e188f12e t23-t30: after a pull he steps off the player and goes after them, casting on the way and not within two tiles", (t) => {
  const f = fight(t, [2720, 4890, 2], true);
  southward(f);
  f.p.setHitpoints(5000);
  f.demon.getCombat().attack(f.p);
  for (let i = 0; i < 12 && !f.graphics.includes(409); i++) rounds(f, 1);
  assert.ok(f.graphics.includes(409), "control: pulled");
  f.p.getPrayerActive()[core.PrayerHandler.PROTECT_FROM_MAGIC] = false;
  rounds(f, 6);
  assert.ok(apart(f) > 0, "off the player");
  // Off to the south, five tiles away: he comes, with a cast or two on the way, until he is beside them.
  moveTo(f, 2719, 4890);
  const far = apart(f);
  assert.ok(far >= 6, `control: ${far} tiles`);
  let cast = 0, within = 0;
  for (let i = 0; i < 20; i++) {
    const before = apart(f), [round] = rounds(f, 1);
    if (round.cast && before > 2) cast++;
    if (round.cast && before <= 2) within++;
  }
  assert.equal(apart(f), 1, `beside the player, from ${far}`);
  assert.ok(cast >= 1, "cast on the way");
  assert.equal(within, 0, "none within two tiles");
  assert.ok(core.CombatRange.canReach(f.demon, core.CombatFactory.MELEE_COMBAT, f.p), "in melee");
});

test("e188f12e t30-t294: after a pull, from a corner he can get no nearer from, he does nothing", (t) => {
  const f = fight(t, [2720, 4890, 2], true);
  southward(f);
  f.p.setHitpoints(5000);
  f.demon.getCombat().attack(f.p);
  for (let i = 0; i < 12 && !f.graphics.includes(409); i++) rounds(f, 1);
  f.p.getPrayerActive()[core.PrayerHandler.PROTECT_FROM_MAGIC] = false;
  // The torches at 2718,4895 and 2722,4895 stand beside the tile he reached there, 2719,4895.
  moveTo(f, 2718, 4894);
  rounds(f, 14);
  assert.deepEqual(tileOf(f.demon), [2719, 4895], "where the recording has him");
  const casts = f.projectiles.length;
  assert.deepEqual(rounds(f, 30).filter((r) => r.cast || r.step), []);
  assert.equal(f.projectiles.length, casts);
});

test("a pull that lands on one who is being shoved, or has been moved, moves nobody", (t) => {
  for (const [what, away] of [["a move to their own tile", (f) => f.p.moveTo(f.p.getLocation().clone())],
    ["a shove", (f) => f.p.setForceMovement(new core.ForceMovement(f.p.getLocation().clone(), new core.Location(0, 2, 0), 0, 60, 0, 0xffff))]]) {
    const f = fight(t, OUT_OF_MELEE, true);
    f.method.start(f.demon, f.p);
    away(f);
    ticks(4);
    assert.deepEqual(at(f), OUT_OF_MELEE, what);
    assert.deepEqual(f.graphics, [], what);
    f.p.setForceMovement(null);
  }
});
