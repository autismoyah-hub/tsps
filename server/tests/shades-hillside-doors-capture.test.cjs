// Run after `yarn build`: node --test tests/shades-hillside-doors-capture.test.cjs
// The Shade Catacombs' wooden doors against rsprox.com ea2716803db74e4eaff10031ee015b01 (t54-t56 and five more),
// 5da7a0577277491b8173df00b3aa4767 (t75-t77, t96-t98) and ed8f50f43012463eaa6831e80b7f2fee (t7036-t7038):
// both leaves open together and close 2 ticks later. Real packets, real plugins, cache and map.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const RIGHT = [3484, 3320], LEFT = [3485, 3320];
let core, id;

before(async () => {
  h.key = "shades_of_mortton";
  await h.setup([RIGHT]);
  core = h.core;
  id = (name) => core.CacheDefinitions.getLocId(name);
});
after(() => h.teardown());

/** Which of the pair stand open now, right then left. */
const open = () => [["shadelairdooropenr", RIGHT], ["shadelairdooropenl", LEFT]]
  .map(([name, [x, y]]) => core.MapObjects.get(id(name), new core.Location(x, y, 0), null) != null);
const closed = () => [["shadelairentrancer", RIGHT], ["shadelairentrancel", LEFT]]
  .map(([name, [x, y]]) => core.MapObjects.get(id(name), new core.Location(x, y, 0), null) != null);

function actor(t, x, key) {
  const f = h.actor(t, { stage: 85, done: ["priest_in_peril"], at: [x, 3321, 0], items: key ? [core.ItemIdentifiers.BRONZE_KEY_RED] : [] });
  for (let i = 0; i < 10 && f.player.busy(); i++) h.tick(f);
  return f;
}
async function click(f, leaf, times = 1) {
  const [name, [x, y]] = leaf === "right" ? ["shadelairentrancer", RIGHT] : ["shadelairentrancel", LEFT];
  await f.connection.dispatch(Array.from({ length: times }, () => ({ type: "object_option", id: id(name), x, y, clickType: 1 })));
  for (let i = 0; i < 5; i++) {
    h.tick(f);
    if (f.messages.some((m) => /key/.test(m.text))) return;
  }
}

for (const [leaf, times] of [["right", 1], ["left", 1], ["left", 2]]) {
  test(`the ${leaf} leaf clicked ${times === 1 ? "once" : "twice in a tick"}: both open together and close 2 ticks later`, async (t) => {
    const f = actor(t, leaf === "right" ? 3484 : 3485, true);
    assert.deepEqual([open(), closed()], [[false, false], [true, true]]);
    await click(f, leaf, times);
    const seen = [];
    for (let i = 0; i < 6; i++) {
      h.tick(f);
      seen.push(open());
    }
    assert.deepEqual(seen, [[true, true], [true, true], [false, false], [false, false], [false, false], [false, false]]);
    assert.deepEqual(closed(), [true, true]);
    assert.deepEqual([f.player.getLocation().getX(), f.player.getLocation().getY()], [3493, 9725], "and the player is inside");
  });
}

test("without a key neither opens", async (t) => {
  const f = actor(t, 3485, false);
  await click(f, "left");
  h.ticks(f, 3);
  assert.deepEqual([open(), closed()], [[false, false], [true, true]]);
});

test("a player who logs out as they swing still leaves both closed", async (t) => {
  const f = actor(t, 3484, true), other = actor(t, 3486, false);
  await click(f, "right");
  h.tick(f);
  assert.deepEqual(open(), [true, true]);
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  core.World.getPlayers().remove(f.player);
  h.ticks(other, 3);
  assert.deepEqual([open(), closed()], [[false, false], [true, true]]);
});
