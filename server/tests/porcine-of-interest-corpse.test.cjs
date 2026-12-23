// Run after `yarn build`: node --test tests/porcine-of-interest-corpse.test.cjs
//
// The Sourhog's fall and the cutting of his foot, as public rsprox.com recordings on normal worlds show them
// (docs/quests/a-porcine-of-interest/README.md). Real packets, every plugin, the real map.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const [HAS_GOGGLES, SOURHOG_DEAD, HAS_FOOT] = [5, 6, 7];
const SOURHOG = 10436, CORPSE = 40349;
const GOGGLES = 24942, KNIFE = 946, FOOT = 24944, BONES = 526;
const [FALL, CUT] = [8771, 832];
const IN_CAVE = [3161, 9702, 0], AWAY = [3212, 3424, 0];
const SLICED = "You slice a foot off and place it inside your backpack.";
let core;

before(async () => {
  h.key = "a_porcine_of_interest";
  await h.setup([IN_CAVE, AWAY], { definitions: true });
  core = h.core;
});
after(h.teardown);

const held = (f, id) => f.player.getInventory().getAmount(id);
const at = ({ player }) => [player.getLocation().getX(), player.getLocation().getY(), player.getLocation().getZ()];
const sourhogs = (f) => [...core.World.getNpcs()].filter((npc) => npc?.getId?.() === SOURHOG && npc.getOwner?.() === f.player);
const corpse = (f, [x, y] = [3162, 9699]) => f.player.getPrivateArea()?.getObjects().find((o) => o.getId() === CORPSE && o.getLocation().getX() === x && o.getLocation().getY() === y);

function meet(t, { items = [KNIFE] } = {}) {
  const f = h.actor(t, { stage: HAS_GOGGLES, at: IN_CAVE, done: [], items });
  f.player.getEquipment().setItem(core.Equipment.HEAD_SLOT, new core.Item(GOGGLES, 1));
  f.player.getSkillManager().setMaxLevels(core.Skill.HITPOINTS, 99, false).setCurrentLevel(core.Skill.HITPOINTS, 99, false);
  for (let i = 0; i < 5 && !sourhogs(f).length; i++) h.tick(f);
  f.sourhog = sourhogs(f)[0];
  assert.ok(f.sourhog, "the Sourhog is in the cave");
  return f;
}

/** Kills him and stops on the tick he starts to fall. */
function fell(f, credited = true) {
  const { sourhog } = f;
  let start = null;
  const animate = sourhog.performAnimation.bind(sourhog);
  sourhog.performAnimation = (a) => { if (a.getId() === FALL) start = f.tick; return animate(a); };
  if (credited) sourhog.getCombat().addDamage(f.player, 99);
  sourhog.getCombat().getHitQueue().addPendingDamage([new core.HitDamage(99, core.HitMask.RED)]);
  for (let i = 0; i < 8 && start === null; i++) { sourhog.process(); h.tick(f); }
  assert.ok(start !== null, "he falls");
  return start;
}

const cutFoot = (f) => f.connection.dispatch([{ type: "object_option", id: CORPSE, x: 3162, y: 9699, clickType: 1 }]);
const cuts = (f) => f.animations.filter(({ id }) => id === CUT).map(({ tick }) => tick);

/** A player beside the body. */
function beside(t, options) {
  const f = meet(t, options);
  fell(f);
  h.ticks(f, 8);
  assert.equal(h.stage(f), SOURHOG_DEAD);
  assert.ok(corpse(f), "the body lies there");
  return f;
}

// f63dde9689ae49f994b8686b3d13c38a t7208-7215, 657b862185944d3ca694360fa98f96e1 t947-954,
// 554f05c8cb2a47e583ba6ae4fca47675 t1165-1172, c5626bac1a624b5ba2c357712bce254c t6149-6156,
// 1c2f1fe142bd49ffa18ac4313701507b t5647-5654
for (const credited of [true, false]) {
  test(`the body and the quest's step come seven ticks after he starts to fall${credited ? "" : ", also when nobody is credited with the kill"}`, (t) => {
    const f = meet(t);
    const T = fell(f, credited);
    h.ticks(f, 6);
    assert.deepEqual([f.tick, h.stage(f), corpse(f)], [T + 6, HAS_GOGGLES, undefined]);
    h.tick(f);
    assert.equal(h.stage(f), SOURHOG_DEAD);
    assert.ok(corpse(f));
  });
}

