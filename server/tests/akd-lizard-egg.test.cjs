// node --test tests/akd-lizard-egg.test.cjs   (after yarn build)
// A Kingdom Divided, the lizardman egg (rsprox.com 9405d6837b8244138374f753124a1f84 ticks 7505-7518 and
// 2130b79ce0ba4d4b896e94f7ae2bd078 ticks 6681-6731): one search of the marked pile gives the egg and draws a lizardman
// brute, who attacks a tick later. The other piles hold nothing.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

h.key = "a_kingdom_divided";
const MARKED = [42460, [1240, 3616]], OTHERS = [[42461, [1235, 3619]], [42461, [1236, 3614]], [42462, [1237, 3617]], [42462, [1238, 3618]]], BESIDE = [1240, 3617, 0], AWAY = [1238, 3623, 0];
const EGG = 25809, BRUTE = 10947, FILLER = 1205, EGG_STAGE = 88, TAKEN_STAGE = 90;
const FOUND = "Among the eggs, you find one with a small symbol on the bottom. You take it.";
const NOTHING = "You search the eggs, but find nothing of interest.";
const MINDED = "A nearby lizardman doesn't take kindly to you stealing the egg.";

before(() => h.setup([[1237, 3617]], { definitions: true }));
after(h.teardown);

const eggs = (f) => f.player.getInventory().getAmount(EGG);
const brutes = (f) => Array.from(h.core.World.getNpcs()).filter((npc) => npc?.getId() === BRUTE && npc.getOwner() === f.player && npc.isRegistered());
const said = (f) => f.messages.map(({ text }) => text);
const sounds = (f) => f.calls.filter(({ name }) => name === "sendSoundEffect").map(({ args }) => args[0]);
async function search(f, [id, [x, y]] = MARKED) {
  await f.connection.dispatch([{ type: "object_option", id, x, y, clickType: 1 }]);
  f.connection.processTurnPackets();
}
function world(f, count = 1) {
  for (let i = 0; i < count; i++) { f.tick++; h.core.World.process(); }
}
function actor(t, options = {}) {
  const f = h.actor(t, { stage: EGG_STAGE, at: BESIDE, ...options });
  for (const skill of h.core.Skill.values()) f.player.getSkillManager().setMaxLevels(skill, 99, false).setCurrentLevels(skill, 99, false);
  world(f, 2);
  f.messages.length = f.calls.length = 0;
  return f;
}

test("the first search gives the egg, and the brute attacks a tick later", async (t) => {
  const f = actor(t);
  await search(f);
  for (let i = 0; i < 4 && !eggs(f); i++) world(f);
  assert.equal(eggs(f), 1);
  assert.equal(h.stage(f), TAKEN_STAGE);
  assert.deepEqual(said(f), [FOUND, MINDED]);
  assert.deepEqual(sounds(f), [2582, 388]);
  const [brute, second] = brutes(f);
  assert.equal(second === undefined, true);
  assert.equal(brute.getLocation().getX(), 1239);
  assert.ok([3616, 3618].includes(brute.getLocation().getY()));
  assert.equal(brute.getCombat().getTarget() === f.player, true, "he is after the player");
  const swings = [], animate = brute.performAnimation.bind(brute), taken = f.tick;
  brute.performAnimation = (animation) => { swings.push(f.tick - taken); return animate(animation); };
  world(f, 6);
  assert.equal(swings[0], 1, `he strikes at ${swings}`);
});

test("a player who walks up searches two ticks after the last step", async (t) => {
  const f = actor(t, { at: AWAY });
  await search(f);
  let arrived = null;
  for (let i = 0; i < 20 && !eggs(f); i++) {
    const { x, y } = f.player.getLocation();
    world(f);
    if (f.player.getLocation().x !== x || f.player.getLocation().y !== y) arrived = f.tick;
  }
  assert.equal(eggs(f), 1);
  assert.equal(f.tick - arrived, 2);
});

test("two searches in one tick, and a third, give one egg and one brute", async (t) => {
  const f = actor(t);
  await search(f);
  await search(f);
  world(f, 4);
  await search(f);
  world(f, 4);
  assert.equal(eggs(f), 1);
  assert.equal(brutes(f).length, 1);
  assert.deepEqual(said(f).filter((text) => text === FOUND || text === MINDED), [FOUND, MINDED]);
});

test("the other piles hold nothing", async (t) => {
  const f = actor(t);
  for (const pile of OTHERS) {
    await search(f, pile);
    world(f, 10);
  }
  assert.deepEqual([eggs(f), brutes(f).length, h.stage(f)], [0, 0, EGG_STAGE]);
  assert.deepEqual(said(f), OTHERS.map(() => NOTHING));
});

test("a full pack: no egg, no brute, no stage, and it works once there is room", async (t) => {
  const f = actor(t, { items: Array(28).fill(FILLER) });
  await search(f);
  world(f, 4);
  assert.deepEqual([eggs(f), brutes(f).length, h.stage(f)], [0, 0, EGG_STAGE]);
  f.player.getInventory().deleteNumber(FILLER, 1);
  await search(f);
  world(f, 4);
  assert.deepEqual([eggs(f), brutes(f).length, h.stage(f)], [1, 1, TAKEN_STAGE]);
});

test("a lost egg is found again, and nobody minds", async (t) => {
  const f = actor(t, { stage: TAKEN_STAGE });
  await search(f);
  world(f, 4);
  assert.deepEqual([eggs(f), brutes(f).length, h.stage(f)], [1, 0, TAKEN_STAGE]);
  assert.deepEqual(said(f), [FOUND]);
});

test("a player who left main's brute behind, dead or not, takes the egg with one search", async (t) => {
  const f = actor(t, { attributes: { "quest.a_kingdom_divided.egg-searched": 1 } });
  await search(f);
  world(f, 4);
  assert.deepEqual([eggs(f), brutes(f).length, h.stage(f)], [1, 1, TAKEN_STAGE]);
});

test("the brute's death says nothing of another search, and a logout takes him away", async (t) => {
  const f = actor(t);
  await search(f);
  world(f, 4);
  f.messages.length = 0;
  const [brute] = brutes(f);
  brute.getCombat().addDamage(f.player, 60);
  brute.setHitpoints(0);
  brute.appendDeath();
  world(f, 10);
  assert.equal(brutes(f).length, 0);
  assert.deepEqual(said(f).filter((text) => /egg/i.test(text)), []);
  const g = actor(t);
  await search(g);
  world(g, 4);
  assert.equal(brutes(g).length, 1);
  g.player.onLogout();
  world(g, 2);
  assert.equal(brutes(g).length, 0);
});
