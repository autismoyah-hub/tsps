// Run after `yarn build`: node --test tests/second-ghosts-ahoy-room.test.cjs
//
// Ghosts Ahoy: the bone key owed since a login with a full pack, and the ways the pack gets room. Written to find faults, not with the code.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const STATE = require("../plugins/quests/ghostsahoy/State.GhostsAhoy");

const KEY = 4272, OWN = 1319, OWED = "ghosts-ahoy:bone-key-owed", TOWN = [3222, 3218, 0], CRONE_HELP = 4, COMPLETE = 8;
let I;
before(async () => {
  h.key = "ghosts_ahoy";
  await h.setup([[3660, 3517], [3222, 3218]], { definitions: true });
  I = h.core.ItemIdentifiers;
});
after(() => h.teardown());

const count = (f, id) => f.player.getInventory().getAmount(id);
const owed = (f) => f.player.getAttribute(OWED) === 1;
const lying = (f, id) => h.core.ItemOnGroundManager.ownedBy(f.player.getUsername()).filter((g) => g.getItem().getId() === id).length;
/** Logged in with the key owed and this pack. */
function loggedIn(t, { items, stage = CRONE_HELP, setup = () => {} }) {
  const f = h.actor(t, { at: TOWN, stage, items, done: ["priest_in_peril", "the_restless_ghost"] });
  STATE.set(f.player, STATE.VARBIT.SIGNATURES, STATE.SIGNATURES_BURNED);
  f.player.setAttribute(OWED, 1);
  setup(f);
  f.said = [];
  const say = f.player.sendMessage;
  f.player.sendMessage = function (text, ...rest) { f.said.push(String(text)); return say.call(this, text, ...rest); };
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
  h.ticks(f, 3);
  return f;
}
const full = (t, more) => loggedIn(t, { items: [OWN, ...Array(27).fill(I.LOBSTER)], ...more });

test("a login with a full pack tells the player a key is waiting", (t) => {
  const f = full(t);
  assert.ok(owed(f) && count(f, KEY) === 0 && lying(f, KEY) === 0);
  assert.ok(f.said.some((text) => /key|inventory|room/i.test(text)), `said: ${JSON.stringify(f.said)}`);
});

test("the key takes no room of an item on offer in a trade that is then declined", (t) => {
  const f = full(t), other = h.actor(t, { at: TOWN, done: [] });
  const trading = [f, other].map((x) => x.player.getTrading());
  for (const own of trading) own.button_delay.finished = own.request_delay.finished = () => true;
  trading[0].requestTrade(other.player);
  trading[1].requestTrade(f.player);
  const pack = f.player.getInventory();
  trading[0].handleItem(OWN, 1, pack.getSlotForItemId(OWN), pack, trading[0].getContainer());
  assert.equal(trading[0].getContainer().getValidItems().length, 1, "on offer");
  h.ticks(f, 2);
  trading[0].closeTrade();
  h.ticks(f, 2);
  assert.deepEqual({ pack: count(f, OWN), floor: lying(f, OWN) }, { pack: 1, floor: 0 });
});

/** The next login, which gives an owed key when there is room. */
function loginAgain(f) {
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
  h.ticks(f, 3);
}

/** Out of the minigame with their own full pack again: room now, and the next login brings the key. */
function backOut(f) {
  assert.equal(count(f, OWN), 1, "their own pack is back");
  f.player.getInventory().deleteNumber(I.LOBSTER, 2);
  loginAgain(f);
  assert.equal(count(f, KEY), 1, "the bone key");
}

test("the key is not lost with the kit of a Gauntlet run", async (t) => {
  const Run = require("../plugins/minigames/gauntlet/RunState.Gauntlet"), f = full(t);
  f.player.setRegistered(true);
  t.after(() => f.player.setRegistered(false));
  new Run.GauntletRun(f.player).start();
  for (let i = 0; i < 40 && Run.runOf(f.player)?.stage !== "prep"; i++) { h.tick(f); await new Promise(setImmediate); }
  const run = Run.runOf(f.player);
  assert.equal(run?.stage, "prep", "inside, with the kit");
  h.ticks(f, 5);
  run.end("left");
  for (let i = 0; i < 20; i++) { h.tick(f); await new Promise(setImmediate); }
  backOut(f);
});

test("the key is not lost with the load-out of a PvP Arena duel", (t) => {
  const Battle = require("../plugins/minigames/duelarena/Battle.DuelArena");
  const f = full(t), other = h.actor(t, { at: TOWN, done: [] });
  const fight = Battle.start([f.player, other.player], 1);
  assert.ok(fight);
  for (let i = 0; i < 60 && count(f, OWN) === 1; i++) h.tick(f);
  assert.equal(count(f, OWN), 0, "in the arena, with the load-out");
  f.player.getInventory().setItem(0, new h.core.Item(-1, 0)); // One thing used up.
  h.ticks(f, 3);
  fight.timeUp();
  h.ticks(f, 20);
  backOut(f);
});

test("the key is not lost while Last Man Standing has the pack", (t) => {
  const Stash = require("../plugins/minigames/lms/Stash.LastManStanding"), f = full(t);
  Stash.saveWaiting(f.player);
  h.ticks(f, 3);
  Stash.saveForGame(f.player);
  h.ticks(f, 3);
  Stash.restore(f.player);
  h.ticks(f, 3);
  assert.equal(count(f, OWN), 1);
  assert.equal(count(f, KEY) + lying(f, KEY) + (owed(f) ? 1 : 0), 1);
});

test("the key still comes at the next login after another system ends the player's tasks (Misthalin Mystery's rowboat)", (t) => {
  const f = full(t);
  h.core.TaskManager.cancelTasks(f.player);
  f.player.getInventory().deleteNumber(I.LOBSTER, 1);
  loginAgain(f);
  assert.equal(count(f, KEY), 1);
});

test("a debt left in the save gives no second key to a player who has it", (t) => {
  const f = loggedIn(t, { items: [KEY] });
  assert.equal(count(f, KEY), 1);
});
test("a debt left in the save gives no key once the tomb door is unlocked", (t) => {
  const f = loggedIn(t, { items: [], setup: (x) => STATE.set(x.player, STATE.VARBIT.TEMPLE_DOOR, 1) });
  assert.equal(count(f, KEY), 0);
});
test("a debt left in the save gives no key after the quest", (t) => {
  const f = loggedIn(t, { items: [], stage: COMPLETE });
  assert.equal(count(f, KEY), 0);
});
test("a save without the value gives nothing", (t) => {
  const f = loggedIn(t, { items: [], setup: (x) => x.player.setAttribute(OWED, undefined) });
  assert.equal(count(f, KEY) + lying(f, KEY), 0);
});