test("a player who has left as he falls is not taken back, and finds the body on returning", (t) => {
  const f = meet(t);
  fell(f);
  h.tick(f);
  f.player.moveTo(new core.Location(...AWAY));
  h.ticks(f, 10);
  assert.deepEqual([at(f), f.player.getPrivateArea(), h.stage(f)], [AWAY, null, SOURHOG_DEAD]);
  f.player.moveTo(new core.Location(...IN_CAVE));
  h.ticks(f, 3);
  assert.ok(corpse(f));
});

// f63dde96 t7228-7229, 554f05c8 t1176-1177, 1c2f1fe142bd49ffa18ac4313701507b t5667-5668, c5626bac t6170-6171, 657b8621 t961-962
test("the foot comes the tick after the cut", async (t) => {
  const f = beside(t);
  await cutFoot(f);
  for (let i = 0; i < 6 && !cuts(f).length; i++) h.tick(f);
  const [T] = cuts(f);
  assert.deepEqual([f.tick, held(f, FOOT), h.stage(f), h.shown(f)], [T, 0, SOURHOG_DEAD, null]);
  h.tick(f);
  assert.deepEqual([held(f, FOOT), h.stage(f), h.shown(f)?.text], [1, HAS_FOOT, SLICED]);
  assert.deepEqual(cuts(f), [T]);
});

test("a double click cuts one foot", async (t) => {
  const f = beside(t);
  await cutFoot(f);
  await cutFoot(f);
  h.ticks(f, 8);
  assert.deepEqual([held(f, FOOT), h.stage(f), h.shown(f)?.text], [1, HAS_FOOT, SLICED]);
});

test("the knife used on the body cuts it too", async (t) => {
  const f = beside(t);
  const slot = f.player.getInventory().getItems().findIndex((item) => item?.getId() === KNIFE);
  await f.connection.dispatch([{ type: "item_on_object", itemId: KNIFE, slot, widgetId: 149 << 16, objectId: CORPSE, x: 3162, y: 9699 }]);
  h.ticks(f, 8);
  assert.deepEqual([held(f, FOOT), cuts(f).length], [1, 1]);
});

test("nothing is cut without an edge or without room", async (t) => {
  for (const [items, words] of [[[], "You try to pull a foot off with your bare hands"], [[KNIFE, ...Array(27).fill(BONES)], "You need some free inventory space"]]) {
    const f = beside(t, { items });
    await cutFoot(f);
    h.ticks(f, 6);
    assert.ok(h.shown(f)?.text.startsWith(words), h.shown(f)?.text);
    assert.deepEqual([held(f, FOOT), cuts(f), h.stage(f)], [0, [], SOURHOG_DEAD]);
  }
});

const INTERRUPTIONS = {
  "a teleport away": (f) => f.player.moveTo(new core.Location(...AWAY)),
  "a death": (f) => f.player.setHitpoints(0),
  "a logout": (f) => { h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() }); core.TaskManager.cancelTasks(f.player); },
  "cancelled tasks": (f) => core.TaskManager.cancelTasks(f.player),
};
for (const [name, interrupt] of Object.entries(INTERRUPTIONS)) {
  test(`${name} on the tick of the cut gives no foot`, async (t) => {
    const f = beside(t);
    await cutFoot(f);
    for (let i = 0; i < 6 && !cuts(f).length; i++) h.tick(f);
    interrupt(f);
    h.ticks(f, 5);
    assert.deepEqual([held(f, FOOT), h.stage(f)], [0, SOURHOG_DEAD]);
  });
}

test("after a cut cut short the next click still takes the foot", async (t) => {
  const f = beside(t);
  await cutFoot(f);
  for (let i = 0; i < 6 && !cuts(f).length; i++) h.tick(f);
  core.TaskManager.cancelTasks(f.player);
  h.ticks(f, 2);
  await cutFoot(f);
  h.ticks(f, 6);
  assert.deepEqual([held(f, FOOT), h.stage(f)], [1, HAS_FOOT]);
});
