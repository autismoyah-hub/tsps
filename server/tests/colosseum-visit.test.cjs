// Run after `yarn build`: node --test tests/colosseum-visit.test.cjs
//
// A visit to the Fortis Colosseum as two normal-world recordings have it (rsprox.net 1227 and 1242): the trips in and out, what a player
// can still do between waves, and the claimed chest with its Minimus. Real client messages, the game engine and every plugin.
process.env.DISABLE_PLAYER_BOTS = "1";
process.env.NODE_ENV = "test";
require("./helpers/isolated-plugin-runtime.cjs")("colosseum-visit");
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const path = require("node:path");
const { before, afterEach, test } = require("node:test");
const { Server } = require("../dist/Server");
Server.installProductionPathResolver();
const { CachePipeline } = require("../dist/game/cache/CachePipeline");
const { PluginManager: PM } = require("../dist/plugins/PluginManager");
const { ClientConnection } = require("../dist/net/NetworkBuilder");
const { World } = require("../dist/game/World");
const { GameEngine } = require("../dist/game/GameEngine");
const { NpcDefinitionLoader } = require("../dist/game/definition/loader/impl/NpcDefinitionLoader");
const Shared = require("../plugins/minigames/colosseum/Shared.Colosseum");
const Run = require("../plugins/minigames/colosseum/Run.Colosseum");

const BUSY = 12393, MINIMAP = 6719, WARNING_OFF = 9993;
const SCREEN = 865, CHEST = 864, MANTA_RAY = 391, SPLINTERS = 28924;
const CHOICE = "You must make a choice before continuing!";
const CITY = [1795, 3106], LOBBY = [1799, 9506], ARENA = [1824, 3094];
let core, engine, next = 0;

before(async () => {
  await CachePipeline.initialize(path.resolve(__dirname, ".."));
  require("./helpers/without-tutorial-island.cjs")();
  new NpcDefinitionLoader().load();
  core = PM.getCoreApi();
  core.ObjectDefinition.init();
  core.RegionManager.init();
  PM.emitServerStartup({});
  engine = new GameEngine();
  engine.scheduleNextRun = () => {}; // ticks are driven by hand
});
afterEach(async () => {
  for (const player of [...World.getPlayers()]) {
    if (!player) continue;
    player.getSession().getChannel().close();
    for (let i = 0; i < 200 && player.isRegistered(); i++) { player.getCombat().reset(); await engine.run(); }
  }
});

