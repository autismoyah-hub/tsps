// Run after `yarn build`: node --test tests/second-ghosts-ahoy-places.test.cjs
//
// Ghosts Ahoy: a login with the bone key owed where the pack is not the player's own, or theirs is put aside. Written to find faults, not with the code.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const X = require("./helpers/death-on-the-isle.cjs");
const STATE = require("../plugins/quests/ghostsahoy/State.GhostsAhoy");
const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");

const KEY = 4272, OWN = 1319, OWED = "ghosts-ahoy:bone-key-owed", TOWN = [3222, 3218, 0], DT2 = "desert-treasure-ii:";
const breath = () => new Promise(setImmediate);
let I;
before(async () => {
  await X.setup();
  for (const at of [[3660, 3517], [3102, 9257], [2460, 4990]]) h.core.RegionManager.loadMapFiles(...at);
  I = h.core.ItemIdentifiers;
});
after(() => h.teardown());

const count = (f, id) => f.player.getInventory().getAmount(id);
const owed = (f) => f.player.getAttribute(OWED) === 1;
const lying = (f) => h.core.ItemOnGroundManager.ownedBy(f.player.getUsername()).filter((g) => g.getItem().getId() === KEY).length;
const state = (f) => ({ pack: count(f, KEY), floor: lying(f), owed: owed(f) });
const KEPT = { pack: 0, floor: 0, owed: true };
const PACK = () => [OWN, ...Array(27).fill(I.LOBSTER)];
function owe(f) {
  h.quest("ghosts_ahoy").setStage(f.player, 4);
  STATE.set(f.player, STATE.VARBIT.SIGNATURES, STATE.SIGNATURES_BURNED);
  f.player.setAttribute(OWED, 1);
  f.player.setRegistered(true);
}
async function login(f, n = 4) {
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
  for (let i = 0; i < n; i++) { h.tick(f); await breath(); }
}
function actor(t, at = TOWN, items = PACK()) { const f = h.actor(t, { at, items, done: [] }); owe(f); return f; }
/** The next login, from a save made now. */
async function fromSave(t, f) {
  const save = PlayerSave.fromPlayer(f.player), g = h.actor(t, { at: TOWN, done: [] });
  save.applyToPlayer(g.player);
  g.player.setLocation(save.getPosition());
  g.player.setRegistered(true);
  await login(g);
  return g;
}
/** Their own full pack is back, the key still owed; with room, the next login gives it once. */
async function keptThenGiven(t, g) {
  assert.equal(count(g, OWN), 1, "their own pack");
  assert.deepEqual(state(g), KEPT);
  g.player.getInventory().deleteNumber(I.LOBSTER, 1);
  const last = await fromSave(t, g);
  assert.deepEqual(state(last), { pack: 1, floor: 0, owed: false });
}

