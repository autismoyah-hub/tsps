// Run after `yarn build`: node --test tests/cold-war-recordings.test.cjs
// Cold War's scenes and steps by tick against rsprox.com recordings (normal worlds, revision 243), and every way out of them.
// A: 300c2e36841f43ea9c1ae44288bc0a0e, B: 93016b8ba75f4a3390e0351f3ffc9e04, C: 6ea42b7da4a64bd783eba09f208e19a3.
// Real players, packets, dialogue, maps and plugins.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
require("./helpers/clean-hook-log.cjs");

const KGP = "cold-war:kgp", HIDE = "cold-war:hide", GREETING = "cold-war:greeting", VERSION = "cold-war:save-version";
const SUIT = 10595, PENGUIN = 846, COINS = 995;
const PEN = [2645, 10424, 0], ICEBERG = [2660, 3989, 1], RELLEKKA = [2706, 3735, 0], ZOO = [2595, 3266, 0], LUMBRIDGE = [3222, 3218, 0];
const ATMOSPHERE = (161 << 16) | 1, FADE = 174, EYES = 504, SHIP = 505;
const LARRY = { ZOO: 827, RELLEKKA: 828, ICEBERG: 829, FARM: 1980 };
let core;

before(async () => {
  h.key = "cold_war";
  h.tick = h.worldTick;
  await h.setup([[2660, 3989], [2706, 3735], [2595, 3266], [3205, 3265], [2660, 10397], [2645, 10424], [2675, 10418], [2656, 10423],
    [2643, 4033], [2635, 4055], [2630, 4013], [2650, 4040], LUMBRIDGE], { definitions: true });
  core = h.core;
});
after(() => h.teardown());

const at = (f) => { const l = f.player.getLocation(); return [l.getX(), l.getY(), l.getZ()]; };
const quests = (f) => h.stage(f);
const carried = (f, id) => f.player.getInventory().getAmount(id);
const worn = (f) => f.player.getEquipment().getItems()[core.Equipment.CAPE_SLOT]?.getId() ?? -1;
const inCopy = (f) => f.player.getPrivateArea() !== null;
const blocked = (f) => f.player.getMovementQueue().isMovementBlocked();
const CUTSCENE = 542;
const inScene = (f) => blocked(f) || f.player.getPacketSender().getVarbit(CUTSCENE) === 1;
const own = (f, id) => [...core.World.getNpcs()].filter((npc) => npc?.getOwner?.() === f.player && npc.getId() === id);
/** A copy's tile as the real map's, for `anchor` (a real tile) shown on the player's start in the copy. */
const items = (f, ids) => { for (const [id, amount] of ids) f.player.getInventory().adds(id, amount); };

/** A player with a log of what they are sent, each entry with its tick. */
function actor(t, { stage, tile, suit = false, attributes = {}, carry = [] }) {
  const f = h.actor(t, { stage, at: tile, done: [], items: [COINS], attributes: { [VERSION]: 2, [GREETING]: "4,1,5", ...attributes } });
  for (const [key, value] of Object.entries(attributes)) f.player.setAttribute(key, value);
  f.player.setAttribute("account:onboarded", true);
  items(f, carry);
  const skills = f.player.getSkillManager();
  for (const skill of [core.Skill.HUNTER, core.Skill.AGILITY, core.Skill.CRAFTING, core.Skill.CONSTRUCTION, core.Skill.THIEVING]) {
    skills.setMaxLevels(skill, 50);
    skills.setCurrentLevel(skill, 50, false);
  }
  if (suit) f.player.getEquipment().setItem(core.Equipment.CAPE_SLOT, new core.Item(SUIT, 1));
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  h.ticks(f, 2);
  f.log = [];
  const sender = f.player.getPacketSender();
  const note = (name, entry) => {
    const original = sender[name].bind(sender);
    sender[name] = (...args) => {
      const row = entry(...args);
      if (row) f.log.push([f.tick, ...row]);
      return original(...args);
    };
  };
  note("mountSubInterface", (uid, id, _type, options) => {
    if (uid !== ATMOSPHERE) return null;
    if (id !== FADE) return ["over", id];
    return [options.postScripts[0].args[1] === 255 && options.postScripts[0].args[3] === 0 ? "out" : "in"];
  });
  note("sendSoundEffect", (id, _loops, delay = 0) => ["sound", id, delay]);
  note("sendAreaSound", (id, x, y) => ["area sound", id, x, y]);
  note("sendSong", (id) => ["song", id]);
  note("sendJingle", (id, ms) => ["jingle", id, ms]);
  note("sendInterface", (id) => ["window", id]);
  note("sendInterfaceAnimation", (component, seq) => ["window seq", component, seq]);
  note("sendCameraMoveTo", (_x, _y, height, { rate, rate2 }) => ["camera", height, rate, rate2]);
  note("sendCameraLookAt", (_x, _y, height, { rate, rate2 }) => ["look", height, rate, rate2]);
  note("sendCameraReset", () => ["camera back"]);
  note("sendGlobalGraphic", (graphic, tile) => ["graphic", graphic.getId(), tile.getX(), tile.getY()]);
  note("sendObjectAnimation", (_object, animation) => ["loc seq", animation.getId()]);
  const move = f.player.moveTo.bind(f.player);
  f.player.moveTo = (tile, ...rest) => {
    f.log.push([f.tick, "moved", tile.getX(), tile.getY()]);
    return move(tile, ...rest);
  };
  return f;
}
/** What the log has since `from`, as [ticks after it, ...], of the kinds named. */
const since = (f, from, ...kinds) => f.log.filter(([tick, kind]) => tick >= from && kinds.includes(kind)).map(([tick, ...rest]) => [tick - from, ...rest]);
const first = (f, from, kind, ...values) => since(f, from, kind).find((row) => values.every((value, i) => row[i + 2] === value))?.[0];

