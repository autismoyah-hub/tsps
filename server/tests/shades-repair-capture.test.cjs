// Run after `yarn build`: node --test tests/shades-repair-capture.test.cjs
// Repairing Mort'ton's temple against rsprox.com ea2716803db74e4eaff10031ee015b01 (t18-t217) and
// 5da7a0577277491b8173df00b3aa4767 (t26-t231), rev 243, normal worlds. Real packets, real plugins, cache and map; the
// varps are decoded from the frames sent.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const INSIDE = [3505, 3316], WALL = [3504, 3316];
const RESOURCES = "shades-of-mortton:temple-resources", SANCTITY = "shades-of-mortton:sanctity-tenths";
const VARP_SMALL = 40, VARP_LARGE = 41, QUEST = 339, MULTI = 340, REPAIRED = 343, SHOWN_RESOURCES = 344, SHOWN_SANCTITY = 345;
/** A build spends 1% of the pool, 150 of its 15,000 units, as on main: the recorded builds spend 7 to 56 (open). */
const SPENT = 150;
const STATS_BUTTON = { type: "widget_action", widgetId: (387 << 16) | 1, groupId: 387, childId: 1, buttonNum: 1, simple: true };
let core, I, O;

before(async () => {
  h.key = "shades_of_mortton";
  await h.setup([[3506, 3316]]);
  // The dagger needs its equipment slot to be wielded.
  require("../plugins/items/ItemDefinitionLoader.plugin").register({ log() {}, onPlayerLogin() {}, registerContentEndpoint() {} });
  core = h.core;
  I = core.ItemIdentifiers;
  O = core.ObjectIdentifiers;
});
after(() => h.teardown());

function actor(t, { stage = 85, level = 61, tool = "FLAMTAER_HAMMER", sets = 0, resources = 0 } = {}) {
  const f = h.actor(t, { stage, done: ["priest_in_peril"], at: [...INSIDE, 0], items: tool ? [I[tool]] : [] });
  f.player.getSkillManager().setMaxLevels(core.Skill.CRAFTING, level);
  f.player.getSkillManager().setCurrentLevel(core.Skill.CRAFTING, level, false);
  if (sets) for (const [id, n] of [[I.LIMESTONE_BRICK, 1], [I.PLANK, 1], [I.SWAMP_PASTE, 5]]) f.player.getInventory().adds(id, n * sets);
  f.player.setAttribute(RESOURCES, resources);
  for (let i = 0; i < 10 && f.player.busy(); i++) h.tick(f);
  f.varps = [];
  const session = f.player.getSession(), send = session.sendClientPacket.bind(session);
  session.sendClientPacket = (frame) => {
    if (frame[0] === VARP_SMALL || frame[0] === VARP_LARGE) f.varps.push([f.tick, frame.readUInt16BE(1), frame[0] === VARP_SMALL ? frame[3] : frame.readInt32BE(3)]);
    return send(frame);
  };
  return f;
}
/** The varps of these ids sent from a tick on, as [ticks after it, varp, value]; varp 340 as its varbit 11, the pool's units. */
const sent = (f, from, ...ids) => f.varps.filter(([tick, varp]) => tick >= from && ids.includes(varp))
  .map(([tick, varp, value]) => [tick - from, varp, varp === MULTI ? value >>> 14 : value]);
const wallId = () => [...Array(11)].map((_, i) => O.BROKEN_WALL + i).find((id) => core.MapObjects.get(id, new core.Location(...WALL, 0), null));
const wallClick = () => ({ type: "object_option", id: wallId(), x: WALL[0], y: WALL[1], clickType: 1 });
async function click(f, packet = wallClick()) {
  await f.connection.dispatch([packet]);
  h.tick(f);
  return f.tick;
}
/** Every attempt's roll. */
function rolls(t, next) {
  const random = t.mock.method(Math, "random", next);
  t.after(() => random.mock.restore());
}
const xp = (f) => f.player.getSkillManager().getExperience(core.Skill.CRAFTING);
const units = (f) => Math.round(f.player.getAttribute(RESOURCES) * 150);
const reaches = (f, from) => f.animations.filter((a) => a.tick >= from).map((a) => [a.tick - from, a.id]);
/** The ticks on which `read` changed, from the click. */
function changes(f, from, read, count) {
  const at = [];
  for (let i = 0, last = read(f); i < count; i++) {
    h.tick(f);
    const now = read(f);
    if (now !== last) at.push(f.tick - from);
    last = now;
  }
  return at;
}

test("one click: the animation every tick, attempts at 3 and every 4 after, over at 101 (5da7a057 t26-t127, t130-t231)", async (t) => {
  rolls(t, () => 0);
  const f = actor(t, { resources: 100 });
  const at = await click(f);
  const builds = changes(f, at, units, 120);
  assert.deepEqual(builds, Array.from({ length: 25 }, (_, i) => 3 + 4 * i));
  const seen = reaches(f, at);
  assert.deepEqual(seen, [...Array.from({ length: 101 }, (_, i) => [i, 832]), [101, 65535]]);
  await click(f);
  h.ticks(f, 3);
  assert.equal(units(f), 15000 - 26 * SPENT, "the next click builds again");
});

