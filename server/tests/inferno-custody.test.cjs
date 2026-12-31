// Real queued replies, world ticks and persistence with all plugins loaded.
process.env.DISABLE_PLAYER_BOTS = "1";
process.env.NODE_ENV = "test";
require("./helpers/isolated-plugin-runtime.cjs")("inferno-custody");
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
const { GameConstants } = require("../dist/game/GameConstants");
const { NpcDefinitionLoader } = require("../dist/game/definition/loader/impl/NpcDefinitionLoader");
const Entry = require("../plugins/minigames/inferno/Entry.Inferno");
const Run = require("../plugins/minigames/inferno/Run.Inferno");
const Exchange = require("../plugins/minigames/inferno/CapeExchange.Inferno");
const KET_KEH = 11248;
const CHAT = (162 << 16) | 568;
const YES = { type: "dialogue_continue", widgetId: (219 << 16) | 1, childIndex: 1 };
let next = 0, core, I, engine;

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


async function client() {
  const f = connect("keh" + next++, null), { player } = f;
  PM.emitCustomEvent("account:skip-onboarding", { player });
  player.getSkillManager().setMaxLevels(core.Skill.HITPOINTS, 99, false).setCurrentLevels(core.Skill.HITPOINTS, 99, false);
  core.RegionManager.loadMapFiles(2496, 5115, true);
  player.moveTo(new core.Location(2496, 5115, 0));
  player.needsPlacement = false;
  await new Promise(resolve => setImmediate(resolve));
  player.getPacketSender().sendInterfaceRemoval();
  player.getInventory().resetItems();
  await ticks(2);
  return f;
}

function ask(player, fire) {
  if (fire) {
    PM.emitCustomEvent("npc-dialogue:start", { player, npcId: KET_KEH, steps: [
      { type: "choice", prompt: "Fire cape: Really sacrifice it?", options: [
        { text: "Yes.", steps: [{ type: "message", id: "9TOkei", text: "Hand over." }] },
        { text: "No.", steps: [] },
      ] },
    ] });
  } else Exchange.exchange({ player, npcId: KET_KEH });
  assert.equal(player.getPacketSender().getChatboxGroupId(), 219);
}

for (const fire of [true, false]) {
  test((fire ? "Fire" : "Infernal") + " cape confirmation belongs to the original item and slot", async () => {
    const { connection, player } = await client(), pack = player.getInventory();
    const id = fire ? I.FIRE_CAPE : I.INFERNAL_CAPE;
    pack.adds(id, 1);
    ask(player, fire);
    await connection.dispatch([YES]);
    const slot = pack.getSlotForItemId(id);
    pack.set(slot, new core.Item(id, 1));
    connection.processTurnPackets();
    assert.equal(pack.getAmount(id), 1);
    assert.notEqual(player.getAttribute(Entry.ATTR_SACRIFICED), true);
    ask(player, fire);
    await connection.dispatch([{ ...YES }]);
    connection.processTurnPackets();
    assert.equal(pack.getAmount(id), 0);
    assert.equal(player.getAttribute(Entry.ATTR_SACRIFICED) === true, fire);
  });
}

test("Use the second cape with a full pack, then become a pet owner while another offer is open", async t => {
  const { connection, player } = await client(), pack = player.getInventory();
  pack.adds(I.INFERNAL_CAPE, 2);
  const first = pack.get(0);
  for (let slot = 2; slot < 28; slot++) pack.adds(I.BRONZE_DAGGER, 1);
  assert.equal(pack.isFull(), true);
  const target = new core.NPC(KET_KEH, new core.Location(2494, 5113, 0));
  assert.equal(PM.emitItemOnNpc({ player, target, npcId: KET_KEH, definition: target.getDefinition(),
    itemId: I.INFERNAL_CAPE, item: pack.get(1), slot: 1, handled: false }), true);
  assert.equal(player.getPacketSender().getChatboxGroupId(), 219);
  const random = core.Misc.getRandom.bind(core.Misc);
  t.mock.method(core.Misc, "getRandom", n => n === 99 ? 1 : random(n));
  await connection.dispatch([{ ...YES }]);
  connection.processTurnPackets();
  assert.ok(pack.get(0) === first);
  assert.equal(pack.isSlotFree(1), true);
  player.getPacketSender().sendInterfaceRemoval();
  ask(player, false);
  PM.emitCustomEvent("pets:award", { player, itemId: I.JAL_NIB_REK });
  await connection.dispatch([{ ...YES }]);
  connection.processTurnPackets();
  assert.equal(pack.getAmount(I.INFERNAL_CAPE), 1);
});

test("a queued answer cannot spend a cape through a bank, movement hold or BUSY write", async () => {
  const { connection, player } = await client(), pack = player.getInventory(), sender = player.getPacketSender();
  pack.adds(I.INFERNAL_CAPE, 1);
  for (const interrupt of [
    () => { player.setTeleporting(true); player.setTeleporting(false); },
    () => player.getMovementQueue().setBlockMovement(true).setBlockMovement(false),
    () => sender.sendVarbit(12393, 1).sendVarbit(12393, 0),
    () => sender.sendInterface(12),
  ]) {
    ask(player, false);
    await connection.dispatch([{ ...YES }]);
    interrupt();
    connection.processTurnPackets();
    assert.equal(pack.getAmount(I.INFERNAL_CAPE), 1);
  }
  assert.equal(player.getInterfaceId(), 12);
});

