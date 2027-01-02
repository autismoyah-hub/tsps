// Run after `yarn build`: node --test tests/second-forgettable-tale-part3.test.cjs
// Second look at Forgettable Tale... part 3: each test fails on 54b63a696e and names one finding.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/shadows-of-custodia.cjs");
const { encodePlaySong, encodePlayJingle } = require("../dist/net/protocol/ClientProtocol");
const { TradeRequestPacketListener } = require("../dist/net/packet/impl/TradeRequestPacketListener");
const { h, send } = X;
let I, N, core;
before(async () => {
  ({ I, N, core } = await X.setup());
  for (const [x, y] of [[2826, 10214], [2913, 10218], [2876, 10180]]) core.RegionManager.loadMapFiles(x, y);
  h.key = "forgettable_tale";
});
after(h.teardown);

const tick = (f, count = 1) => h.ticks(f, count);
const at = (f) => { const here = f.player.getLocation(); return [here.getX(), here.getY(), here.getZ()]; };
const held = (f) => f.player.getMovementQueue().isMovementBlocked();
function actor(t, stage, tile, items = []) {
  const f = X.actor(t, { stage, at: tile, items: () => items, done: ["giant_dwarf", "fishing_contest"] });
  for (const skill of ["COOKING", "FARMING"]) f.player.getSkillManager().setMaxLevels(core.Skill[skill], 30);
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  return f;
}
async function readTo(f, line, picks = []) {
  for (let i = 0; i < 80 && !h.shown(f)?.text.includes(line); i++) {
    if (h.shown(f)?.who === "menu") await h.choose(f, picks.shift());
    else await h.continueLine(f);
  }
  assert.ok(h.shown(f)?.text.includes(line), line);
}
/** Starts the scene with its last Continue. */
const begin = async (f) => { await send(f, X.packetFor(f)); tick(f); };
async function opening(t) {
  const f = actor(t, 0, [2826, 10214, 0]);
  await h.talk(f, h.spawn(f, N.COMMANDER_VELDABAN_2, [2826, 10215, 0]));
  await readTo(f, "Excellent, good luck to you in your quest!", ["Very interested!", "No.", "Yes."]);
  return f;
}
async function tale(t) {
  const f = actor(t, 9, [2913, 10221, 0], [I.KELDA_STOUT]);
  await h.talk(f, h.spawn(f, N.DRUNKEN_DWARF_2, [2914, 10221, 0]));
  await readTo(f, "First of all...", ["I need to know about the Red Axe..."]);
  return f;
}

// rsprox.com 3038ef54154c46ea9989051591be23bb t1504 silence and jingle 106, t1566 song 395 as the line closes; f0da29f3 t10466, t10529
// and 13805143 t1411, t1482 alike. No song between.
test("finding 1: the jingle plays over silence, and Keldagrim's song is sent as the line at the door closes", async (t) => {
  const f = await opening(t), session = f.player.getSession(), sent = session.sendClientPacket.bind(session);
  const SONG = encodePlaySong(0)[0], JINGLE = encodePlayJingle(0)[0], heard = [];
  let zero = null;
  session.sendClientPacket = (packet, ...rest) => {
    if (packet[0] === SONG) heard.push([f.tick - zero, packet.readUInt16BE(packet.length - 10)]);
    if (packet[0] === JINGLE) heard.push([f.tick - zero, `jingle ${packet.readUInt16BE(packet.length - 5)}`]);
    return sent(packet, ...rest);
  };
  zero = f.tick + 1;
  await begin(f);
  tick(f, 72);
  assert.match(h.shown(f)?.text ?? "", /^Well, here I am/);
  assert.deepEqual(heard, [[7, 147], [7, "jingle 106"]], "silence and the jingle, and no song while the line is up");
  heard.length = 0;
  await begin(f);
  tick(f, 2);
  assert.equal(heard.length, 1, "one song as the line closes");
  assert.ok([395, 396].includes(heard[0][1]), `Keldagrim's: ${heard}`);
});

// On main Escape closes either; the tale is told again on both.
for (const when of [1, 12, 30]) {
  test(`finding 2: a bank that opens ${when} ticks into the tale closes with Escape and leaves nobody held, as on main`, async (t) => {
    const f = await tale(t);
    await begin(f);
    tick(f, when);
    f.player.getBank(0).open();
    tick(f);
    await send(f, { type: "interface_close" });
    tick(f);
    assert.deepEqual([f.player.getInterfaceId(), held(f)], [-1, false]);
  });
  test(`finding 2: a trade a second player accepts ${when} ticks into the tale closes with Escape, as on main`, async (t) => {
    const f = await tale(t), other = actor(t, 0, [2913, 10220, 0]);
    f.player.getTrading().requestTrade(other.player);
    await begin(f);
    tick(f, when);
    if (!other.player.getLocalPlayers().includes(f.player)) other.player.getLocalPlayers().push(f.player);
    TradeRequestPacketListener.sendRequest(other.player, f.player);
    assert.equal(f.player.getInterfaceId(), 335, "the trade is up on main too");
    await send(f, { type: "interface_close" });
    tick(f);
    assert.deepEqual([f.player.getInterfaceId(), held(f)], [-1, false]);
  });
}

// `::teletome`, `::tele`: a plain moveTo. On main the player is at once where they were put.
for (const when of [3, 5, 12, 40, 62]) {
  test(`finding 3: a player whom something else moves ${when} ticks into the opening stays where it put them`, async (t) => {
    const f = await opening(t);
    await begin(f);
    tick(f, when);
    f.player.moveTo(new core.Location(3222, 3218, 0));
    tick(f, 6);
    assert.deepEqual([at(f), held(f), f.player.getPrivateArea()], [[3222, 3218, 0], false, null]);
  });
}
