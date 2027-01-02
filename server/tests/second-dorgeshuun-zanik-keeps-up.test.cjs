// Run after `yarn build`: node --test tests/second-dorgeshuun-zanik-keeps-up.test.cjs
//
// Back in the water mill's cellar after a death there, against the two public normal-world recordings that have it
// (revision 243): A is rsprox.com 1b129b1ce3e843878fbbef7a854ec8f8 from tick 7673, B is rsprox.com
// 3501e226db054b27b1dcbb7a6652c65d from tick 4787. Real Player, PlayerSession and ClientConnection, the real plugins,
// cache and map; the clicks are packets and every tick is World.process. No client ran.
// The fixture sets the stage, the levels and the starting tile by hand; a guard's death is his hitpoints set to 0.
// Most tests start from the saved count a death leaves; the death itself is played in three of them.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { STAGE, BIT } = require("../plugins/quests/deathtothedorgeshuun/Script.DeathToTheDorgeshuun");

const GUARDS_DEAD = 2283;
/** What a death in the cellar adds to the guards' bits (1, 2 and 4). */
const DIED = 8;
const SHOT = 5998, CLIMB = 828;
const BACK = /^\S+! Thank goodness you're all right!/;
const FOUL = "Saradomin protect me from this foul goblin!";
const BITS = BIT.DUKE | BIT.COMMON | BIT.AERECK | BIT.GOBLIN | BIT.SHOP | BIT.MET_ZANIK | BIT.SUN | BIT.MEETING | BIT.IN_MILL;
let core, N;

before(async () => {
  h.key = "death_to_the_dorgeshuun";
  await h.setup([[3230, 3286], [2000, 5086], [3222, 3218]], { definitions: true });
  core = h.core;
  N = core.NpcIdentifiers;
});
after(() => h.teardown());

const area = (f) => f.player.getPrivateArea();
const at = (f, mobile) => { const tile = area(f).toSource(mobile.getLocation()); return [tile.getX(), tile.getY()]; };
const cast = (f, ...ids) => [...core.World.getNpcs()].filter((npc) => npc?.isRegistered() && npc.__questSceneOwner === f.player && ids.includes(npc.getId()));
const guards = (f) => cast(f, N.GUARD);
const sigmund = (f) => cast(f, N.SIGMUND, N.SIGMUND_2, N.SIGMUND_5)[0];
const zanik = (f) => cast(f, N.ZANIK_10, N.ZANIK_7)[0];
const text = (f) => h.shown(f)?.text ?? "";
const dead = (f) => f.calls.filter(({ name, args }) => name === "sendVarbit" && args[0] === GUARDS_DEAD).at(-1)?.args[1];

/** One tick; what Zanik and Sigmund did in it goes to `f.did` with what the player's tick number was. */
function go(f, count = 1) {
  for (let i = 0; i < count; i++) {
    f.tick++;
    core.World.process();
    for (const npc of [zanik(f), sigmund(f)]) if (npc && !npc.__watched) watch(f, npc);
  }
}
function watch(f, npc) {
  npc.__watched = true;
  const animate = npc.performAnimation.bind(npc), chat = npc.forceChat.bind(npc);
  npc.performAnimation = (animation) => { if (animation) f.did.push([f.tick, npc.getId(), animation.getId()]); return animate(animation); };
  npc.forceChat = (words) => { f.did.push([f.tick, npc.getId(), words]); return chat(words); };
}
function until(f, done, what, limit = 30) {
  for (let i = 0; i < limit; i++) { if (done()) return i; go(f); }
  assert.fail(`${what} within ${limit} ticks; the chat: ${text(f)}`);
}
const send = (f, packet) => f.connection.dispatch([packet]);
const walk = (f, x, y) => { const tile = area(f).sourceTile(x, y, 0); return send(f, { type: "move", worldX: tile.getX(), worldY: tile.getY(), modifierFlags: 0, run: true }); };
const attack = (f, npc) => send(f, { type: "npc_option", index: npc.getIndex(), clickType: 2 });
const goOn = (f) => send(f, { type: "dialogue_continue", widgetId: (f.player.getPacketSender().getChatboxGroupId() << 16) | 5, childIndex: -1 });
function kill(f, npc) { npc.getCombat().addDamage(f.player, npc.getHitpoints()); npc.setHitpoints(0); npc.appendDeath(); until(f, () => !npc.isRegistered(), "his end"); }