test("a build takes one set of 800 units, and varbit 11 has both steps at once; the status waits for its refresh (ea271680 t23, 5da7a057 t29)", async (t) => {
  rolls(t, () => 0);
  const f = actor(t, { sets: 3 });
  const gains = [], skills = f.player.getSkillManager(), add = skills.addExperiences.bind(skills);
  skills.addExperiences = (skill, amount) => { gains.push(amount); return add(skill, amount); };
  h.ticks(f, 8);
  f.player.setLocation(new core.Location(3506, 3300, 0));
  h.ticks(f, 2);
  f.player.setLocation(new core.Location(...INSIDE, 0)); // the repair opens the status again, as on a first one
  const at = await click(f);
  assert.deepEqual([units(f), sent(f, at, MULTI)], [0, []], "nothing is taken by the click");
  const steps = [];
  for (let i = 0; i < 4; i++) {
    h.ticks(f, i === 0 ? 3 : 4);
    steps.push([f.tick - at, units(f), f.player.getInventory().getAmount(I.SWAMP_PASTE), f.player.getAttribute(SANCTITY)]);
  }
  assert.deepEqual(steps, [[3, 650, 10, 30], [7, 1300, 5, 60], [11, 1950, 0, 90], [15, 1800, 0, 120]]);
  assert.deepEqual(gains, [76, 76, 76, 76]);
  h.ticks(f, 2);
  assert.deepEqual(sent(f, at, MULTI), [
    [3, MULTI, 800], [3, MULTI, 650], [7, MULTI, 1450], [7, MULTI, 1300], [11, MULTI, 2100], [11, MULTI, 1950], [15, MULTI, 1800],
  ]);
  assert.deepEqual(sent(f, at, SHOWN_RESOURCES), [[5, SHOWN_RESOURCES, 4], [9, SHOWN_RESOURCES, 8], [13, SHOWN_RESOURCES, 13], [17, SHOWN_RESOURCES, 12]]);
  assert.deepEqual(sent(f, at, SHOWN_SANCTITY), [[5, SHOWN_SANCTITY, 3], [9, SHOWN_SANCTITY, 6], [13, SHOWN_SANCTITY, 9], [17, SHOWN_SANCTITY, 12]]);
});

test("a login sends the pool and the cure bits together in varp 340", (t) => {
  const f = actor(t, { resources: 40 });
  f.player.setAttribute("shades-of-mortton:made-perm-serum", true);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  const value = f.varps.filter(([, varp]) => varp === MULTI).at(-1)[2];
  assert.deepEqual([value >>> 14, value & 128], [6000, 128]);
});

test("the chance is still the level's and the hammer's: a roll of 0.5 builds at 61 with the Flamtaer hammer, not at 20 with a plain one", async (t) => {
  rolls(t, () => 0.5);
  for (const [level, tool, builds] of [[61, "FLAMTAER_HAMMER", 1], [20, "HAMMER", 0]]) {
    const f = actor(t, { level, tool, resources: 100 });
    await click(f);
    h.ticks(f, 3);
    assert.equal((15000 - units(f)) / SPENT, builds, `${tool} at ${level}`);
  }
});

test("a failed attempt takes and gives nothing", async (t) => {
  rolls(t, () => 0.99);
  const f = actor(t, { sets: 1 });
  const before = xp(f);
  await click(f);
  h.ticks(f, 20);
  assert.equal(units(f), 0);
  assert.equal(xp(f), before);
  assert.equal(f.player.getInventory().getAmount(I.LIMESTONE_BRICK), 1);
});

test("clicking the wall again does not hurry the attempts, not even twice in a tick, and the time starts over", async (t) => {
  rolls(t, () => 0);
  const f = actor(t, { resources: 100 });
  const at = await click(f);
  const builds = [];
  let last = units(f);
  for (let i = 0; i < 40; i++) {
    await f.connection.dispatch(i % 2 ? [wallClick(), wallClick()] : [wallClick()]);
    h.tick(f);
    if (units(f) !== last) builds.push(f.tick - at);
    last = units(f);
  }
  assert.deepEqual(builds, [3, 7, 11, 15, 19, 23, 27, 31, 35, 39]);
  assert.equal(changes(f, at, units, 120).at(-1), 135, "25 more attempts, less the one under way");
});

