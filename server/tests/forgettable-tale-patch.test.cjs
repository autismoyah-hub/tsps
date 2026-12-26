// Run after `yarn build`: node --test tests/forgettable-tale-patch.test.cjs
//
// Forgettable Tale...: the Kelda hops patch is worked and grows as rsprox.com 3038ef54154c46ea9989051591be23bb (ticks 2647-2678,
// 2827-4328, 4556-4559) and f0da29f3acf84751a16bf9cf54d3e906 (ticks 11490-11518, 11660-13167, 13227-13230, 13668-14169) have it.
// Real plugins, packets and map; the clock moves 600 ms a tick.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const PATCH = 8877, TILE = [2853, 10203], BESIDE = [2852, 10203, 0], AWAY = [2848, 10203, 0];
const FARMING = 823, STAGE = 822;
const FARMING_ATTRIBUTE = "quest.forgettable_tale.farming", CLOCK_ATTRIBUTE = "quest.forgettable_tale.plant-time";
const RIND_ASKED = 5, PLANTED = 6, HARVESTED = 7;
const HOPS_LINE = "Perhaps I should take a look and see if my Kelda hops have grown...";
const PLANT_LINE = "You plant 4 seeds in the hops patch.";
const GROWTH_TICKS = 500;

let I;
before(async () => {
  h.key = "forgettable_tale";
  await h.setup([BESIDE]);
  I = h.core.ItemIdentifiers;
});
after(() => h.teardown());

function clockOf(t) {
  let at = Date.now();
  t.mock.method(Date, "now", () => at);
  return (f, ticks) => { for (let i = 0; i < ticks; i++) { at += 600; h.tick(f); } };
}
function farmer(t, { stage = RIND_ASKED, farming = 0, clock = 0, items = [], seeds = 0 } = {}) {
  const f = h.actor(t, { stage, at: BESIDE, done: [], items, attributes: { [FARMING_ATTRIBUTE]: farming, [CLOCK_ATTRIBUTE]: clock } });
  if (seeds) f.player.getInventory().add(new h.core.Item(I.KELDA_SEED, seeds), false);
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player }); // the patch's varbit
  f.xp = [];
  const add = f.player.getSkillManager().addExperience.bind(f.player.getSkillManager());
  f.player.getSkillManager().addExperience = (skill, amount, ...rest) => { f.xp.push([f.tick, amount]); return add(skill, amount, ...rest); };
  return f;
}
const login = (f) => {
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
};
const logout = (f) => h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
const varbit = (f, id) => f.player.getPacketSender().getVarbit(id);
const sent = (f, id) => f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === id).map((c) => [c.tick, c.args[1]]);
const sounds = (f, id) => f.calls.filter((c) => c.name === "sendSoundEffect" && c.args[0] === id).map((c) => c.tick);
const swings = (f, id) => f.animations.filter((a) => a.id === id).map((a) => a.tick);
const amount = (f, id) => f.player.getInventory().getAmount(id);
const slotOf = (f, id) => f.player.getInventory().getItems().findIndex((item) => item?.getId?.() === id);
const click = (f, clickType = 1) => h.dispatch(f, { type: "object_option", id: PATCH, x: TILE[0], y: TILE[1], clickType });
const use = (f, itemId) => h.dispatch(f, { type: "item_on_object", itemId, slot: slotOf(f, itemId), widgetId: 149 << 16, objectId: PATCH, x: TILE[0], y: TILE[1] });
/** The player's growth ticks after `at`, as Farming has them. */
function growthTick(f, at) {
  const request = { player: f.player, at, weeds: false };
  h.PM.emitCustomEvent("farming:growth-clock", request);
  return request.nextAt;
}
const walk = (f) => f.connection.dispatch([{ type: "move", x: AWAY[0], y: AWAY[1], ctrlRun: false }]);

