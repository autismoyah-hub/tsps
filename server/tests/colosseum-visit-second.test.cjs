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
const Lobby = require("../plugins/minigames/colosseum/Lobby.Colosseum");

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

/** The fade out of each trip is a click of its own: the entrance, the stairs, or the tunnel with its warning turned off. */
const DOWN = [50749, 1796, 3106], UP = [50750, 1796, 9506], TUNNEL = [50751, 1810, 9506];
const screen = (c) => c.log.findLast(([what]) => what === "in" || what === "out")[0];
/** Nothing of a trip is left: the screen and the minimap are back, and they can walk. */
const settled = (c) => [screen(c), c.sender.getVarbit(MINIMAP), c.sender.getVarbit(BUSY), c.player.getAttribute(Shared.ATTR.ENTERING) === true];

/** `count` trips from `from`, each begun by `begin` as many ticks after the last as `gap`: what each tick of the last one showed. */
async function tripsOnTop(t, from, begin, gap, count) {
  const c = await enter(t, from);
  for (let i = 0; i < count; i++) {
    if (i > 0) await c.ticks(gap);
    c.log.length = 0;
    begin(c.player);
  }
  await c.ticks(8);
  return c;
}

for (const [name, from, begin, to] of [
  ["down", CITY, (player) => Lobby.goDown({ player }), LOBBY],
  ["up", LOBBY, (player) => Lobby.goUp({ player, objectId: UP[0] }), CITY],
]) test(`${name}: a second and a third trip begun on any tick of the one before run their own time, and only the newest ends`, async (t) => {
  for (const count of [2, 3]) for (const gap of [0, 1, 2, 3, 4, 5]) {
    const c = await tripsOnTop(t, from, begin, gap, count), what = `${count} trips ${gap} apart: ${c.trip()}`;
    const rows = c.trip().filter((row) => /^(in|at|minimap 0|busy 0)/.test(row));
    assert.deepEqual(sorted(rows), sorted([`at ${to} +2`, "minimap 0 +4", "busy 0 +4", "in +4"]), what);
    assert.deepEqual([c.tile(), ...settled(c)], [to, "in", 0, 0, false], what);
  }
});

test("there and back: a trip the other way begun on any tick of one ends where it goes", async (t) => {
  const down = (player) => Lobby.goDown({ player }), up = (player) => Lobby.goUp({ player, objectId: UP[0] });
  for (const [from, first, second, to] of [[CITY, down, up, CITY], [LOBBY, up, down, LOBBY]]) for (const gap of [0, 1, 2, 3, 4]) {
    const c = await enter(t, from), what = `${gap} ticks into the one to ${from === CITY ? "the lobby" : "the city"}`;
    first(c.player);
    await c.ticks(gap);
    c.log.length = 0;
    second(c.player);
    await c.ticks(8);
    assert.deepEqual(c.trip().filter((row) => row.startsWith("in")), ["in +4"], `${what}: ${c.trip()}`);
    assert.deepEqual([c.tile(), ...settled(c)], [to, "in", 0, 0, false], what);
  }
});

test("a click on the stairs or the tunnel on any tick of the way into the arena changes nothing of it", async (t) => {
  for (const object of [UP, TUNNEL]) for (const gap of [0, 1, 2, 3]) {
    const c = await enter(t, [1808, 9506]), what = `${object[0]}, ${gap} ticks in`;
    c.player.setAttribute(Shared.ATTR.NO_WARNING, true);
    await c.object(...TUNNEL);
    await c.until(() => c.log.some(([row]) => row === "out"), "the fade");
    await c.ticks(gap);
    await c.object(...object);
    await c.ticks(14 - gap);
    assert.deepEqual(c.trip().filter((row) => /^(out|in|at)/.test(row)), ["out +0", `at ${ARENA} +3`, "in +4"], what);
    assert.ok(Run.runOf(c.player), what);
    assert.deepEqual(settled(c), ["in", 0, 0, false], what);
  }
});

