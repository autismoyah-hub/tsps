// Run after `yarn build`: node --test tests/dossier-closes-its-own-box.test.cjs
// The dossier's countdown (Black Knights' Fortress), read with the client's own bytes alone, inside a scene and beside
// other content. It lasts as long as its own box: rsprox 262164b0 12388-12396 (clicked again), 950ecc9a 13164-13195 and
// 76224f49 6173-6176 (walked off).
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const h = require("./quest-capture-harness.cjs");
const { decodeClientPackets } = require("../dist/net/protocol/ClientProtocol");
const { Server } = require("../dist/Server");
const { GameConstants } = require("../dist/game/GameConstants");
const Voyages = require("../plugins/world/ferries/Voyages.Ferries");

h.key = "below_ice_mountain";
h.tick = h.worldTick;
const DOSSIER = 9589, SHARK = 385, KNIFE = 946, LOGS = 1511, OAK_LOGS = 1521;
const BUSY = 12393, CHAT = (162 << 16) | 568, MAKE_MENU = 270;
const READING = 4549, EXPLODING = 4551;
const RECRUIT = "quest.below_ice_mountain.";
const RPS = [10659, "Below Ice Mountain", "burntof-master-of-explosives-rock-paper-scissors"];
before(() => h.setup([[2956, 3368], [3222, 3218], [3211, 3425], [3075, 3438], [2772, 3229], [2683, 3263], [2540, 4715]], { definitions: true }));
after(() => h.teardown());

const hex = (n, size = 4) => n.toString(16).padStart(size, "0");
/** A short with 128 added to its low byte. */
const shortAdd = (n) => hex(n >> 8, 2) + hex((n + 128) & 255, 2);
const bytes = (f, frame) => f.connection.dispatch(decodeClientPackets(Buffer.from(frame, "hex")));
/** IF_BUTTON<op> on the item's slot of 149:0. */
const pack = (f, id, op) => bytes(f, hex(23 + op, 2) + "00950000" + hex(f.player.getInventory().getItems().findIndex((item) => item?.getId() === id)) + hex(id));
const read = (f) => pack(f, DOSSIER, 2);
const walk = (f, x, y) => bytes(f, "10" + shortAdd(y) + "00" + shortAdd(x) + "0080");
const talkTo = (f, npc) => bytes(f, "4c00" + shortAdd(npc.getIndex()));
const SETTINGS = "1700740020ffffffff";

const has = (f, id = DOSSIER) => f.player.getInventory().getAmount(id);
const out = (f) => f.player.getPacketSender();
const held = (f) => f.player.getMovementQueue().isMovementBlocked();
const where = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY(), f.player.getLocation().getZ()];
const boxes = (f) => f.calls.filter(({ name, args }) => name === "sendString" && /self destruct in/.test(args[0])).map(({ tick, args }) => [tick, Number(args[0].match(/in (\d)/)[1])]);
const played = (f, id) => f.animations.filter((a) => a.id === id).map((a) => a.tick);
const busyAt = (f) => f.calls.filter(({ name, args }) => name === "sendVarbit" && args[0] === BUSY).map(({ tick, args }) => [tick, args[1]]);
const actor = (t, options = {}) => { const f = h.actor(t, { at: [3222, 3218, 0], done: [], items: [DOSSIER], ...options }); h.ticks(f, 2); f.calls.length = 0; return f; };
/** Over: kept, nothing exploded, no box of its own, nobody held or busy. */
function stopped(f) {
  h.ticks(f, 10);
  assert.equal(has(f), 1, "the dossier is kept");
  assert.deepEqual(played(f, EXPLODING), []);
  assert.equal(held(f), false);
  assert.equal(out(f).getVarbit(BUSY), 0);
}