test("a save in a Gauntlet run", async (t) => {
  const Run = require("../plugins/minigames/gauntlet/RunState.Gauntlet"), f = actor(t);
  await login(f);
  new Run.GauntletRun(f.player).start();
  for (let i = 0; i < 40 && Run.runOf(f.player)?.stage !== "prep"; i++) { h.tick(f); await breath(); }
  assert.equal(Run.runOf(f.player)?.stage, "prep");
  await login(f);
  assert.deepEqual(state(f), KEPT, "a login hook inside the run");
  const g = await fromSave(t, f);
  Run.runOf(f.player)?.end("left");
  for (let i = 0; i < 20; i++) { h.tick(f); await breath(); }
  await keptThenGiven(t, g);
});
test("an old save in the Gauntlet's lobby with the run's kit in the pack", async (t) => {
  const f = actor(t, [3034, 6124, 1], [I.LOBSTER]);
  const rows = (ids, size) => Array.from({ length: size }, (_, i) => (ids[i] ? { id: ids[i], amount: 1, meta: null } : null));
  f.player.setAttribute("gauntlet:equipment-escrow", { version: 1, stored: true, inventory: rows(PACK(), 28), equipment: rows([], f.player.getEquipment().getItems().length) });
  await login(f, 8);
  await keptThenGiven(t, f);
});
test("a save in a PvP Arena duel", async (t) => {
  const Battle = require("../plugins/minigames/duelarena/Battle.DuelArena"), f = actor(t), other = h.actor(t, { at: TOWN, done: [] });
  await login(f);
  const fight = Battle.start([f.player, other.player], 1);
  for (let i = 0; i < 60 && count(f, OWN) === 1; i++) h.tick(f);
  f.player.getInventory().setItem(0, new h.core.Item(-1, 0));
  await login(f);
  assert.deepEqual(state(f), KEPT, "a login hook inside the arena");
  const g = await fromSave(t, f);
  fight.timeUp(); h.ticks(f, 20);
  await keptThenGiven(t, g);
});
for (const game of [false, true]) test(`a save in Last Man Standing, ${game ? "playing" : "waiting"}`, async (t) => {
  const Stash = require("../plugins/minigames/lms/Stash.LastManStanding"), f = actor(t);
  await login(f);
  Stash.saveWaiting(f.player);
  if (game) Stash.saveForGame(f.player);
  h.ticks(f, 3);
  const g = await fromSave(t, f);
  Stash.restore(f.player);
  await keptThenGiven(t, g);
});
test("an old save of Last Man Standing with the stash in it", async (t) => {
  const Stash = require("../plugins/minigames/lms/Stash.LastManStanding"), f = actor(t);
  Stash.save(f.player);
  await login(f);
  await keptThenGiven(t, f);
});
test("the Recruitment Drive's grounds: put by Sir Tiffy first, then the key", async (t) => {
  const f = actor(t, [2460, 4979, 0], [I.LOBSTER]);
  h.quest("recruitment_drive").setStage(f.player, 1);
  await login(f);
  assert.deepEqual(state(f), { pack: 1, floor: 0, owed: false });
});
test("the villa of Death on the Isle, the Head Butler holding the player's things", async (t) => {
  const [who, open] = X.TALKS["the head butler"];
  const f = X.actor(t, { ...who, items: PACK() });
  owe(f);
  await login(f);
  await X.readThrough(f, open, ["I am."]);
  h.ticks(f, 6);
  assert.equal(count(f, OWN), 0, "inside, without their own things");
  const g = await fromSave(t, f);
  const inside = state(g);
  // Out by the staff entrance, as a player can at any time.
  g.fades = [];
  g.player.moveTo(new h.core.Location(1427, 2920, 0));
  h.ticks(g, 2);
  await X.readThrough(g, X.talkTo("HEAD_BUTLER"), ["Yes."]);
  h.ticks(g, 8);
  g.player.getInventory().deleteNumber(I.LOBSTER, 2);
  const last = await fromSave(t, g);
  assert.deepEqual(inside, KEPT, "not in the villa's pack");
  assert.equal(count(last, KEY), 1);
});
test("the last cell of Desert Treasure II, the chest holding the player's things", async (t) => {
  const f = actor(t, [3105, 9255, 0], []);
  h.quest("desert_treasure_ii").setStage(f.player, 7);
  const rows = (ids, size) => Array.from({ length: size }, (_, i) => [ids[i] ?? -1, ids[i] ? 1 : 0, null]);
  for (const [k, v] of Object.entries({ "medallions-placed": 7, "medallions-found": 15, "final-cell-active": true,
    "final-cell-gear": { inventory: rows(PACK(), 28), equipment: rows([], 14) } })) f.player.setAttribute(DT2 + k, v);
  await login(f);
  assert.ok(f.player.getAttribute(DT2 + "final-cell-gear"), "still held");
  assert.deepEqual(state(f), KEPT);
});
for (const where of ["Necrovarus", "the tomb door"]) test(`a trade open as ${where} is clicked loses nothing`, async (t) => {
  const f = actor(t, where === "Necrovarus" ? [3658, 3517, 0] : [3655, 3514, 1]), other = h.actor(t, { at: X.at(f), done: [] });
  f.player.getEquipment().setItem(h.core.Equipment.AMULET_SLOT, new h.core.Item(I.GHOSTSPEAK_AMULET, 1));
  await login(f);
  const trading = [f, other].map((x) => x.player.getTrading());
  for (const own of trading) own.button_delay.finished = own.request_delay.finished = () => true;
  trading[0].requestTrade(other.player); trading[1].requestTrade(f.player);
  const pack = f.player.getInventory();
  trading[0].handleItem(OWN, 1, pack.getSlotForItemId(OWN), pack, trading[0].getContainer());
  assert.equal(trading[0].getContainer().getValidItems().length, 1, "on offer");
  if (where === "Necrovarus") await h.talk(f, h.spawn(f, 2986, [3659, 3517, 0])).catch(() => {});
  else await h.clickObject(f, h.core.ObjectIdentifiers.DOOR_144, [3656, 3514]).catch(() => {});
  h.ticks(f, 3);
  trading[0].closeTrade();
  h.ticks(f, 2);
  const floor = h.core.ItemOnGroundManager.ownedBy(f.player.getUsername()).length;
  assert.deepEqual({ own: count(f, OWN), floor, ...state(f) }, { own: 1, ...KEPT, floor });
  assert.equal(floor, 0);
});