test("a lobby trip and the way into the arena begun on any tick of each other: the newest is the player's", async (t) => {
  const up = (player) => Lobby.goUp({ player, objectId: UP[0] }), arena = (player) => Lobby.enterArena(player);
  for (const [first, second, run] of [[up, arena, true], [arena, up, false], [arena, arena, true]]) for (const gap of [0, 1, 2]) {
    const c = await enter(t, LOBBY), what = `${first === up ? "up" : "arena"}, ${second === up ? "up" : "arena"} ${gap} later`;
    first(c.player);
    await c.ticks(gap);
    second(c.player);
    await c.ticks(16);
    assert.equal(Boolean(Run.runOf(c.player)), run, what);
    if (!run) assert.deepEqual(c.tile(), CITY, what);
    assert.deepEqual(settled(c), ["in", 0, 0, false], what);
  }
});

for (const [name, from, begin, ticks] of [
  ["down", CITY, (c) => Lobby.goDown({ player: c.player }), 2],
  ["up", LOBBY, (c) => Lobby.goUp({ player: c.player, objectId: UP[0] }), 2],
  ["into the arena", LOBBY, (c) => Lobby.enterArena(c.player), 3],
  ["out of the arena", LOBBY, async (c) => { const run = Run.start(c.player); await c.ticks(12); run.end("left"); }, 2],
]) test(`${name}: who dies in the fade stays at the respawn, also when a server stop called off ends the death early`, async (t) => {
  for (let fell = 0; fell < ticks; fell++) for (let stop = fell; stop <= ticks; stop++) {
    const c = await enter(t, from), what = `fell at +${fell}, ${stop === ticks ? "no stop" : `stop at +${stop}`}`;
    PM.emitCustomEvent("gravestones:met-death", { player: c.player }); // a first death goes to a Death's Office of their own
    await begin(c);
    await c.ticks(fell);
    c.player.setHitpoints(0);
    c.player.appendDeath();
    await c.ticks(stop - fell);
    if (stop < ticks) await stopCalledOff(t);
    await c.ticks(16);
    assert.deepEqual([c.tile(), c.player.getHitpoints() > 0, Run.runOf(c.player) == null, ...settled(c)], [[3222, 3218], true, true, "in", 0, 0, false], what);
  }
});

test("a teleport that takes the player away on any tick of a trip is the last word, and the lobby's song stays behind", async (t) => {
  for (const gap of [0, 1, 2, 3]) {
    const c = await enter(t, CITY);
    Lobby.goDown({ player: c.player });
    await c.ticks(gap);
    c.player.moveTo(new core.Location(3222, 3218, 0));
    await c.ticks(8);
    assert.deepEqual([c.tile(), ...settled(c)], [[3222, 3218], "in", 0, 0, false], `${gap} ticks in`);
    assert.deepEqual(c.trip().filter((row) => /^song (811|787)/.test(row)), [], `${gap} ticks in`);
  }
});

// Live sends the area's song as the screen returns, also the one already playing: rsprox.net 1227 t258 (811), 1242 t113 (787).
test("the lobby's song comes four times as the screen returns: the one playing, or one of the area's after another", async (t) => {
  for (const [from, object] of [[CITY, DOWN], [LOBBY, UP]]) for (const playing of [811, 787, 76]) {
    const c = await enter(t, from);
    c.player.getSession().setCurrentMusicTrack(playing);
    await c.object(...object);
    await c.ticks(10);
    const songs = c.trip().filter((row) => row.startsWith("song "));
    assert.equal(songs.length, 4, `${c.trip()}`);
    assert.equal(new Set(songs).size, 1);
    assert.match(songs[0], playing === 76 ? /^song (811|787) \+4$/ : new RegExp(`^song ${playing} \\+4$`));
  }
});