/** Continues every line and takes the first answer of every menu, until `done`. */
async function goOn(f, limit, done) {
  for (let i = 0; i < limit && !done(); i++) {
    const line = h.shown(f);
    if (line?.who === "menu") await h.choose(f, line.text.split("|")[0]);
    else if (line?.text && !out(f).isChatboxHeld()) await h.continueLine(f);
    else h.tick(f);
  }
}
/** Rock, paper, scissors with Burntof, at the tick its room opens, before the first line. */
async function rockPaperScissors(t, item) {
  const f = actor(t, { stage: 1, at: [2956, 3368, 0], items: [item], attributes: { [RECRUIT + "burntof"]: 15 } });
  h.QuestRuntime.startTranscript(h.PM.createApi("DossierTest"), f.player, ...RPS);
  await goOn(f, 40, () => f.player.getPrivateArea());
  assert.ok(f.player.getPrivateArea(), "the room is open");
  return f;
}

/** Ticks from the room to the scene's first line. */
function untilLine(f) {
  let ticks = 0;
  for (; ticks < 20 && !/^The rulesh/.test(h.shown(f)?.text ?? ""); ticks++) h.tick(f);
  assert.ok(ticks > 1 && ticks < 20, "the scene waits before its first line");
  return ticks;
}

// The last tick of the wait is the line's own: the click lands on the open line, as in the test below.
test("read at any tick of the wait in Burntof's room, the scene goes on to its end", async (t) => {
  const last = untilLine(await rockPaperScissors(t, SHARK)) - 2;
  for (let wait = 0; wait <= last; wait++) await t.test("+" + wait, async (t) => {
    const f = await rockPaperScissors(t, DOSSIER);
    h.ticks(f, wait);
    await read(f);
    h.tick(f);
    assert.deepEqual(boxes(f).map(([, count]) => count), [3], "the item click is taken");
    await goOn(f, 150, () => !f.player.getPrivateArea());
    assert.ok(!f.player.getPrivateArea(), "back in the inn"); // never equal(): it would print the whole area
    await goOn(f, 30, () => f.player.getAttribute(RECRUIT + "burntof") === 40);
    assert.equal(f.player.getAttribute(RECRUIT + "burntof"), 40, "recruited");
    stopped(f);
  });
});

test("read on the scene's open line, it does what any item there does", async (t) => {
  const after = [];
  for (const item of [DOSSIER, SHARK]) {
    const f = await rockPaperScissors(t, item);
    untilLine(f);
    await pack(f, item, 2);
    h.ticks(f, 15);
    after.push([!!f.player.getPrivateArea(), h.shown(f), held(f), out(f).getVarbit(BUSY), out(f).getChatboxGroupId()]);
  }
  assert.deepEqual(after[0], after[1]);
});

test("alone, it counts down and explodes as before", async (t) => {
  const f = actor(t), from = f.tick + 1;
  await read(f);
  h.ticks(f, 12);
  assert.deepEqual(boxes(f), [[from, 3], [from + 2, 3], [from + 4, 2], [from + 6, 1]]);
  assert.deepEqual([played(f, READING), played(f, EXPLODING)], [[from], [from + 8]]);
  assert.deepEqual(busyAt(f), [[from, 1], [from + 9, 0]]);
  assert.equal(has(f), 0);
  assert.equal(out(f).getChatboxGroupId(), -1);
});

test("read from a full pack, only the dossier goes", async (t) => {
  const f = actor(t, { items: [...Array(27).fill(SHARK), DOSSIER] });
  await read(f);
  h.ticks(f, 12);
  assert.deepEqual([has(f), has(f, SHARK)], [0, 27]);
});

test("two reads in one tick are one reading", async (t) => {
  const f = actor(t), from = f.tick + 1;
  await read(f);
  await read(f);
  h.ticks(f, 12);
  assert.deepEqual([has(f), played(f, EXPLODING)], [0, [from + 8]]);
  assert.deepEqual(boxes(f).slice(-3), [[from + 2, 3], [from + 4, 2], [from + 6, 1]]);
  assert.equal(out(f).getVarbit(BUSY), 0);
});

test("clicked again in the countdown, it stops at once and is kept; the next click reads it", async (t) => {
  const f = actor(t), from = f.tick + 1;
  await read(f);
  h.ticks(f, 5);
  await read(f);
  h.tick(f);
  assert.equal(out(f).getChatboxGroupId(), -1);
  assert.deepEqual(busyAt(f), [[from, 1], [from + 5, 0]]); // 262164b0: 12388, 12393
  assert.deepEqual(played(f, READING), [from]);
  await read(f);
  h.ticks(f, 9);
  assert.deepEqual([played(f, READING), played(f, EXPLODING)], [[from, from + 6], [from + 14]]);
  assert.equal(has(f), 0);
});

