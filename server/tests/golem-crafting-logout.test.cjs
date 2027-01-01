// Run after `yarn build`: node --test tests/golem-crafting-logout.test.cjs
// A player who leaves on the tick after arriving keeps core, fur and golem. These tests also pass without the leaving check. Real client bytes, the real engine,
// SQLite saves and logins, with every plugin loaded.
process.env.DISABLE_PLAYER_BOTS = "1";
process.env.NODE_ENV = "test";
require("./helpers/isolated-plugin-runtime.cjs")("golem-crafting-logout");
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const path = require("node:path");
const { before, afterEach, test } = require("node:test");
const { Server } = require("../dist/Server");
Server.installProductionPathResolver();
const { CachePipeline } = require("../dist/game/cache/CachePipeline");
const { PluginManager: PM } = require("../dist/plugins/PluginManager");
const { ClientConnection } = require("../dist/net/NetworkBuilder");
const { decodeClientPackets } = require("../dist/net/protocol/ClientProtocol");
const { World } = require("../dist/game/World");
const { GameEngine } = require("../dist/game/GameEngine");
const { GameConstants } = require("../dist/game/GameConstants");
const { NpcDefinitionLoader } = require("../dist/game/definition/loader/impl/NpcDefinitionLoader");
const QuestRuntime = require("../plugins/quests/QuestRuntime");
const { FRONT, SIDES } = require("../plugins/minigames/golemcrafting/Activity.GolemCrafting");

let core, engine, I;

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
afterEach(async () => {
  for (const player of [...World.getPlayers()]) if (player) await leave(player);
  await saves().flush();
});

const saves = () => GameConstants.PLAYER_PERSISTENCE;
const ticks = async (n) => { for (let i = 0; i < n; i++) await engine.run(); };
const count = ({ player }, id) => player.getInventory().getAmount(id);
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

const STEP = { north: [0, 1], east: [1, 0], south: [0, -1], west: [-1, 0] };
const bit = (player, name) => player.getPacketSender().getVarbit(core.CacheDefinitions.getVarbitId(name));
const golems = (player) => [...World.getNpcs()].filter((npc) => npc.getOwner() === player).length;
const gift = (player) => core.ItemOnGroundManager.getGroundItem(player.getUsername(), I.UNCUT_SAPPHIRE, player.getLocation(), player.getPrivateArea());

/** A new player one step from the front of a golem with four finished sides, holding its core and a fur. */
async function enter(name) {
  core.RegionManager.loadMapFiles(2596, 2257, true);
  const at = new core.Location(2596, 2257, 0);
  const n = [1, 2].find((number) => core.MapObjects.get(core.CacheDefinitions.getLocId(`golem_station_${number}`), at, null));
  const plinth = core.MapObjects.get(core.CacheDefinitions.getLocId(`golem_station_${n}`), at, null);
  const [dx, dy] = STEP[SIDES[FRONT[plinth.getFace() & 3]]];
  const client = connect(name, null);
  const { player } = client;
  PM.emitCustomEvent("account:skip-onboarding", { player });
  player.moveTo(new core.Location(at.getX() + 2 * dx, at.getY() + 2 * dy, 0));
  player.needsPlacement = false;
  await new Promise((resolve) => setImmediate(resolve));
  player.getPacketSender().sendInterfaceRemoval();
  player.getInventory().resetItems();
  player.getEquipment().resetItems();
  QuestRuntime.getRegisteredQuests().findLast((quest) => quest.key === "fallen_from_grace").setStage(player, 20);
  player.getSkillManager().setExperience(core.Skill.CRAFTING, core.SkillManager.getExperienceForLevel(80))
    .setMaxLevels(core.Skill.CRAFTING, 80, false).setCurrentLevel(core.Skill.CRAFTING, 80, false);
  for (const id of [I.CHISEL, I.HAMMER, I.SUNSTONE_CORE, I.FOX_FUR]) player.getInventory().adds(id, 1);
  player.setAttribute("golem-crafting:stations", { [n]: { started: true, progress: [5, 5, 5, 5] } });
  await ticks(2);
  return { ...client, plinth, front: new core.Location(at.getX() + dx, at.getY() + dy, 0), stage: `golem_crafting_station_${n}` };
}

/** Insert-core as the client sends it. */
function insertCore({ connection, player }, plinth) {
  const x = plinth.getLocation().getX(), y = plinth.getLocation().getY();
  const loc = core.ObjectDefinition.forPlayer(plinth.getId(), player);
  assert.equal(loc.getInteractions()[0], "Insert-core");
  const packets = decodeClientPackets(Buffer.from([96, (x + 128) & 255, x >> 8, y & 255, y >> 8, 0, loc.id >> 8, (loc.id + 128) & 255]));
  assert.deepEqual([packets[0].type, packets[0].id, packets[0].x, packets[0].y], ["object_option", loc.id, x, y]);
  return connection.dispatch(packets);
}

const LEAVE = {
  "a logout": ({ connection }) => connection.dispatch(decodeClientPackets(Buffer.from([203]))),
  "a dropped connection": ({ player }) => player.getSession().getChannel().close(),
};
for (const [index, [how, go]] of Object.entries(LEAVE).entries()) {
  test(`Insert-core in the tick of ${how} gives nothing and keeps the golem for the next login`, async (t) => {
    t.mock.method(Math, "random", () => 0.5);
    const name = `golemleave${index}`, client = await enter(name), { player, plinth, front, stage } = client;
    assert.equal(bit(player, stage), 5);
    await insertCore(client, plinth);
    await ticks(1);
    assert.ok(player.getLocation().equals(front), "arrived");
    assert.equal(bit(player, stage), 5, "the click acts on the next tick");
    await go(client);
    await ticks(1);
    assert.equal(player.isRegistered(), false, "left on that tick");
    await saves().flush();
    assert.ok(!gift(player), "no gift");
    assert.equal(golems(player), 0);
    const back = connect(name, saves().load(name));
    back.player.needsPlacement = false;
    await ticks(3);
    assert.equal(bit(back.player, stage), 5);
    assert.equal(count(back, I.SUNSTONE_CORE), 1);
    assert.equal(count(back, I.FOX_FUR), 1);
    assert.equal(bit(back.player, "golem_crafting_count"), 0);
    await insertCore(back, plinth);
    await ticks(3);
    assert.equal(bit(back.player, stage), 0, "a click after the login finishes it");
    assert.equal(count(back, I.SUNSTONE_CORE), 0);
    assert.equal(count(back, I.FOX_FUR), 0);
    assert.equal(bit(back.player, "golem_crafting_count"), 1);
    assert.ok(gift(back.player), "one gift");
  });
}