test("raking takes four ticks a weed, each with its weed and 4 Farming XP", async (t) => {
  const f = farmer(t, { items: [I.RAKE] });
  await click(f);
  h.ticks(f, 16);
  const [first] = swings(f, 2273);
  assert.deepEqual(swings(f, 2273), [first, first + 4, first + 8]);
  assert.deepEqual(sounds(f, 2442), swings(f, 2273));
  assert.deepEqual(sent(f, FARMING).filter(([, value]) => value > 0), [[first + 4, 1], [first + 8, 2], [first + 12, 3]]);
  assert.deepEqual(f.xp, [[first + 4, 4], [first + 8, 4], [first + 12, 4]]);
  assert.equal(amount(f, I.WEEDS), 3);
  assert.deepEqual(f.animations.at(-1), { tick: first + 12, id: h.core.Animation.DEFAULT_RESET_ANIMATION.getId() }, "and the animation stops with the last");
});

test("without a rake nothing is raked", async (t) => {
  const f = farmer(t);
  await click(f);
  h.ticks(f, 8);
  assert.deepEqual([varbit(f, FARMING), swings(f, 2273).length], [0, 0]);
  assert.ok(f.messages.some(({ text }) => text === "You need a rake to weed a farming patch."), JSON.stringify(f.messages));
});

test("the raking ends with a walk away, a teleport and a lost rake", async (t) => {
  for (const stop of [walk, (f) => f.player.moveTo(new h.core.Location(...AWAY)), (f) => f.player.getInventory().deleteNumber(I.RAKE, 1)]) {
    const f = farmer(t, { items: [I.RAKE] });
    await click(f);
    h.ticks(f, 6);
    assert.equal(varbit(f, FARMING), 1);
    await stop(f);
    h.ticks(f, 12);
    assert.deepEqual([varbit(f, FARMING), amount(f, I.WEEDS)], [1, 1]);
  }
});

test("a full pack still rakes, the weed lost", async (t) => {
  const f = farmer(t, { items: [I.RAKE, ...Array(27).fill(I.LOGS)] });
  await click(f);
  h.ticks(f, 16);
  assert.deepEqual([varbit(f, FARMING), amount(f, I.WEEDS), f.xp.length], [3, 0, 3]);
});

test("the seeds go with the dibbing and are planted three ticks later, with 9 Farming XP", async (t) => {
  const f = farmer(t, { farming: 3, items: [I.SEED_DIBBER], seeds: 4 });
  await use(f, I.KELDA_SEED);
  h.ticks(f, 5);
  const [dib] = swings(f, 2291);
  assert.deepEqual([sounds(f, 2432), amount(f, I.KELDA_SEED)], [[dib], 0]);
  assert.deepEqual(sent(f, FARMING).at(-1), [dib + 3, 4]);
  assert.deepEqual(f.messages.filter(({ text }) => text === PLANT_LINE), [{ tick: dib + 3, text: PLANT_LINE, type: h.core.ChatType.SPAM }]);
  assert.deepEqual(f.xp, [[dib + 3, 9]]);
  assert.deepEqual([h.stage(f), varbit(f, STAGE)], [PLANTED, 40]);
});

test("seeds in the ground stay planted however the player leaves", async (t) => {
  for (const leave of [logout, walk, (f) => f.player.moveTo(new h.core.Location(...AWAY)), (f) => { f.player.setHitpoints(0); f.player.appendDeath(); }]) {
    const f = farmer(t, { farming: 3, items: [I.SEED_DIBBER], seeds: 8 });
    await use(f, I.KELDA_SEED);
    assert.equal(amount(f, I.KELDA_SEED), 4);
    await leave(f);
    h.ticks(f, 5);
    assert.deepEqual([f.player.getAttribute(FARMING_ATTRIBUTE), h.stage(f), sounds(f, 2432).length], [4, PLANTED, 1]);
  }
});

test("a patch with weeds, three seeds or no dibber is not planted", async (t) => {
  for (const [setup, line] of [
    [{ farming: 2, items: [I.SEED_DIBBER], seeds: 4 }, "This patch needs weeding first."],
    [{ farming: 3, items: [I.SEED_DIBBER], seeds: 3 }, "You need 4 seeds to plant this crop."],
    [{ farming: 3, seeds: 4 }, "You need a seed dibber to do that."],
  ]) {
    const f = farmer(t, setup);
    await use(f, I.KELDA_SEED);
    h.ticks(f, 5);
    assert.deepEqual([amount(f, I.KELDA_SEED), h.stage(f)], [setup.seeds, RIND_ASKED]);
    assert.ok(f.messages.some(({ text }) => text === line), JSON.stringify(f.messages));
  }
});