test("between waves an item taken by Telekinetic Grab brings the choice warning too, and one it can't take does not", async (t) => {
  const c = await betweenWaves(t), at = c.player.getLocation().clone();
  core.ItemOnGroundManager.registerLocation(c.player, new core.Item(MANTA_RAY, 1), at);
  await c.ticks(2);
  const item = core.ItemOnGroundManager.getGroundItem?.(c.player, MANTA_RAY, at) ?? core.World.getItems().find((one) => one.getItem().getId() === MANTA_RAY);
  assert.equal(core.ItemOnGroundManager.transferToInventory(c.player, item, "telegrab"), 1);
  assert.equal(warnings(c), 1);
  for (let slot = 0; slot < 28; slot++) c.player.getInventory().setItem(slot, new core.Item(1931, 1));
  core.ItemOnGroundManager.registerLocation(c.player, new core.Item(MANTA_RAY, 1), at);
  await c.ticks(2);
  const next = core.World.getItems().find((one) => one.getItem().getId() === MANTA_RAY);
  assert.equal(core.ItemOnGroundManager.transferToInventory(c.player, next, "telegrab"), 0);
  assert.equal(warnings(c), 1);
});

test("the way out plays its sound (8014) after a win only, as the player lands", async (t) => {
  for (const won of [true, false]) {
    const c = await enter(t, LOBBY), run = Run.start(c.player), sounds = [];
    await c.ticks(12);
    if (won) run.loot.victoryLoot = [];
    t.mock.method(c.sender, "sendSound", function (id) { if (id === 8014) sounds.push(String(c.tile())); return this; });
    run.end("left");
    await c.ticks(8);
    assert.deepEqual(sounds, won ? ["1801,9506"] : []);
  }
});

/**
 * Sound 8014 goes with a best Glory that is beaten, not with a win. Leagues VI, the only recordings of it: rsprox.net 1150 beats
 * the best (4130) on seven ways out and plays it on all seven, two of them deaths (t12277, t13184); 27 wins that don't beat it
 * (1150 from t27095, 1156, 1239, 1247, 4119) are silent. In a normal world 1227 has a first best (0 to 200, a claim) without it.
 */
async function wonRun(t, best) {
  const c = await enter(t, LOBBY), run = Run.start(c.player);
  await c.ticks(12);
  c.player.setAttribute(Shared.ATTR.GLORY, best);
  run.wave = 11;
  run.completeWave();
  await c.until(() => run.stage === "finished", "the chest", 30);
  const { sendSound } = c.sender;
  t.mock.method(c.sender, "sendSound", function (id, ...rest) { if (id === 8014) c.log.push(["8014", c.log.at(-1)?.[1]]); return sendSound.call(this, id, ...rest); });
  c.log.length = 0;
  return { ...c, run };
}

test("a win that does not beat the best Glory leaves without sound 8014", async (t) => {
  const c = await wonRun(t, 1_000_000_000);
  c.run.end("left");
  await c.ticks(8);
  assert.deepEqual(c.tile(), [1801, 9506]);
  assert.deepEqual(c.trip().filter((row) => row.startsWith("8014")), []);
});

test("a win that beats an earlier best Glory plays sound 8014 as the screen returns, two ticks after the teleport", async (t) => {
  const c = await wonRun(t, 1);
  c.run.end("left");
  await c.ticks(8);
  assert.deepEqual(c.trip().filter((row) => row.startsWith("8014")), ["8014 +4"]); // 1150 t15080 out, t15082 teleport, t15084
});

test("a death in a run that beats an earlier best Glory plays sound 8014 as the player lands in the lobby", async (t) => {
  const c = await enter(t, LOBBY), run = Run.start(c.player), heard = [];
  PM.emitCustomEvent("gravestones:met-death", { player: c.player });
  await c.ticks(12);
  c.player.setAttribute(Shared.ATTR.GLORY, 1);
  run.glory = 2000;
  const { sendSound } = c.sender;
  let n = 0, landed = null;
  t.mock.method(c.sender, "sendSound", function (id, ...rest) { if (id === 8014) heard.push(n); return sendSound.call(this, id, ...rest); });
  c.player.setHitpoints(0);
  c.player.appendDeath();
  for (; n < 14; n++) { await c.ticks(); if (landed === null && !Run.runOf(c.player)) landed = n; }
  assert.equal(c.player.getAttribute(Shared.ATTR.GLORY), 2000, "the best is beaten");
  assert.deepEqual(heard, [landed]);
});
