// Run after `yarn build`: node --test tests/second-ghosts-ahoy-lent.test.cjs
//
// Ghosts Ahoy: a login with the bone key owed in every place that lends or replaces a player's pack, entered and left as a player does:
// no key among the lent things, and one, once, at a login with their own pack back. Written to find faults, not with the code.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const STATE = require("../plugins/quests/ghostsahoy/State.GhostsAhoy");
const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");

const KEY = 4272, OWN = 1319, OWED = "ghosts-ahoy:bone-key-owed", TOWN = [3165, 3487, 0], DT2 = "desert-treasure-ii:";
let I;
before(async () => {
  h.key = "ghosts_ahoy";
  await h.setup([[3165, 3487], [3222, 3218], [3660, 3517], [3141, 3635], [2475, 4940], [2926, 10353], [3510, 2971], [3105, 9250], [1426, 2919], [1446, 9338], [3036, 6123]], { definitions: true });
  I = h.core.ItemIdentifiers;
});
after(() => h.teardown());

const breath = () => new Promise(setImmediate);
const count = (f, id) => f.player.getInventory().getAmount(id);
const emit = (name, event) => h.PM.emitCustomEvent(name, event);
const loc = (at) => new h.core.Location(...at);
const at = (f) => { const l = f.player.getLocation(); return [l.getX(), l.getY(), l.getZ()]; };
const lying = (f) => h.core.ItemOnGroundManager.ownedBy(f.player.getUsername()).filter((g) => g.getItem().getId() === KEY).length;
const state = (f) => ({ pack: count(f, KEY), floor: lying(f), owed: f.player.getAttribute(OWED) === 1 });
const KEPT = { pack: 0, floor: 0, owed: true }, GIVEN = { pack: 1, floor: 0, owed: false };
const command = (f, name) => h.PM.emitCommand({ player: f.player, command: name, raw: name, base: name, parts: [name], handled: false });
async function ticks(f, n) { for (let i = 0; i < n; i++) { h.tick(f); await breath(); } f.player.needsPlacement = false; }
/** In the world with a full pack and the key owed since a login. */
async function actor(t, where, more = {}) {
  const f = h.actor(t, { at: where, done: [], items: [OWN, ...Array(27).fill(I.LOBSTER)], stage: 4, ...more });
  STATE.set(f.player, STATE.VARBIT.SIGNATURES, STATE.SIGNATURES_BURNED);
  f.player.setAttribute(OWED, 1);
  f.player.setRegistered(true);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
  await ticks(f, 3);
  return f;
}
/** The next login, by a real logout and its save. */
async function relog(t, f, logout = true) {
  let save;
  if (logout) { f.player.onLogout(); save = PlayerSave.fromPlayer(f.player); } else save = PlayerSave.fromPlayer(f.player);
  const g = h.actor(t, { at: TOWN, done: [] });
  save.applyToPlayer(g.player);
  g.player.setLocation(save.getPosition());
  g.player.setRegistered(true);
  h.PM.emitPlayerLogin({ player: g.player, username: g.player.getUsername() });
  await ticks(g, 4);
  return g;
}
const object = (f, id, x, y) => f.connection.dispatch([{ type: "object_option", id, x, y, clickType: 1 }]);
async function ghorrock(t) {
  const f = await actor(t, [2926, 10353, 0]);
  f.player.setAttribute("quest.desert_treasure_ii.stage", 7);
  f.player.setAttribute(DT2 + "sucellus-captain-accepted", true);
  await object(f, 49513, 2926, 10354);
  await ticks(f, 20);
  f.player.moveTo(f.player.getPrivateArea().tile(40, 12, 2));
  await ticks(f, 16);
  return f;
}
async function lastCell(t) {
  const f = await actor(t, [3510, 2970, 0]);
  f.player.setAttribute("quest.desert_treasure_ii.stage", 7);
  f.player.setAttribute(DT2 + "medallions-placed", 0b1011);
  f.player.setAttribute(DT2 + "medallions-found", 0b1111);
  f.player.getInventory().deleteNumber(I.LOBSTER, 1);
  f.player.getInventory().adds(I.SUCELLUS_MEDALLION, 1);
  await object(f, 46743, 3511, 2970);
  await ticks(f, 24);
  f.player.getInventory().deleteNumber(KEY, 0);
  return f;
}
async function villa(t) {
  const f = await actor(t, [1426, 2918, 0]);
  f.player.setAttribute("quest.death_on_the_isle.stage", 14);
  f.player.setAttribute("death-on-the-isle:stage-version", 1);
  butler(f, "9kVMFj");
  await ticks(f, 8);
  return f;
}
const butler = (f, stepId) => emit("npc-dialogue:action", { player: f.player, npcId: h.core.NpcIdentifiers.HEAD_BUTLER, stepId, pages: [{ page: "Death on the Isle" }] });
const outOfVilla = async (f) => { f.player.moveTo(loc([1434, 2934, 0])); butler(f, "GMJFxO"); await ticks(f, 8); };
const cellChest = async (f) => {
  f.player.moveTo(loc([3115, 9262, 0]));
  await ticks(f, 2);
  f.player.setAttribute(DT2 + "final-cell-gate-opened", true);
  await object(f, 48771, 3115, 9263);
  await ticks(f, 8);
};
const prisonChest = async (f) => { emit("dt2:sucellus-prison-return-stash", { player: f.player, restored: false }); await ticks(f, 2); };

