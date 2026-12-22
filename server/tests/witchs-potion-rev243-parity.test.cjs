// From server/: node --test tests/witchs-potion-rev243-parity.test.cjs (after yarn build).
// Witch's Potion: burning a cooked meat for the potion (rsprox.com d0d49b03 tick 921) and the scroll (tick 1259).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { ItemIdentifiers: I } = require("../dist/util/ItemIdentifiers");

const FIRE = 26185;
const FIRE_TILE = [3169, 3488, 0], AT = [3170, 3488, 0];
const FIRE_COOKING = 897, COOKING_SOUND = 2577;
const BUSY = 12393;
const BURNED = "You deliberately burn the nicely cooked meat.";

before(() => { h.key = "witchs_potion"; return h.setup([[3169, 3488]]); });
after(() => h.teardown());

async function useOnFire(t, items) {
  const fire = new h.core.GameObject(FIRE, new h.core.Location(...FIRE_TILE), 10, 1, null);
  h.core.ObjectManager.register(fire, true);
  t.after(() => h.core.ObjectManager.deregister(fire, true));
  const f = h.actor(t, { done: [], stage: 1, items, at: AT });
  h.ticks(f, 3);
  f.calls.length = 0;
  f.start = f.tick;
  await f.connection.dispatch([{ type: "inventory_use_on", slot: 0, itemId: items[0], target: { kind: "loc", id: FIRE, x: FIRE_TILE[0], y: FIRE_TILE[1] } }]);
  h.tick(f);
  return f;
}
const have = (f, id) => f.player.getInventory().getAmount(id);
const busy = (f) => f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === BUSY && c.args[1] === 1);

test("the one cooked meat burns on the tick it is used, with its animation, sound and no busy varbit", async (t) => {
  const f = await useOnFire(t, [I.COOKED_MEAT]);
  assert.deepEqual([have(f, I.COOKED_MEAT), have(f, I.BURNT_MEAT)], [0, 1]);
  assert.deepEqual(f.animations.filter((a) => a.id === FIRE_COOKING).map((a) => a.tick - f.start), [1]);
  assert.deepEqual(f.calls.filter((c) => /Sound/.test(c.name)).map((c) => c.args[0]), [COOKING_SOUND]);
  assert.deepEqual(f.messages.filter((m) => m.text === BURNED).map((m) => m.tick - f.start), [1]);
  assert.deepEqual(busy(f), []);
  h.ticks(f, 6);
  assert.equal(f.messages.filter((m) => m.text === BURNED).length, 1, "once");
  assert.equal(f.animations.filter((a) => a.id === FIRE_COOKING).length, 1);
});

test("a raw meat still takes the usual two ticks", async (t) => {
  const f = await useOnFire(t, [I.RAW_BEEF]);
  assert.equal(have(f, I.RAW_BEEF), 1);
  assert.equal(busy(f).length, 1);
  h.ticks(f, 3);
  assert.equal(have(f, I.RAW_BEEF), 0);
});

test("several cooked meats still ask how many", async (t) => {
  const f = await useOnFire(t, [I.COOKED_MEAT, I.COOKED_MEAT]);
  h.ticks(f, 3);
  assert.deepEqual([have(f, I.COOKED_MEAT), have(f, I.BURNT_MEAT)], [2, 0]);
});

test("the scroll shows the eye of newt at zoom 400", (t) => {
  const f = h.actor(t, { done: [], stage: 2, at: AT });
  h.quest().complete(f.player);
  h.tick(f);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendItemOnInterfaces" && c.args[0] === ((153 << 16) | 5)).map((c) => c.args.slice(1, 3)), [[I.EYE_OF_NEWT, 400]]);
});