function actor(t, { mask = DIED, stage = STAGE.MILL } = {}) {
  const f = h.actor(t, {
    stage, at: [3230, 3285, 0], done: ["the_lost_tribe", "tears_of_guthix"],
    attributes: { "account:onboarded": true, "quest.death_to_the_dorgeshuun.bits": BITS, "death-to-the-dorgeshuun:mill-guards-dead": mask },
  });
  const skills = f.player.getSkillManager();
  for (const skill of [core.Skill.ATTACK, core.Skill.STRENGTH, core.Skill.DEFENCE, core.Skill.HITPOINTS]) skills.setMaxLevels(skill, 90, false).setCurrentLevels(skill, 90, false);
  f.player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets());
  f.did = [];
  go(f, 2);
  return f;
}

/** The trapdoor's click, to the tick the player stands in the cellar. */
async function down(f) {
  await send(f, { type: "object_option", id: 15765, x: 3230, y: 3286, clickType: 1 });
  until(f, () => area(f), "the cellar", 8);
}
/** A return, with her line read. */
async function back(t, options) {
  const f = actor(t, options);
  await down(f);
  await hear(f);
  return f;
}
async function hear(f) {
  until(f, () => text(f), "her line", 3);
  await goOn(f);
  go(f, 2);
  assert.equal(text(f), "");
}
/** Dies in the cellar, and is put by the trapdoor again. */
function die(f) {
  f.player.setHitpoints(0);
  f.player.appendDeath();
  until(f, () => !area(f) && f.player.getHitpoints() > 0, "the respawn");
  go(f, 4);
  assert.equal(cast(f, N.GUARD, N.ZANIK_10, N.SIGMUND_2).length, 0, "nothing of the cellar is left");
  f.player.moveTo(new core.Location(3230, 3285, 0));
  go(f, 2);
}
/** Up the ladder, by "Don't worry, I'll be back!". */
async function up(f) {
  const ladder = area(f).sourceTile(2024, 5087, 0);
  f.player.moveTo(area(f).sourceTile(2024, 5088, 0));
  go(f);
  await send(f, { type: "object_option", id: core.ObjectIdentifiers.LADDER_185, x: ladder.getX(), y: ladder.getY(), clickType: 1 });
  until(f, () => text(f), "her plea", 6);
  for (let i = 0; i < 12 && area(f); i++) {
    const group = f.player.getPacketSender().getChatboxGroupId();
    if (group === 219) await send(f, { type: "dialogue_continue", widgetId: (219 << 16) | 1, childIndex: 2 });
    else if (text(f)) await goOn(f);
    go(f);
  }
  until(f, () => !area(f), "the way up", 6);
  go(f, 2);
}
/** As both players did: along the row to `x`, and no further. */
async function runTo(f, x, y = 5088) {
  await walk(f, x, y);
  until(f, () => String(at(f, f.player)) === String([x, y]), `the run to ${x}, ${y}`);
}

const apart = (a, b) => Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]));
/** A tick in which nobody falls. */
function unhurt(f) {
  f.player.setHitpoints(90);
  for (const npc of guards(f)) npc.setHitpoints(40);
  go(f);
}

const shots = (f) => f.did.filter(([, , what]) => what === SHOT).map(([tick]) => tick);
const beside = (f) => guards(f).some((npc) => apart(at(f, npc), at(f, f.player)) <= 2 && npc.getCombat().getTarget() === f.player);

// The engine ends an NPC's follow once the one it follows is more than 15 tiles off (MovementQueue.processFollowing),
// and fightOn asks her to follow only on the tick she stops shooting. She walks, the player runs.
/** With a guard on the player, they have Zanik near, and she is shooting. */
function helped(f, tile, since) {
  assert.deepEqual(at(f, f.player), tile);
  assert.ok(beside(f), "a guard is on the player");
  const far = apart(at(f, zanik(f)), at(f, f.player)), last = shots(f).at(-1) ?? 0;
  assert.ok(far <= 7 && last > since, `60 ticks later Zanik is on ${at(f, zanik(f))}, ${far} tiles off; her last shot: tick ${last}, looked for after ${since}`);
}

test("the longest straight run, from the ladder past Sigmund: Zanik comes after the player and shoots", async (t) => {
  const f = await back(t), since = f.tick;
  await walk(f, 1994, 5088);
  for (let i = 0; i < 60; i++) unhurt(f);
  helped(f, [1994, 5088], since);
});

test("a fight by the ladder and then a run to Sigmund's end: Zanik comes after the player and shoots on", async (t) => {
  const f = await back(t);
  await walk(f, 2008, 5088);
  for (let i = 0; i < 9; i++) unhurt(f);
  await walk(f, 2024, 5088);
  for (let i = 0; i < 20; i++) unhurt(f);
  await walk(f, 2004, 5088);
  const since = f.tick + 20;
  for (let i = 0; i < 60; i++) unhurt(f);
  helped(f, [2004, 5088], since);
});