/** In; then (after the login there) how their own pack comes back. */
const PLACES = {
  "Ghorrock Prison's cell": [ghorrock, prisonChest],
  "Ghorrock Prison, out of it by ::home with the things still kept": [async (t) => { const f = await ghorrock(t); command(f, "home"); await ticks(f, 12); return f; },
    async (f) => { f.player.moveTo(loc([2926, 10353, 0])); await ticks(f, 2); await object(f, 49513, 2926, 10354); await ticks(f, 20); await prisonChest(f); }],
  "the last cell of Desert Treasure II": [lastCell, cellChest],
  "outside that cell after a death or a teleport, the chest still holding": [async (t) => { const f = await lastCell(t); f.player.moveTo(loc(TOWN)); await ticks(f, 2); return f; }, cellChest],
  "the villa of Death on the Isle": [villa, outOfVilla],
  "the villa's cellar": [async (t) => { const f = await villa(t); f.player.moveTo(loc([1446, 9338, 0])); await ticks(f, 2); return f; }, outOfVilla],
  "outside the villa by ::home, the Head Butler still holding": [async (t) => { const f = await villa(t); command(f, "home"); await ticks(f, 12); return f; }, outOfVilla],
};
for (const [name, [enter, back]] of Object.entries(PLACES)) test(`a login in ${name}`, async (t) => {
  const f = await enter(t);
  assert.equal(count(f, OWN), 0, "without their own things");
  const g = await relog(t, f);
  const inside = state(g);
  await back(g);
  const out = state(g), own = count(g, OWN);
  for (let i = 0; i < 2; i++) g.player.getInventory().deleteNumber(I.LOBSTER, 1);
  const last = await relog(t, g), after = state(last), twice = state(await relog(t, last));
  assert.equal(own, 1, "their own pack is back");
  // Outside, a key given early is no loss as long as it is still there, once, when their own pack is back.
  if (!/::home|outside|Ghorrock/.test(name)) assert.deepEqual(inside, KEPT, "at the login there");
  assert.deepEqual(after, GIVEN, "once it is back");
  assert.deepEqual(twice, GIVEN, "never two");
});

test("a save in one of Pete Kayer's challenges", async (t) => {
  const pk = (unit) => require(`../plugins/minigames/petekayer/${unit}.PeteKayer`), f = await actor(t, [3139, 3630, 0]);
  const Combo = pk("Combo");
  assert.ok(pk("Session").start(f.player, pk("Common").row(Combo.NAME), Combo.begin));
  await ticks(f, 3);
  assert.equal(count(f, OWN), 0);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
  await ticks(f, 3);
  assert.deepEqual(state(f), KEPT, "a login hook inside");
  const g = await relog(t, f);
  assert.equal(count(g, OWN), 1);
  assert.deepEqual(state(g), KEPT);
  g.player.getInventory().deleteNumber(I.LOBSTER, 1);
  assert.deepEqual(state(await relog(t, g)), GIVEN);
});
test("logged in in the villa and never out by the door: the case closes, the own pack comes back, the key at the next login", async (t) => {
  const g = await relog(t, await villa(t));
  assert.deepEqual(state(g), KEPT);
  g.player.setAttribute("quest.death_on_the_isle.stage", 49);
  // The Head Butler's claim after the case: "Yes."
  await h.talk(g, h.spawn(g, 14086, [at(g)[0] + 1, at(g)[1], 0]));
  await h.continueLine(g);
  await g.connection.dispatch([{ type: "dialogue_continue", widgetId: 219 << 16 | 1, childIndex: 1 }]);
  await ticks(g, 2);
  assert.equal(count(g, OWN), 1);
  g.player.getInventory().deleteNumber(I.LOBSTER, 1);
  assert.deepEqual(state(await relog(t, g)), GIVEN);
});
test("the debt outlives the lent pack for the whole quest, and ends with the door or the quest", async (t) => {
  for (const done of ["door", "quest"]) {
    const f = await villa(t);
    if (done === "door") STATE.set(f.player, STATE.VARBIT.TEMPLE_DOOR, 1); else h.quest("ghosts_ahoy").setStage(f.player, 8);
    const g = await relog(t, f);
    await outOfVilla(g);
    g.player.getInventory().deleteNumber(I.LOBSTER, 1);
    const last = await relog(t, g);
    assert.deepEqual(state(last), { pack: 0, floor: 0, owed: false }, done);
  }
});

const NO_ROOM = "You don't have enough inventory space for the bone key.";
for (const who of ["a player", "an Ultimate Ironman", "a player with a full bank"]) test(`an ordinary login of ${who}: told with a full pack, given with room, once`, async (t) => {
  if (who.endsWith("bank")) t.mock.method(h.core.Bank, "freeSlots", () => 0);
  const f = await actor(t, TOWN);
  if (who.includes("Ultimate")) emit("ironman:set-mode", { player: f.player, mode: "ultimate" });
  const g = await relog(t, f);
  if (who.includes("Ultimate")) { const q = { player: g.player, mode: "none" }; emit("ironman:mode", q); assert.equal(q.mode, "ultimate"); }
  assert.deepEqual(state(g), KEPT);
  assert.equal(g.messages.filter((m) => m.text === NO_ROOM).length, 1);
  g.player.getInventory().deleteNumber(I.LOBSTER, 1);
  const last = await relog(t, g);
  assert.deepEqual(state(last), GIVEN);
  assert.equal(last.messages.filter((m) => m.text === NO_ROOM).length, 0);
  assert.deepEqual(state(await relog(t, last)), GIVEN);
});