test("walking, stepping off and back, being moved, another click, death and logout each end the building", async (t) => {
  rolls(t, () => 0);
  const ends = {
    walk: (f) => f.connection.dispatch([{ type: "move", worldX: INSIDE[0], worldY: INSIDE[1] - 1, modifierFlags: 0, run: false }]),
    "off and back by the keys": async (f) => {
      for (const y of [INSIDE[1] - 1, INSIDE[1]]) {
        await f.connection.dispatch([{ type: "move", worldX: INSIDE[0], worldY: y, modifierFlags: 0, run: false }]);
        h.tick(f);
      }
      assert.ok(f.player.getLocation().equals(new core.Location(...INSIDE, 0)));
    },
    "there and back": (f) => { f.player.setLocation(new core.Location(INSIDE[0], INSIDE[1] - 1, 0)); h.tick(f); f.player.setLocation(new core.Location(...INSIDE, 0)); },
    teleport: (f) => f.player.moveTo(new core.Location(3222, 3218, 0)),
    "another click": (f) => f.connection.dispatch([{ type: "object_option", id: O.BROKEN_FIRE_ALTAR, x: 3506, y: 3316, clickType: 1 }]),
    death: (f) => f.player.setHitpoints(0),
    "cancelTasks(index)": (f) => core.TaskManager.cancelTasks(f.player.getIndex()),
    logout: (f) => f.player.setRegistered(false),
  };
  for (const [name, end] of Object.entries(ends)) {
    const f = actor(t, { resources: 100 });
    await click(f);
    h.ticks(f, 4);
    assert.equal(units(f), 14850, name);
    await end(f);
    h.ticks(f, 12);
    assert.equal(units(f), 14850, `${name} ends it`);
    if (name === "logout") f.player.setRegistered(true);
    if (!f.player.getLocation().equals(new core.Location(...INSIDE, 0)) || name === "death") continue;
    const at = await click(f);
    assert.deepEqual(changes(f, at, units, 8), [3, 7], `${name}: the next click starts afresh`);
  }
});

test("View equipment stats, an item and an attack each end the building; the next click waits its 3 ticks again", async (t) => {
  rolls(t, () => 0);
  const slot = (f, id) => f.player.getInventory().getItems().findIndex((item) => item?.getId() === id);
  const ends = {
    "View equipment stats": (f) => STATS_BUTTON,
    "an item": (f) => ({ type: "inventory_action", itemId: I.BRONZE_DAGGER, slot: slot(f, I.BRONZE_DAGGER), widgetId: 3214, option: "Wield" }),
    "an attack": (f) => ({ type: "npc_option", index: h.spawn(f, core.NpcIdentifiers.LOAR_SHADE, [3506, 3316, 0]).getIndex(), clickType: 2 }),
  };
  for (const [name, packet] of Object.entries(ends)) {
    const f = actor(t, { resources: 100 });
    f.player.getInventory().adds(I.BRONZE_DAGGER, 1);
    await click(f);
    h.ticks(f, 1);
    // The attempt would be 2 ticks on.
    await f.connection.dispatch([packet(f)]);
    h.tick(f);
    f.connection.player.getPacketSender().sendInterfaceRemoval();
    assert.equal(units(f), 15000, name);
    const at = await click(f);
    assert.deepEqual(changes(f, at, units, 8), [3, 7], name);
    const g = actor(t, { resources: 100 });
    g.player.getInventory().adds(I.BRONZE_DAGGER, 1);
    await click(g);
    h.ticks(g, 1);
    await g.connection.dispatch([packet(g)]);
    h.ticks(g, 12);
    assert.equal(units(g), 15000, `${name} ends it`);
  }
});

test("the hammer dropped, or the pool and the materials used up, ends it with its line", async (t) => {
  rolls(t, () => 0);
  const f = actor(t, { resources: 100 });
  await click(f);
  h.ticks(f, 4);
  f.player.getInventory().delete(I.FLAMTAER_HAMMER, 1);
  h.ticks(f, 8);
  assert.equal(units(f), 14850);
  assert.ok(f.messages.some((m) => m.text === "You need a hammer to repair this temple."));
  const g = actor(t, { resources: 1.5 });
  await click(g);
  h.ticks(g, 20);
  assert.equal(units(g), 75, "one build, and not enough left for another");
  assert.ok(g.messages.some((m) => m.text === "You have run out of building resources."));
  assert.equal(g.animations.at(-1).id, 65535);
});

test("a full pool takes no set, and one with room takes one only when all of it fits", async (t) => {
  rolls(t, () => 0);
  for (const [start, paste, left] of [[15000, 5, 14850], [14201, 5, 14051], [14200, 0, 14850]]) {
    const f = actor(t, { sets: 1, resources: start / 150 });
    await click(f);
    h.ticks(f, 3);
    assert.deepEqual([f.player.getInventory().getAmount(I.SWAMP_PASTE), units(f)], [paste, left]);
  }
});

test("at stage 50 the first build moves the quest to 55, between the set and what is spent, not the click (t23, t29)", async (t) => {
  rolls(t, () => 0);
  const f = actor(t, { stage: 50, sets: 1 });
  const at = await click(f);
  assert.equal(h.stage(f), 50);
  h.ticks(f, 3);
  assert.deepEqual(sent(f, at, QUEST, MULTI).slice(0, 3), [[3, MULTI, 800], [3, QUEST, 55], [3, MULTI, 650]]);
});