test("a redrawn Ket-Keh page cannot advance a replacement or consume unrelated tab clicks", async () => {
  const { connection, player } = await client(), sender = player.getPacketSender(), manager = player.getDialogueManager();
  const line = () => PM.emitCustomEvent("npc-dialogue:start", { player, npcId: KET_KEH,
    steps: [{ npc: "First." }, { npc: "Second." }] });
  line();
  manager.refreshCurrent();
  const click = { type: "widget_action", widgetId: (231 << 16) | 5, groupId: 231, childId: 5, slot: -1, buttonNum: 1 };
  await connection.dispatch([click]);
  line();
  const replacement = sender.getSubInterfaceAt(CHAT);
  connection.processTurnPackets();
  assert.ok(sender.getSubInterfaceAt(CHAT) === replacement);
  for (const bad of [{ widgetId: (239 << 16) | 15 }, { groupId: 161, childId: 62 }, { slot: 0 }]) {
    await connection.dispatch([{ ...click, ...bad }]);
    connection.processTurnPackets();
    assert.ok(sender.getSubInterfaceAt(CHAT) === replacement);
  }
  for (const [groupId, childId] of [[239, 15], [161, 62]]) {
    const event = { player, packet: { ...click, groupId, childId, widgetId: (groupId << 16) | childId }, handled: false };
    PM.emitCustomEvent("player:input", event);
    assert.equal(event.handled, false);
  }
  await connection.dispatch([{ ...click }]);
  connection.processTurnPackets();
  assert.notEqual(sender.getSubInterfaceAt(CHAT), replacement);
});

test("a cancelled shutdown rolls back the leap, keeps a playable arena and pays nothing", async t => {
  const { player } = await client(), other = (await client()).player;
  player.setAttribute(Entry.ATTR_SACRIFICED, true);
  Entry.jumpIn({ player });
  Run.enter(other);
  const session = Run.sessionOf(other);
  await ticks(6);
  assert.equal(player.getMovementQueue().isMovementBlocked(), true);
  const log = console.error;
  t.mock.method(console, "error", (...args) => {
    if (args[0] !== "[shutdown] afterPersist hook failed; shutdown cancelled.") log(...args);
  });
  const cancelled = new Promise(resolve => Server.shutdown("test", {
    afterPersist() { throw new Error("cancel Inferno stop"); }, onCancelled: resolve,
  }));
  assert.match(await cancelled, /cancel Inferno stop/);
  assert.equal(Server.isShuttingDown(), false);
  assert.equal(player.getMovementQueue().isMovementBlocked(), false);
  assert.equal(player.getLocation().getY(), 5115);
  assert.ok(Run.sessionOf(other) === session);
  await ticks(22);
  assert.equal(Run.sessionOf(player), null);
  assert.ok(session.npcs.size > 0);
  const npcs = [...session.area.getNpcs()];
  Run.runLogout({ player: other });
  await ticks(2);
  assert.equal(session.area.isDestroyed(), true);
  assert.ok(npcs.every(npc => !npc.isRegistered()));
  assert.equal(other.getInventory().getAmount(I.TOKKUL), 0);
  assert.equal(other.getInventory().getAmount(I.INFERNAL_CAPE), 0);
});

test("a valid statement widget action advances only its own redrawn page", async () => {
  const { player, connection } = await client(), manager = player.getDialogueManager();
  const first = new core.StatementDialogue(0, "Before."), second = new core.StatementDialogue(1, "After.");
  const request = { player, definition: core.NpcDefinition.forId(KET_KEH), step: { npc: "Before." }, text: "Before." };
  PM.emitCustomEvent("npc-dialogue:line", request);
  request.onPage?.(first);
  manager.startDialogues(new core.DialogueChainBuilder().add(first, second));
  const click = { type: "widget_action", widgetId: (229 << 16) | 4, groupId: 229, childId: 4, slot: -1, buttonNum: 1 };
  await connection.dispatch([click]);
  manager.refreshCurrent();
  connection.processTurnPackets();
  assert.ok(manager.getCurrent() === first);
  for (const bad of [{ slot: 1 }, { groupId: 239, childId: 15 }, { widgetId: (161 << 16) | 62 }]) {
    await connection.dispatch([{ ...click, ...bad }]);
    connection.processTurnPackets();
    assert.ok(manager.getCurrent() === first);
  }
  await connection.dispatch([{ ...click }]);
  connection.processTurnPackets();
  assert.ok(manager.getCurrent() === second);
});

test("a winning exchange makes room for the new pet when another already follows", async t => {
  const { player, connection } = await client(), pack = player.getInventory();
  const pet = { player, itemId: I.TZREK_JAD };
  PM.emitCustomEvent("pets:award", pet);
  assert.equal(pet.awarded, true);
  pack.adds(I.INFERNAL_CAPE, 1);
  for (let i = 1; i < 28; i++) pack.adds(I.BRONZE_DAGGER, 1);
  ask(player, false);
  const random = core.Misc.getRandom.bind(core.Misc);
  t.mock.method(core.Misc, "getRandom", n => n === 99 ? 0 : random(n));
  await connection.dispatch([{ ...YES }]);
  connection.processTurnPackets();
  assert.equal(pack.getAmount(I.INFERNAL_CAPE), 0);
  assert.equal(pack.getAmount(I.JAL_NIB_REK), 1);
  assert.equal(World.getItems().filter(item => item.getOwner() === player.getUsername()).length, 0);
});
