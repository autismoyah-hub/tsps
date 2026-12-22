// Run after `yarn build`: node --test tests/shades-first-repair-capture.test.cjs
// A player's first repair at Mort'ton's temple against rsprox.com ea2716803db74e4eaff10031ee015b01 (t0-t23) and
// 5da7a0577277491b8173df00b3aa4767 (t18-t29), rev 243, normal worlds. Real packets, real plugins, cache and map.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const INSIDE = [3505, 3316], WALL = [3504, 3316], HUD = 171;
const UNLOCKED = "You are now allowed to light the holy fire altar.";
const SANCTITY = "shades-of-mortton:sanctity-tenths";
let core, I, O;

before(async () => {
  h.key = "shades_of_mortton";
  await h.setup([[3506, 3316]]);
  core = h.core;
  I = core.ItemIdentifiers;
  O = core.ObjectIdentifiers;
});
after(() => h.teardown());

function actor(t, stage, at = INSIDE, resources = 100) {
  const f = h.actor(t, { stage, done: ["priest_in_peril"], at: [...at, 0], items: [I.HAMMER] });
  f.player.getSkillManager().setMaxLevels(core.Skill.CRAFTING, 99);
  f.player.getSkillManager().setCurrentLevel(core.Skill.CRAFTING, 99, false);
  f.player.setAttribute("shades-of-mortton:temple-resources", resources);
  for (let i = 0; i < 10 && f.player.busy(); i++) h.tick(f);
  return f;
}
async function repair(f) {
  const id = [...Array(11)].map((_, i) => O.BROKEN_WALL + i).find((loc) => core.MapObjects.get(loc, new core.Location(...WALL, 0), null));
  await f.connection.dispatch([{ type: "object_option", id, x: WALL[0], y: WALL[1], clickType: 1 }]);
  h.tick(f);
}
const huds = (f) => f.calls.filter((c) => c.name === "sendSubInterface" && c.args[1] === HUD).length;
const told = (f) => f.messages.filter((m) => m.text === UNLOCKED).length;
const repaired = (f) => f.calls.filter((c) => c.name === "sendConfig" && c.args[0] === 343).at(-1)?.args[1] ?? 0;

test("walking in at stage 50 shows no temple status; the repair does (t20, t26)", async (t) => {
  t.mock.method(Math, "random", () => 0);
  const f = actor(t, 50, [3506, 3304]);
  await f.connection.dispatch([{ type: "move", worldX: 3506, worldY: 3308, modifierFlags: 0, run: false }]);
  h.ticks(f, 8);
  assert.equal(f.player.getLocation().getY(), 3308);
  assert.equal(huds(f), 0);
  f.player.setLocation(new core.Location(...INSIDE, 0));
  await repair(f);
  assert.equal(huds(f), 1);
  h.ticks(f, 8);
  assert.equal(huds(f), 1, "once");
  const later = actor(t, 60, [3506, 3308]);
  h.ticks(later, 2);
  assert.equal(huds(later), 1, "after a first repair walking in shows it, as before");
});

test("a first build on the fully repaired temple unlocks the altar at under 1% sanctity (t23, t29)", async (t) => {
  t.mock.method(Math, "random", () => 0);
  const others = actor(t, 85);
  for (let click = 0; click < 8 && repaired(others) < 100; click++) {
    await repair(others);
    for (let i = 0; i < 420 && repaired(others) < 100; i++) h.tick(others);
  }
  assert.equal(repaired(others), 100);
  const waiting = actor(t, 55, [3506, 3308]);
  const f = actor(t, 50);
  assert.equal(f.player.getAttribute(SANCTITY) ?? 0, 0);
  await repair(f);
  for (let i = 0; i < 8 && h.stage(f) < 60; i++) h.tick(f);
  assert.equal(h.stage(f), 60);
  assert.equal(told(f), 1);
  assert.ok(f.player.getAttribute(SANCTITY) < 200, "far under the 20% it used to need");
  h.ticks(f, 8);
  assert.equal(told(f), 1, "once");
  assert.equal(h.stage(waiting), 55, "someone who has not built since is not unlocked by another's build");
});

test("below full repair a build does not unlock it", async (t) => {
  const f = actor(t, 55);
  // The shared repair falls by 1% a minute once nobody has built for a minute.
  h.ticks(f, 330);
  assert.ok(repaired(f) < 99, "the temple has decayed");
  t.mock.method(Math, "random", () => 0);
  f.player.setAttribute("shades-of-mortton:temple-resources", 1);
  await repair(f);
  h.ticks(f, 8);
  assert.equal(h.stage(f), 55);
  assert.equal(told(f), 0);
});