/** Continues lines and answers menus until `done`; the packet of the last continue goes out on `f.tick`, answered on the next. */
async function until(f, done, picks = [], limit = 200) {
  const queue = [...picks];
  for (let i = 0; i < limit; i++) {
    if (done()) return;
    const line = h.shown(f);
    if (line?.who === "menu") await h.choose(f, queue.shift() ?? assert.fail(`no pick for ${line.text}`));
    else if (line) await h.continueLine(f);
    else h.tick(f);
  }
  assert.fail(`never: ${done}; said ${JSON.stringify(f.said.slice(-3))}`);
}
const says = (f, text) => () => h.shown(f)?.text?.startsWith(text) === true;
const larry = (f, id, tile) => h.talk(f, h.spawn(f, id, tile));
const click = (f, id, x, y) => h.dispatch(f, { type: "object_option", id, x, y, clickType: 1 });
const npcsAt = (f, id) => own(f, id).map((npc) => [npc.getLocation().getX() - f.player.getLocation().getX(), npc.getLocation().getY() - f.player.getLocation().getY()]);

// ------------------------------------------------------------------------------------------------- the boats

for (const [name, from, landing, seq, start] of [
  // A t1485-1503, C t4768-4786: from the zoo as well, with one of Larry's stories first.
  ["Larry at the zoo, with the suit", ZOO, ICEBERG, 5735, async (f) => {
    items(f, [[SUIT, 1]]);
    await larry(f, LARRY.ZOO, [2596, 3266, 0]);
    await until(f, says(f, "On the way I'll tell you"), ["Yes, I have it.", "Yes"]);
    await h.continueLine(f);
  }],
  // C t3729-3740.
  ["the boat on the iceberg", [2659, 3988, 1], RELLEKKA, 5736, (f) => click(f, 21175, 2654, 3985)],
]) {
  test(`${name}: the ship, its song and jingle, and the landing`, async (t) => {
    const f = actor(t, { stage: 25, tile: from });
    await start(f);
    await until(f, () => f.log.some(([, kind]) => kind === "out"));
    const left = f.log.find(([, kind]) => kind === "out")[0];
    h.ticks(f, 14);
    const model = core.CacheDefinitions.getComponentId("peng_ship_journey:misc_shipmodel");
    assert.deepEqual(since(f, left, "song", "jingle", "window", "window seq").slice(0, 4), [
      [2, "song", 147], [2, "jingle", 171, 4200], [2, "window", SHIP], [2, "window seq", model, seq],
    ]);
    assert.equal(first(f, left, "moved", landing[0], landing[1]), 9);
    assert.equal(first(f, left, "in"), 10);
    assert.deepEqual(at(f), landing);
    assert.equal(blocked(f), false);
  });
}