test("a walk click in the countdown walks, and the dossier is kept", async (t) => {
  const f = actor(t);
  await read(f);
  h.ticks(f, 2);
  assert.equal(held(f), false);
  await walk(f, 3222, 3221);
  h.ticks(f, 4);
  assert.deepEqual(where(f), [3222, 3221, 0]);
  stopped(f);
});

test("a teleport tablet in the countdown teleports, and the dossier is kept", async (t) => {
  const tablet = h.core.ItemIdentifiers.VARROCK_TELEPORT, f = actor(t, { items: [DOSSIER, tablet] });
  await read(f);
  h.ticks(f, 2);
  await pack(f, tablet, 2);
  h.ticks(f, 8);
  assert.ok(where(f)[1] > 3400, String(where(f)));
  assert.equal(has(f, tablet), 0);
  stopped(f);
});

const TALKS = { "Hans's talk": ["HANS", [3222, 3218, 0], /^Hello/], "Kolodion's talk in the Mage Arena's bank": ["KOLODION", [2540, 4715, 0], /^Hello there/] };
for (const [name, [npcName, at, line]] of Object.entries(TALKS)) test(`${name}, begun in the countdown, keeps its line`, async (t) => {
  const f = actor(t, { at }), npc = h.spawn(f, h.core.NpcIdentifiers[npcName], [at[0] + 1, at[1], 0]);
  await read(f);
  h.tick(f);
  await talkTo(f, npc);
  h.ticks(f, 2);
  stopped(f);
  assert.match(h.shown(f).text, line);
  const said = h.shown(f).text;
  await h.continueLine(f);
  assert.notEqual(h.shown(f)?.text, said, "it can be continued");
});

test("Marley's meal goes on to its last line, which recruits", async (t) => {
  const sandwich = h.core.ItemIdentifiers.STEAK_SANDWICH;
  const f = actor(t, { stage: 1, at: [3075, 3438, 0], items: [DOSSIER, sandwich], attributes: { [RECRUIT + "marley"]: 10 } });
  await h.talk(f, h.spawn(f, 10642, [3076, 3438, 0]));
  for (let i = 0; i < 3; i++) await h.continueLine(f);
  assert.deepEqual([f.player.getAttribute(RECRUIT + "marley"), has(f, sandwich)], [35, 0], "eating");
  await read(f);
  await goOn(f, 40, () => f.player.getAttribute(RECRUIT + "marley") === 40);
  assert.equal(f.player.getAttribute(RECRUIT + "marley"), 40);
  stopped(f);
});

for (const wait of [0, 2, 4]) test(`read ${wait} ticks into a ferry's fade, the trip lands and the countdown runs on`, async (t) => {
  const f = actor(t, { at: [2772, 3229, 0] });
  assert.ok(Voyages.travel(f.player, "barnaby-ardougne"));
  h.ticks(f, wait);
  await read(f);
  h.ticks(f, 14);
  assert.deepEqual(where(f), [2683, 3263, 1]);
  assert.deepEqual([has(f), held(f), out(f).getVarbit(BUSY)], [0, false, 0]);
});

for (const first of ["the window", "the dossier"]) test(`All Settings stays open beside the countdown, ${first} first`, async (t) => {
  const f = actor(t);
  if (first === "the window") await bytes(f, SETTINGS);
  else await read(f);
  h.tick(f);
  if (first === "the window") await read(f);
  else await bytes(f, SETTINGS);
  h.ticks(f, 13);
  assert.equal(f.player.getInterfaceId(), 134);
  assert.equal(has(f), 0);
});

test("a bank opened in the countdown stays open and keeps its busy", async (t) => {
  const f = actor(t);
  await read(f);
  h.tick(f);
  f.player.getBank(0).open();
  h.ticks(f, 13);
  assert.equal(f.player.getInterfaceId(), 12);
  assert.equal(out(f).getVarbit(BUSY), 1);
  assert.equal(has(f), 0);
});

