// Run after `yarn build`: node --test tests/second-ghosts-ahoy.test.cjs
//
// Ghosts Ahoy: what a real logout, a real server stop and the innkeeper's errand leave. Written to find these faults, not with the code.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const STATE = require("../plugins/quests/ghostsahoy/State.GhostsAhoy");
const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");

const KEY = 4272, CLEAN_BEDSHEET = 4284, TEMPLE = [3658, 3517, 0], INN = [3671, 3492, 0];
let core, I;
before(async () => {
  h.key = "ghosts_ahoy";
  await h.setup([[3660, 3517], [3671, 3493], [3222, 3218]], { definitions: true });
  core = h.core;
  I = core.ItemIdentifiers;
});
after(() => h.teardown());

const count = (f, id) => f.player.getInventory().getAmount(id);
function actor(t, { at, items, stage = 4 }) {
  const f = h.actor(t, { at, stage, items, done: ["priest_in_peril", "the_restless_ghost"] });
  f.player.getEquipment().setItem(core.Equipment.AMULET_SLOT, new core.Item(I.GHOSTSPEAK_AMULET, 1));
  return f;
}
/** The player as the next login has them, from the save. */
function relogged(t, f, at) {
  const g = h.actor(t, { at, done: [] });
  PlayerSave.fromPlayer(f.player).applyToPlayer(g.player);
  g.player.moveTo(new core.Location(...at));
  return g;
}
async function petition(t, box) {
  const f = actor(t, { at: TEMPLE, items: [I.PETITION_FORM] });
  STATE.set(f.player, STATE.VARBIT.SIGNATURES, STATE.SIGNATURES_FULL);
  await h.talk(f, h.spawn(f, 2986, [3660, 3517, 0]));
  for (let i = 0; i < 40 && !h.shown(f).text.includes(box); i++) await h.continueLine(f);
  assert.ok(h.shown(f).text.includes(box));
  return f;
}

for (const box of ["turns to ashes", "drops a key"]) {
  test(`the real logout at "${box}" saves the bone key in the pack`, async (t) => {
    const f = await petition(t, box);
    f.player.onLogout();
    assert.equal(count(relogged(t, f, TEMPLE), KEY), 1);
  });

  test(`a server stop at "${box}" saves the bone key`, async (t) => {
    const f = await petition(t, box);
    h.PM.emitServerShutdown({ timestamp: Date.now(), waitUntil() {} });
    assert.equal(count(relogged(t, f, TEMPLE), KEY), 1);
  });
}

test("Robin's reply to the fourth win, left by a real logout, is there at the next talk", async (t) => {
  const f = actor(t, { at: INN, items: [I.OAK_LONGBOW] });
  STATE.set(f.player, STATE.VARBIT.BOW, 6);
  f.player.setAttribute("ghosts-ahoy:runedraw-last", "won");
  await h.talk(f, h.spawn(f, 2995, [3671, 3493, 0]));
  assert.match(h.shown(f).text, /^I've had enough of you not paying up/);
  f.player.onLogout();
  const g = relogged(t, f, INN);
  await h.talk(g, h.spawn(g, 2995, [3671, 3493, 0]));
  assert.match(h.shown(g).text, /^I've had enough of you not paying up/);
});

test("Robin takes the innkeeper's bedsheet after a game won before Ak-Haranu's errand, as on main", async (t) => {
  const f = actor(t, { at: INN, items: [CLEAN_BEDSHEET] });
  f.player.setAttribute("ghosts-ahoy:runedraw-last", "won");
  f.player.setAttribute("ghosts-ahoy:runedraw-wins", 1);
  await h.talk(f, h.spawn(f, 2995, [3671, 3493, 0]));
  assert.equal(h.shown(f).text, "I've brought you a clean bedsheet, Robin.");
});

for (const way of ["logout", "server stop"]) {
  test(`a bone key owed to a full pack outlasts a second ${way}, as it lies on no floor`, async (t) => {
    const leave = (f) => {
      if (way === "logout") f.player.onLogout();
      else h.PM.emitServerShutdown({ timestamp: Date.now(), waitUntil() {} });
    };
    const login = (f) => {
      const g = relogged(t, f, TEMPLE);
      h.PM.emitPlayerLogin({ player: g.player, username: g.player.getUsername() });
      h.ticks(g, 3);
      return g;
    };
    const f = actor(t, { at: TEMPLE, items: [I.PETITION_FORM, ...Array(27).fill(I.LOBSTER)] });
    STATE.set(f.player, STATE.VARBIT.SIGNATURES, STATE.SIGNATURES_FULL);
    await h.talk(f, h.spawn(f, 2986, [3660, 3517, 0]));
    for (let i = 0; i < 40 && !h.shown(f).text.includes("turns to ashes"); i++) await h.continueLine(f);
    leave(f);
    const full = login(f);
    assert.equal(count(full, KEY), 0, "no room yet");
    leave(full);
    // With room at last.
    full.player.getInventory().deleteNumber(I.LOBSTER, 5);
    assert.equal(count(login(full), KEY), 1);
  });
}
