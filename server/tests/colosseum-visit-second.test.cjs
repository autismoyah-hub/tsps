// Run after `yarn build`: node --test tests/colosseum-visit-second.test.cjs
//
// Second look at the Fortis Colosseum visit: what its first tests leave open. The set-up is that of colosseum-visit.test.cjs.
process.env.DISABLE_PLAYER_BOTS = "1";
process.env.NODE_ENV = "test";
require("./helpers/isolated-plugin-runtime.cjs")("colosseum-visit-second");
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

const warnings = (c) => c.lines.filter(([text]) => text === CHOICE).length;

test("the entrance clicked again as the player lands in the city: the screen stays black until the second trip has landed", async (t) => {
  const c = await enter(t, LOBBY);
  await c.object(50750, 1796, 9506);
  await c.until(() => c.tile()[1] < 9000, "the city");
  c.log.length = 0;
  await c.object(50749, 1796, 3106);
  await c.ticks(10);
  const rows = c.trip().map((row) => row.replace(/ \+\d+$/, ""));
  const out = rows.indexOf("out"), landed = rows.indexOf(`at ${LOBBY}`);
  assert.ok(out >= 0 && landed > out, `the second trip: ${c.trip()}`);
  assert.deepEqual(rows.slice(out, landed).filter((row) => row === "in" || row === "minimap 0"), [], `the first trip's end came in the second: ${c.trip()}`);
});

test("between waves a take that a full pack refuses brings no choice warning", async (t) => {
  const c = await betweenWaves(t);
  for (let slot = 0; slot < 28; slot++) c.player.getInventory().setItem(slot, new core.Item(1931, 1));
  core.ItemOnGroundManager.registerLocation(c.player, new core.Item(MANTA_RAY, 1), c.player.getLocation().clone());
  await c.ticks(2);
  await c.take();
  await c.ticks(3);
  assert.equal(c.player.getInventory().getAmount(MANTA_RAY), 0);
  assert.equal(warnings(c), 0, "nothing was taken");
});

test("between waves arrows that go into the worn quiver bring the choice warning, as every item taken", async (t) => {
  const Quiver = require("../plugins/items/DizanasQuiver.plugin.js");
  const DRAGON_ARROW = 11212, BLESSED_QUIVER = 28951, TAKE_AMMO = 5697;
  const c = await betweenWaves(t);
  c.player.getEquipment().setItem(core.Equipment.CAPE_SLOT, new core.Item(BLESSED_QUIVER, 1));
  c.sender.sendVarbit(TAKE_AMMO, 1);
  c.player.setAttribute(Quiver.ATTRIBUTE, { id: DRAGON_ARROW, amount: 10 });
  core.ItemOnGroundManager.registerLocation(c.player, new core.Item(DRAGON_ARROW, 5), c.player.getLocation().clone());
  await c.ticks(2);
  await c.send({ type: "ground_item_action", itemId: DRAGON_ARROW, x: c.tile()[0], y: c.tile()[1], option: "Take" });
  await c.ticks(3);
  assert.equal(c.player.getAttribute(Quiver.ATTRIBUTE).amount, 15, "the arrows are in the quiver");
  assert.equal(warnings(c), 1);
});

/** A server stop that is called off at its last step: who was dying has respawned, and the world goes on. */
async function stopCalledOff(t) {
  const exit = t.mock.method(process, "exit", () => {});
  const objects = t.mock.method(core.ObjectManager, "removePluginObjects", () => 0);
  const npcs = t.mock.method(PM, "removeUnownedPluginNpcs", () => 0);
  // The stop reports being called off as an error, which clean-hook-log would count against the test.
  const report = console.error;
  const quiet = t.mock.method(console, "error", (...args) => { if (!String(args[0]).includes("shutdown cancelled")) report(...args); });
  await Server.gracefulShutdown("test", "exit", { afterPersist() { throw Object.assign(new Error("called off"), { planned: true }); } });
  assert.equal(exit.mock.callCount(), 0, "the stop was called off");
  for (const mocked of [exit, objects, npcs, quiet]) mocked.mock.restore();
}
for (const [trip, from, object] of [
  ["down to the lobby", CITY, [50749, 1796, 3106]],
  ["up to the city", LOBBY, [50750, 1796, 9506]],
  ["into the arena", [1808, 9506], [50751, 1810, 9506]],
]) test(`${trip}: who dies in the fade and has respawned by a server stop called off is not carried on`, async (t) => {
  const c = await enter(t, from);
  c.player.setAttribute("gravestones:met-death", true); // a first death goes to Death's Office
  c.player.setAttribute(Shared.ATTR.NO_WARNING, true);
  await c.object(...object);
  await c.until(() => c.log.some(([what]) => what === "out"), "the fade");
  c.player.setHitpoints(0);
  c.player.appendDeath();
  await c.ticks(1);
  await stopCalledOff(t);
  const respawn = c.tile();
  assert.ok(c.player.getHitpoints() > 0 && ![CITY, LOBBY, ARENA].some((at) => String(at) === String(respawn)), `respawned at ${respawn}`);
  await c.ticks(14);
  assert.deepEqual([c.tile(), Run.runOf(c.player) == null, c.sender.getVarbit(BUSY), c.sender.getVarbit(MINIMAP)], [respawn, true, 0, 0]);
});

// Live sends the area's song as the screen returns, +4, also when it was playing already: rsprox.net 1227 t258, 1242 t113, 660 t203 and t296, 1695 t1622 and t1727.
for (const [trip, from, object] of [["down to the lobby", CITY, [50749, 1796, 3106]], ["up to the city", LOBBY, [50750, 1796, 9506]]]) {
  test(`${trip}: the area's song is sent as the screen returns`, async (t) => {
    const c = await enter(t, from);
    await c.object(...object);
    await c.ticks(10);
    const songs = c.trip().filter((row) => row.startsWith("song "));
    assert.ok(songs.length > 0, `no song: ${c.trip()}`);
    assert.deepEqual(songs.filter((row) => !row.endsWith(" +4")), [], `${c.trip()}`);
  });
}