/** A player at `at` whose trip (fades, minimap, busy, tile) and chat lines are kept with their tick. */
async function enter(t, at) {
  const listeners = [];
  const connection = new ClientConnection({
    kind: "test", remoteAddress: "127.0.0.1", readyState: 1, connected: true,
    isOpen() { return this.readyState === 1; },
    send() { return true; }, onData() {}, onError() {}, onClose(listener) { listeners.push(listener); },
    close() {
      if (this.readyState !== 1) return;
      this.readyState = 3;
      this.connected = false;
      for (const listener of listeners) listener(1006, "");
    },
    disconnect() { this.close(); },
  });
  const name = `visit${next++}`;
  connection.pending = { username: name, credentialName: name, isNewLoginAccount: true, profile: "main", passwordHash: "x", save: null, loginTokens: null, reconnect: false };
  connection.enterWorld(0, 0);
  const { player } = connection;
  PM.emitCustomEvent("account:skip-onboarding", { player });
  core.RegionManager.loadMapFiles(at[0], at[1], true);
  player.moveTo(new core.Location(at[0], at[1], 0));
  player.needsPlacement = false;
  await new Promise((resolve) => setImmediate(resolve));
  const sender = player.getPacketSender(), log = [], lines = [];
  sender.sendInterfaceRemoval();
  player.getInventory().resetItems();
  player.setAttribute(Shared.ATTR.INTRO, true);
  let tick = 0;
  const c = {
    player, connection, sender, log, lines,
    tile: () => [player.getLocation().getX(), player.getLocation().getY()],
    async ticks(n = 1) { for (let i = 0; i < n; i++) { tick++; await engine.run(); } },
    async until(done, what, limit = 20) { for (let i = 0; i < limit && !done(); i++) await c.ticks(); assert.ok(done(), what); },
    send: (packet) => connection.dispatch([packet]),
    object: (id, x, y) => c.send({ type: "object_option", id, x, y, clickType: 1 }),
    minimus: (clickType) => c.send({ type: "npc_option", index: Run.runOf(player).minimus.getIndex(), clickType }),
    async choose(row) {
      await c.until(() => sender.getChatboxGroupId() === 219, "the menu");
      await c.send({ type: "dialogue_continue", widgetId: (219 << 16) | 1, childIndex: row });
    },
    take: () => c.send({ type: "ground_item_action", itemId: MANTA_RAY, x: c.tile()[0], y: c.tile()[1], option: "Take" }),
    /** The trip's rows, counted from the fade out. */
    trip() {
      const out = log.find(([what]) => what === "out")[1]; // what is sent just before the fade has its tick
      return log.filter(([, at]) => at >= out).map(([what, at]) => `${what} +${at - out}`);
    },
  };
  await c.ticks(2);
  const note = (what) => log.push([what, tick]);
  const { sendVarbit, sendSubInterface } = sender;
  const shown = new Map([[BUSY, 0], [MINIMAP, 0]]);
  t.mock.method(sender, "sendVarbit", function (id, value) {
    if (shown.has(id) && shown.get(id) !== value) { shown.set(id, value); note(`${id === BUSY ? "busy" : "minimap"} ${value}`); }
    return sendVarbit.call(this, id, value);
  });
  t.mock.method(sender, "sendSubInterface", function (uid, group, type, options) {
    const fade = group === 174 ? options?.postScripts?.[0]?.args : null;
    if (fade) note(fade[3] === 0 ? "out" : "in");
    return sendSubInterface.call(this, uid, group, type, options);
  });
  const sendSong = sender.sendSong;
  t.mock.method(sender, "sendSong", function (id, ...rest) { note(`song ${id}`); return sendSong.call(this, id, ...rest); });
  const moveTo = player.moveTo;
  t.mock.method(player, "moveTo", function (to) { note(`at ${to.getX()},${to.getY()}`); return moveTo.call(this, to); });
  const sendMessage = player.sendMessage;
  t.mock.method(player, "sendMessage", function (text) { lines.push([text, tick]); return sendMessage.call(this, text); });
  return c;
}

/** A run with wave 1 cleared and the modifier screen up by itself. */
async function betweenWaves(t) {
  const c = await enter(t, LOBBY);
  const run = Run.start(c.player);
  await c.ticks(10);
  run.completeWave();
  await c.until(() => c.player.getInterfaceId() === SCREEN, "the modifier screen");
  return { ...c, run };
}

const sorted = (rows) => [...rows].sort();
const TRIP = (to) => sorted(["busy 1 +0", "out +0", "minimap 2 +1", `at ${to} +2`, "minimap 0 +4", "busy 0 +4", "in +4"]);
/** The trip's rows with its song, one of the two of the lobby's area, sent `times` times as the screen returns. */
function assertTrip(c, to, times) {
  const rows = c.trip(), songs = rows.filter((row) => row.startsWith("song "));
  assert.deepEqual(sorted(rows.filter((row) => !songs.includes(row))), TRIP(to));
  assert.match(songs[0], /^song (811|787) \+4$/);
  assert.deepEqual(songs, Array(times).fill(songs[0]));
}

test("down to the lobby and back up: the teleport two ticks after the fade out, the screen back two later", async (t) => {
  const c = await enter(t, CITY);
  await c.object(50749, 1796, 3106);
  await c.ticks(8);
  assertTrip(c, LOBBY, 4);
  c.log.length = 0;
  await c.object(50750, 1796, 9506);
  await c.ticks(10);
  assertTrip(c, CITY, 4);
});

test("a bank opened on the way to the lobby stays busy when the screen returns", async (t) => {
  const c = await enter(t, CITY);
  await c.object(50749, 1796, 3106);
  await c.until(() => c.log.some(([what]) => what === "minimap 2"), "the trip");
  c.player.getBank(0).open();
  await c.ticks(6);
  assert.deepEqual([c.tile(), c.player.getInterfaceId(), c.sender.getVarbit(BUSY), c.sender.getVarbit(MINIMAP)], [LOBBY, 12, 1, 0]);
  c.sender.sendInterfaceRemoval();
  assert.equal(c.sender.getVarbit(BUSY), 0);
});

