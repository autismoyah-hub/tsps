// Run after `yarn build`: node --test tests/forgettable-tale-old-saves.test.cjs
//
// Forgettable Tale...: a save made before the quest's talks and patch and scenes were live's goes on from where it was, through the real save, load and
// login, and so does one made in the middle of a talk now. The talks save nothing new.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const h = require("./quest-capture-harness.cjs");
const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");

const KEY = "quest.forgettable_tale.";
const AT = [2913, 10221, 0], BESIDE = [2914, 10221, 0];
const MINUTE = 60_000;
const VARBIT = { stage: 822, farming: 823, boarding: 825, region: 837, asked: [829, 830, 831], given: [826, 827, 828] };
const RED_AXE = "I need to know about the Red Axe...";
let I, N;
before(async () => {
  h.key = "forgettable_tale";
  await h.setup([AT]);
  I = h.core.ItemIdentifiers;
  N = h.core.NpcIdentifiers;
});
after(() => h.teardown());

/** `old` saved, loaded into a new player and logged in. */
function again(t, old) {
  const save = PlayerSave.fromPlayer(old.player), stage = h.stage(old), f = h.actor(t, { at: AT, stage: 0, done: [] });
  save.applyToPlayer(f.player);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  assert.equal(h.stage(f), stage);
  return f;
}
/** Saved with `attributes` as main left them, then loaded. */
function loaded(t, stage, attributes = {}, items = []) {
  const old = h.actor(t, { at: AT, stage, done: ["giant_dwarf", "fishing_contest"], items });
  for (const [key, value] of Object.entries(attributes)) old.player.setAttribute(KEY + key, value);
  return again(t, old);
}
const varbit = (f, id) => f.player.getPacketSender().getVarbit(id);

test("one who gave the beer and left before the seed gets the seed", async (t) => {
  const f = loaded(t, 3, { "beer-given": true });
  await h.converse(f, () => h.talk(f, h.spawn(f, N.DRUNKEN_DWARF_2, BESIDE)), [RED_AXE]);
  assert.deepEqual([f.player.getInventory().getAmount(I.KELDA_SEED), f.player.getAttribute(KEY + "seeds"), h.stage(f)], [1, 1, 3]);
});

test("the seeds asked for and given are known from what was saved", (t) => {
  const f = loaded(t, 3, { seeds: 1 | 4, "item-request": I.CABBAGE, "beer-given": true });
  assert.deepEqual([VARBIT.asked.map((id) => varbit(f, id)), VARBIT.given.map((id) => varbit(f, id))], [[1, 1, 0], [0, 1, 0]]);
});

test("hops planted before are as far as the time since, and harvested ones have their weeds back", (t) => {
  const growing = loaded(t, 6, { farming: 4, "plant-time": Date.now() - 12 * MINUTE });
  assert.ok([6, 7].includes(varbit(growing, VARBIT.farming)), `two or three growth ticks in twelve minutes: ${varbit(growing, VARBIT.farming)}`);
  const grown = loaded(t, 6, { farming: 8, "plant-time": Date.now() - 60 * MINUTE });
  assert.equal(varbit(grown, VARBIT.farming), 8);
  const bare = loaded(t, 7, { farming: 3, "plant-time": Date.now() - 60 * MINUTE }, [I.KELDA_HOPS]);
  assert.equal(varbit(bare, VARBIT.farming), 0);
});

test("the tunnel is open until the meeting has been seen, and boarded up after it", (t) => {
  for (const [stage, value, open, region] of [[12, 100, 1, 0], [15, 118, 1, 1], [16, 120, 0, 0], [17, 130, 0, 0], [18, 140, 0, 0]]) {
    const f = loaded(t, stage, { boarding: true, conductor: true, library: 15, puzzle: 7 });
    assert.deepEqual([varbit(f, VARBIT.stage), varbit(f, VARBIT.boarding), varbit(f, VARBIT.region)], [value, open, region], `stage ${stage}`);
  }
});

test("a story heard before stays heard", (t) => {
  const f = loaded(t, 10, { "had-stout": true });
  assert.equal(varbit(f, VARBIT.stage), 70);
});


test("one who logs out in the middle of the tale gets another stout from the barmaid, and hears it all", async (t) => {
  const before = loaded(t, 9, { "had-stout": true }, [I.KELDA_STOUT]);
  await h.talk(before, h.spawn(before, N.DRUNKEN_DWARF_2, BESIDE));
  await h.choose(before, RED_AXE);
  for (let i = 0; i < 40 && before.player.getInventory().getAmount(I.KELDA_STOUT); i++) await h.continueLine(before);
  assert.deepEqual([h.stage(before), varbit(before, VARBIT.stage)], [9, 65]);
  const f = again(t, before);
  assert.equal(varbit(f, VARBIT.stage), 60);
  await h.converse(f, () => h.talk(f, h.spawn(f, N.BARMAID, [2912, 10221, 0])), ["I'd like a Kelda stout please."]);
  assert.equal(f.player.getInventory().getAmount(I.KELDA_STOUT), 1);
  await h.converse(f, () => h.talk(f, h.spawn(f, N.DRUNKEN_DWARF_2, BESIDE)), [RED_AXE]);
  h.ticks(f, 60); // his tale's glimpses, where they are played
  for (let i = 0; i < 60 && h.stage(f) === 9; i++) { if (h.shown(f)) await h.continueLine(f); else h.tick(f); }
  assert.equal(h.stage(f), 10);
});

test("one who has asked Khorvak and Gauss is told of it again after a login, and nothing else is lost", async (t) => {
  const before = loaded(t, 3, { seeds: 1, "beer-given": true });
  await h.converse(before, () => h.talk(before, h.spawn(before, N.KHORVAK_A_DWARVEN_ENGINEER, BESIDE)));
  assert.equal(varbit(before, 831), 1);
  const f = again(t, before);
  assert.deepEqual([varbit(f, 831), f.player.getAttribute(KEY + "seeds")], [0, 1]);
  f.player.getInventory().add(new h.core.Item(I.DWARVEN_STOUT, 1), false);
  await h.converse(f, () => h.talk(f, h.spawn(f, N.KHORVAK_A_DWARVEN_ENGINEER, BESIDE)), ["What if I offer you a drink?"]);
  assert.equal(f.player.getAttribute(KEY + "seeds"), 9);
});

test("a save made inside a scene's copy, as when the server stops there, comes back at the scene's way out", (t) => {
  const old = loaded(t, 1);
  old.player.setAttribute(KEY + "scene-exit", [2913, 10218, 0]);
  const save = PlayerSave.fromPlayer(old.player), f = h.actor(t, { at: [3200, 3200, 0], stage: 0, done: [] });
  save.applyToPlayer(f.player);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  const at = f.player.getLocation();
  assert.deepEqual([at.getX(), at.getY(), at.getZ(), f.player.getAttribute(KEY + "scene-exit") ?? null], [2913, 10218, 0, null]);
});