test("the hops grow a stage on each of the player's growth ticks and are grown on the fourth", async (t) => {
  const run = clockOf(t);
  const f = farmer(t, { farming: 3, items: [I.SEED_DIBBER], seeds: 4 });
  await use(f, I.KELDA_SEED);
  run(f, 5);
  const due = growthTick(f, f.player.getAttribute(CLOCK_ATTRIBUTE));
  run(f, Math.floor((due - Date.now()) / 600) - 2);
  assert.equal(varbit(f, FARMING), 4, "not before the first");
  run(f, 5);
  for (const stage of [5, 6, 7]) {
    assert.equal(varbit(f, FARMING), stage);
    assert.ok(!f.messages.some(({ text }) => text === HOPS_LINE));
    run(f, GROWTH_TICKS);
  }
  assert.equal(varbit(f, FARMING), 8);
  assert.equal(f.messages.filter(({ text }) => text === HOPS_LINE).length, 1);
  run(f, GROWTH_TICKS * 2);
  assert.equal(varbit(f, FARMING), 8, "and they stay");
});

test("what grew while the player was away is there at the login, also in a save from before", (t) => {
  const run = clockOf(t);
  const minutes = (n) => Date.now() - n * 60_000;
  const grown = farmer(t, { stage: PLANTED, farming: 4, clock: minutes(21) });
  login(grown);
  assert.deepEqual([varbit(grown, FARMING), grown.messages.filter(({ text }) => text === HOPS_LINE).length], [8, 1]);
  const part = farmer(t, { stage: PLANTED, farming: 4, clock: minutes(8) });
  login(part);
  assert.ok([5, 6].includes(varbit(part, FARMING)), "one or two growth ticks in eight minutes");
  run(part, GROWTH_TICKS * 3 + 5);
  assert.equal(varbit(part, FARMING), 8);
  const old = farmer(t, { stage: PLANTED, farming: 8, clock: minutes(60) });
  login(old);
  assert.equal(varbit(old, FARMING), 8);
});

test("the hops come three ticks after the picking, with 10 Farming XP and no message; a second click is no second pick", async (t) => {
  const f = farmer(t, { stage: PLANTED, farming: 8, clock: 1 });
  await click(f);
  await click(f);
  h.ticks(f, 5);
  const [pick] = swings(f, 2292);
  assert.deepEqual([swings(f, 2292), sounds(f, 2437)], [[pick], [pick]]);
  assert.deepEqual(sent(f, FARMING).at(-1), [pick + 3, 3]);
  assert.deepEqual([amount(f, I.KELDA_HOPS), h.stage(f), varbit(f, STAGE)], [1, HARVESTED, 50]);
  assert.deepEqual(f.xp, [[pick + 3, 10]]);
  assert.deepEqual(f.messages.filter(({ text }) => /hops/i.test(text)), []);
});

test("hops not yet in hand stay on the patch when the player leaves, dies or fills their pack", async (t) => {
  for (const leave of [logout, walk, (f) => f.player.moveTo(new h.core.Location(...AWAY)), (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
    (f) => { for (let i = 0; i < 28; i++) f.player.getInventory().add(new h.core.Item(I.LOGS, 1), false); }]) {
    const f = farmer(t, { stage: PLANTED, farming: 8, clock: 1 });
    await click(f);
    await leave(f);
    h.ticks(f, 6);
    assert.deepEqual([f.player.getAttribute(FARMING_ATTRIBUTE), amount(f, I.KELDA_HOPS), h.stage(f)], [8, 0, PLANTED]);
  }
});

test("the weeds come back on the bare patch, one a growth tick", async (t) => {
  const run = clockOf(t);
  const f = farmer(t, { stage: PLANTED, farming: 8, clock: 1 });
  await click(f);
  run(f, 5);
  assert.equal(varbit(f, FARMING), 3);
  const due = growthTick(f, f.player.getAttribute(CLOCK_ATTRIBUTE));
  run(f, Math.ceil((due - Date.now()) / 600) + 2);
  assert.equal(varbit(f, FARMING), 2);
  run(f, GROWTH_TICKS);
  assert.equal(varbit(f, FARMING), 1);
  run(f, GROWTH_TICKS * 3);
  assert.equal(varbit(f, FARMING), 0);
});