test("into the arena: the teleport comes a tick later, and busy lasts until Minimus has spoken", async (t) => {
  const c = await enter(t, [1808, 9506]);
  await c.object(50751, 1810, 9506);
  await c.until(() => c.sender.getChatboxGroupId() === 229, "the warning");
  await c.send({ type: "dialogue_continue", widgetId: (229 << 16) | 4, childIndex: -1 });
  assert.equal(c.sender.getVarbit(WARNING_OFF), 0);
  await c.choose(2);
  await c.ticks(14);
  assert.deepEqual(sorted(c.trip()), sorted(["busy 1 +0", "song 147 +0", "out +0", "minimap 2 +1", `at ${ARENA} +3`, "minimap 0 +4", "in +4", "busy 0 +10"]));
  assert.equal(c.sender.getVarbit(WARNING_OFF), 1, "the tunnel's warning is off");
});

test("between waves an item on the floor is taken through the modifier screen, with the choice warning every time", async (t) => {
  const c = await betweenWaves(t);
  const warned = () => c.lines.filter(([text]) => text === CHOICE).length;
  const held = () => c.player.getInventory().getAmount(MANTA_RAY);
  for (let i = 0; i < 2; i++) core.ItemOnGroundManager.registerLocation(c.player, new core.Item(MANTA_RAY, 1), c.player.getLocation().clone());
  await c.ticks(2);
  assert.equal(c.player.getInterfaceId(), SCREEN);
  for (const taken of [1, 2]) {
    await c.take();
    await c.until(() => held() === taken, `manta ray ${taken}`, 3);
    assert.equal(c.player.getInterfaceId(), -1);
    assert.equal(c.sender.getVarbit(BUSY), 0);
    assert.equal(warned(), taken);
  }
  await c.minimus(1);
  await c.until(() => c.player.getInterfaceId() === SCREEN, "the same offer again", 4);
});

test("before wave 1 a take says nothing", async (t) => {
  const c = await enter(t, LOBBY);
  Run.start(c.player);
  await c.ticks(10);
  core.ItemOnGroundManager.registerLocation(c.player, new core.Item(MANTA_RAY, 1), c.player.getLocation().clone());
  await c.ticks(2);
  await c.take();
  await c.until(() => c.player.getInventory().getAmount(MANTA_RAY) === 1, "the manta ray", 3);
  assert.deepEqual(c.lines.filter(([text]) => text === CHOICE), []);
});

test("the claimed chest: its loot's lines and busy a tick after it opens, and out by the Minimus beside it", async (t) => {
  const c = await betweenWaves(t);
  c.sender.sendVarbit(5399, 1).sendVarbit(5400, 1);
  await c.send({ type: "widget_action", widgetId: (SCREEN << 16) | 22, groupId: SCREEN, childId: 22, buttonNum: 1, slot: -1 });
  await c.until(() => c.run.chest !== null, "the chest");
  c.player.moveTo(new core.Location(1828, 3107, 0));
  await c.ticks(2);
  await c.object(50741, 1829, 3105);
  c.log.length = 0;
  c.lines.length = 0;
  let opened = 0;
  for (; opened < 5 && c.player.getInterfaceId() !== CHEST; opened++) await c.ticks();
  assert.equal(c.player.getInterfaceId(), CHEST);
  assert.equal(c.sender.getVarbit(BUSY), 0);
  assert.deepEqual(c.lines, []);
  await c.ticks();
  assert.equal(c.sender.getVarbit(BUSY), 1);
  assert.match(c.lines[0][0], /Valuable drop: 80 x Sunfire splinters/);
  assert.match(c.lines[1][0], /New item added to your collection log/);
  // Leave, from the chest: the window closes, they walk up to him and only then are they asked.
  await c.minimus(3);
  await c.ticks();
  assert.equal(c.player.getInterfaceId(), -1);
  assert.equal(c.sender.getVarbit(BUSY), 0);
  assert.notEqual(c.sender.getChatboxGroupId(), 219);
  c.log.length = 0;
  const sounds = t.mock.method(c.sender, "sendSound");
  await c.choose(1);
  assert.deepEqual(c.tile(), [1829, 3103]);
  await c.ticks(8);
  assertTrip(c, [1801, 9506], 3);
  assert.deepEqual(sounds.mock.calls.filter(({ arguments: [id] }) => id === 8014), [], "a win's sound");
});
