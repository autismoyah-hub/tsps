// Run after `yarn build`: node --test tests/golem-crafting-shutdown.test.cjs
// A server stop saves players without their logout hooks (docs/player-saves.md). What an activity holds for them then
// is in that save, and nothing is given twice when the stop is called off. Real client messages, the real shutdown,
// SQLite saves, logins and game engine, with every plugin loaded.
process.env.DISABLE_PLAYER_BOTS = "1";
process.env.NODE_ENV = "test";
require("./helpers/isolated-plugin-runtime.cjs")("golem-crafting-shutdown");
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const path = require("node:path");
const { before, beforeEach, afterEach, test } = require("node:test");
const { Server } = require("../dist/Server");
Server.installProductionPathResolver();
const { CachePipeline } = require("../dist/game/cache/CachePipeline");
const { PluginManager: PM } = require("../dist/plugins/PluginManager");
const { ClientConnection } = require("../dist/net/NetworkBuilder");
const { World } = require("../dist/game/World");
const { GameEngine } = require("../dist/game/GameEngine");
const { GameConstants } = require("../dist/game/GameConstants");
const { NpcDefinitionLoader } = require("../dist/game/definition/loader/impl/NpcDefinitionLoader");
const QuestRuntime = require("../plugins/quests/QuestRuntime");

let core, engine, exit, I;

before(async () => {
  await CachePipeline.initialize(path.resolve(__dirname, ".."));
  require("./helpers/without-tutorial-island.cjs")();
  new NpcDefinitionLoader().load();
  core = PM.getCoreApi();
  I = core.ItemIdentifiers;
  core.ObjectDefinition.init();
  core.RegionManager.init();
  PM.emitServerStartup({});
  engine = new GameEngine();
  engine.scheduleNextRun = () => {}; // ticks are driven by hand
});
beforeEach((t) => {
  // The process lives on here after a stop, so it may not end and the world keeps its objects and NPCs.
  exit = t.mock.method(process, "exit", () => {});
  t.mock.method(core.ObjectManager, "removePluginObjects", () => 0);
  t.mock.method(PM, "removeUnownedPluginNpcs", () => 0);
});
afterEach(async () => {
  goOn();
  for (const player of [...World.getPlayers()]) if (player) await leave(player);
  await saves().flush();
});

const saves = () => GameConstants.PLAYER_PERSISTENCE;
const ticks = async (n) => { for (let i = 0; i < n; i++) await engine.run(); };
const count = ({ player }, id) => player.getInventory().getAmount(id);
/** After a stop: the world goes on. */
function goOn() {
  Server.shuttingDown = false;
  saves().resumeSaves();
}

async function leave(player) {
  player.getSession().getChannel().close();
  for (let i = 0; i < 200 && player.isRegistered(); i++) { player.getCombat().reset(); await engine.run(); }
  assert.equal(player.isRegistered(), false);
}

function connect(name, save) {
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
  connection.pending = {
    username: name, credentialName: name, isNewLoginAccount: !save, profile: "main",
    passwordHash: "x", save, loginTokens: null, reconnect: false,
  };
  connection.enterWorld(0, 0);
  return { name, connection, player: connection.player };
}

async function enter({ at, items = {}, quests = {} }) {
  const client = connect("golemstop", null);
  const { player } = client;
  PM.emitCustomEvent("account:skip-onboarding", { player });
  core.RegionManager.loadMapFiles(at[0], at[1], true);
  player.moveTo(new core.Location(...at));
  player.needsPlacement = false;
  await new Promise((resolve) => setImmediate(resolve));
  player.getPacketSender().sendInterfaceRemoval();
  player.getInventory().resetItems();
  player.getEquipment().resetItems();
  for (const [key, stage] of Object.entries(quests)) QuestRuntime.getRegisteredQuests().findLast((entry) => entry.key === key).setStage(player, stage);
  for (const [id, amount] of Object.entries(items)) player.getInventory().adds(Number(id), amount);
  await ticks(2);
  return client;
}

const clickLoc = (client, { id, x, y }, option) => client.connection.dispatch([{ type: "object_option", id, x, y, clickType: core.ObjectDefinition.forPlayer(id, client.player).interactions.indexOf(option) + 1 }]);

async function until(done, what, limit = 20) {
  for (let i = 0; i < limit && !done(); i++) await ticks(1);
  assert.ok(done(), what);
}

async function stopAndLogIn({ name, player }) {
  await Server.gracefulShutdown("test");
  assert.equal(exit.mock.callCount(), 1);
  assert.equal(saves().listSnapshots(name, 1)[0].reason, "shutdown");
  const save = saves().load(name);
  goOn();
  await leave(player);
  const back = connect(name, save);
  back.player.needsPlacement = false;
  await ticks(3);
  return back;
}

test("a golem stroke stops on cancelled shutdown and only finished strokes survive restart", async (t) => {
  const client = await enter({ at: [2596, 2258, 0], quests: { fallen_from_grace: 20 },
    items: { [I.CHISEL]: 1, [I.HAMMER]: 1, [I.SUNSTONE]: 4 } });
  const { player } = client;
  player.getSkillManager().setExperience(core.Skill.CRAFTING, core.SkillManager.getExperienceForLevel(80))
    .setMaxLevels(core.Skill.CRAFTING, 80, false).setCurrentLevel(core.Skill.CRAFTING, 80, false);
  const n = [1, 2].find(number => core.MapObjects.get(core.CacheDefinitions.getLocId(`golem_station_${number}`),
    new core.Location(2596, 2257, 0), null));
  assert.ok(n, "mapped plinth");
  const loc = { id: core.CacheDefinitions.getLocId(`golem_station_${n}`), x: 2596, y: 2257 };
  const progress = (p) => p.getPacketSender().getVarbit(core.CacheDefinitions.getVarbitId(`golem_${n}_north_progress`));
  clickLoc(client, loc, "Start-golem");
  await until(() => count(client, I.SUNSTONE) === 0, "paid base");
  clickLoc(client, loc, "Shape-golem");
  await until(() => progress(player) === 1, "one stroke");
  const cancelled = [];
  const log = t.mock.method(console, "error", () => {});
  try {
    await Server.gracefulShutdown("test", "exit", {
      afterPersist() { throw new Error("keep playing"); },
      onCancelled(reason) { cancelled.push(reason); },
    });
  } finally { log.mock.restore(); }
  assert.match(cancelled.join(), /keep playing/);
  await ticks(6);
  assert.equal(progress(player), 1);
  clickLoc(client, loc, "Shape-golem");
  await until(() => progress(player) === 2, "resumed after cancellation");
  const back = await stopAndLogIn(client);
  await ticks(6);
  assert.equal(progress(back.player), 2);
  assert.equal(count(back, I.SUNSTONE), 0);
  clickLoc(back, loc, "Shape-golem");
  await until(() => progress(back.player) === 5, "fresh click finishes the side");
});