test("a make menu opened in the countdown stays", async (t) => {
  const f = actor(t, { items: [DOSSIER, KNIFE, LOGS, OAK_LOGS] });
  await read(f);
  h.tick(f);
  await f.connection.dispatch([{ type: "inventory_use_on", slot: 1, itemId: KNIFE, target: { kind: "inventory", slot: 2, itemId: LOGS } }]);
  h.ticks(f, 2);
  assert.ok(f.player.getCreationMenu());
  stopped(f);
  assert.ok(f.player.getCreationMenu());
  assert.equal(out(f).getSubInterfaceAt(CHAT).groupId, MAKE_MENU);
});

test("another message box in the countdown's place stays, though it is the same interface", async (t) => {
  const f = actor(t);
  await read(f);
  h.tick(f);
  h.core.StatementDialogue.send(f.player, "Another message.");
  const box = out(f).getSubInterfaceAt(CHAT);
  stopped(f);
  assert.ok(out(f).getSubInterfaceAt(CHAT) === box, "the same box is still up");
  assert.equal(boxes(f).length, 1);
});

test("a trade opened in the countdown stays open on both sides", async (t) => {
  const f = actor(t, { items: [DOSSIER, LOGS] }), g = actor(t, { at: [3223, 3218, 0], items: [OAK_LOGS] });
  await read(f);
  h.tick(f);
  g.player.getTrading().requestTrade(f.player);
  f.player.getTrading().requestTrade(g.player);
  const states = () => [f, g].map(({ player }) => player.getTrading().getState());
  const open = states();
  assert.ok(open.every((state) => state >= h.core.TradeState.TRADE_SCREEN));
  h.ticks(f, 13);
  assert.deepEqual(states(), open);
  f.player.getTrading().closeTrade();
  assert.deepEqual([has(f, LOGS), has(g, OAK_LOGS)], [1, 1]);
});

test("a death ends the countdown before it explodes", async (t) => {
  const f = actor(t);
  await read(f);
  h.ticks(f, 3);
  f.player.setHitpoints(0);
  f.player.appendDeath();
  h.ticks(f, 14);
  assert.deepEqual(played(f, EXPLODING), []);
  assert.deepEqual([held(f), out(f).getVarbit(BUSY), out(f).getChatboxGroupId()], [false, 0, -1]);
});

test("a hold and a busy of something else are still there afterwards", async (t) => {
  const f = actor(t);
  f.player.getMovementQueue().setBlockMovement(true);
  const hold = f.player.getMovementQueue().getBlockMovementGeneration();
  out(f).sendVarbit(BUSY, 1);
  await read(f);
  h.ticks(f, 13);
  assert.equal(has(f), 0);
  assert.equal(held(f), true);
  assert.equal(f.player.getMovementQueue().getBlockMovementGeneration(), hold);
  assert.equal(out(f).getVarbit(BUSY), 1);
});

for (const tick of [1, 5, 8, 9]) {
  test(`a logout ${tick} ticks into the countdown leaves the player free, the dossier gone only once it has exploded`, async (t) => {
    const f = actor(t);
    await read(f);
    h.ticks(f, tick);
    const left = has(f);
    f.player.onLogout();
    h.ticks(f, 12);
    assert.deepEqual([has(f), left], tick < 9 ? [1, 1] : [0, 0]);
    assert.equal(held(f), false);
  });

  test(`a server stop called off ${tick} ticks into the countdown lets it run on`, async (t) => {
    const f = actor(t), saves = GameConstants.PLAYER_PERSISTENCE;
    await read(f);
    h.ticks(f, tick);
    t.mock.method(saves, "refusedAtShutdown", () => Promise.reject(new Error("write failed")));
    const { error } = console;
    console.error = (...args) => { if (!String(args[0]).startsWith("[shutdown] Persistence failed")) error(...args); };
    try { await Server.gracefulShutdown("test"); } finally { console.error = error; }
    assert.equal(Server.isShuttingDown(), false);
    h.ticks(f, 12);
    assert.deepEqual([has(f), held(f), out(f).getVarbit(BUSY), out(f).getChatboxGroupId()], [0, false, 0, -1]);
  });
}
