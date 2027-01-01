"use strict";
process.env.DISABLE_PLAYER_BOTS = "1";
process.env.NODE_ENV = "test";
require("./helpers/isolated-plugin-runtime.cjs")("bone-voyage-reader");
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const path = require("node:path");
const { before, afterEach, test } = require("node:test");
// Bone Voyage at sea, tick by tick, as rsprox.com abbde8cdc9d8490abb20892c39cdb62c (revision 243, world 409) has it: real clicks
// through the real connection. Run after `yarn build`: node --test tests/bone-voyage-sailing.test.cjs
const { Server } = require("../dist/Server");
Server.installProductionPathResolver();
const { CachePipeline } = require("../dist/game/cache/CachePipeline");
const { PluginManager: PM } = require("../dist/plugins/PluginManager");
const { ClientConnection } = require("../dist/net/NetworkBuilder");
const { World } = require("../dist/game/World");
const { GameEngine } = require("../dist/game/GameEngine");
const { GameConstants } = require("../dist/game/GameConstants");
const { NpcDefinitionLoader } = require("../dist/game/definition/loader/impl/NpcDefinitionLoader");
const { decodeClientPackets } = require("../dist/net/protocol/ClientProtocol");
const QuestRuntime = require("../plugins/quests/QuestRuntime");

let core, engine;
let next = 0;
const npcs = [];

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
  for (const player of [...World.getPlayers()]) if (player) await leave(player);
  for (const npc of npcs.splice(0)) World.getNpcs().remove(npc);
  await GameConstants.PLAYER_PERSISTENCE.flush();
});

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

const DECK = [3363, 3453, 1];
const VOYAGE = "quest.bone_voyage.voyage";
const ATMOSPHERE = (161 << 16) | 1;
const quest = () => QuestRuntime.getRegisteredQuests().findLast((entry) => entry.key === "bone_voyage");
const state = (p) => p.getAttribute(VOYAGE);
const open = (p, group) => p.getPacketSender().isSubInterfaceOpen(group);
const bar = (p) => p.getPacketSender().getVarbit(5798);
const at = (p) => [p.getLocation().getX(), p.getLocation().getY(), p.getLocation().getZ()];

/** A player on the canal barge's deck with both protections handed over. `save` logs them in with it instead. */
async function enter(save = null) {
  const client = connect(`voyager${next++}`, save && { applyToPlayer(p) { p.setLocation(new core.Location(...DECK)); save(p); } });
  const { player } = client;
  PM.emitCustomEvent("account:skip-onboarding", { player });
  core.RegionManager.loadMapFiles(DECK[0], DECK[1], true);
  if (!save) {
    player.moveTo(new core.Location(...DECK));
    for (const key of ["charm", "potion"]) player.setAttribute(`quest.bone_voyage.${key}`, 2);
    quest().setStage(player, 9);
  }
  player.needsPlacement = false;
  await new Promise((resolve) => setImmediate(resolve));
  await ticks(2);
  player.getPacketSender().sendInterfaceRemoval();
  // What the client is sent, by tick.
  client.sent = [];
  const sender = player.getPacketSender(), script = sender.sendInterfaceScript;
  sender.sendInterfaceScript = function (id, args) { if (id === 1993) client.sent.push(args[1]); return script.apply(this, arguments); };
  return client;
}

/** Client bytes, then a tick. */
async function click({ connection }, hex) {
  await connection.dispatch(decodeClientPackets(Buffer.from(hex, "hex")));
  await engine.run();
}
const le = (v) => (v & 255).toString(16).padStart(2, "0") + ((v >> 8) & 255).toString(16).padStart(2, "0");
const leAdd = (v) => ((v >> 8) & 255).toString(16).padStart(2, "0") + ((v + 128) & 255).toString(16).padStart(2, "0");
const beAdd = (v) => ((v + 128) & 255).toString(16).padStart(2, "0") + ((v >> 8) & 255).toString(16).padStart(2, "0");
const int = (v) => v.toString(16).padStart(8, "0");
const button = (child) => `17${int((604 << 16) | child)}ffffffff`;
const answer = (n) => `3e${leAdd(n)}${int((219 << 16) | 1)}`;
const proceed = (p) => { const group = p.getPacketSender().getChatboxGroupId(); return `3e${leAdd(0xffff)}${int((group << 16) | (group === 229 ? 4 : 5))}`; };
const chatbox = (p) => p.getPacketSender().getChatboxGroupId();

function leadNavigator() {
  const npc = core.NPC.create(core.NpcIdentifiers.LEAD_NAVIGATOR, new core.Location(3363, 3454, 1));
  World.getNpcs().add(npc);
  npcs.push(npc);
  return npc;
}

/** From the Lead Navigator to "I'm ready, let's go." on the screen. */
async function askToSail(client) {
  const npc = leadNavigator();
  await ticks(1);
  await click(client, `4c00${leAdd(npc.getIndex())}`);
  for (let i = 0; i < 40 && chatbox(client.player) !== 219; i++) {
    if (chatbox(client.player) >= 0) await click(client, proceed(client.player)); else await ticks(1);
  }
  assert.equal(chatbox(client.player), 219, "the Lead Navigator asks");
}

/** At sea from a save, the controls opened by a click on them. */
async function atSea(voyage) {
  const client = await enter((p) => {
    for (const key of ["charm", "potion"]) p.setAttribute(`quest.bone_voyage.${key}`, 2);
    p.setAttribute("quest.bone_voyage.stage", 10);
    p.setAttribute(VOYAGE, { phase: "sailing", progress: 0, points: 0, bearing: 0, throttle: 1, lastThrottle: 1, steer: 0, ticks: 0, offCourse: 0, prevailing: 4, ...voyage });
  });
  const tile = client.player.getArea().sourceTile(1818, 4760, 1);
  await click(client, `60${beAdd(tile.getX())}${le(tile.getY())}00${leAdd(30569)}`);
  for (let i = 0; i < 6 && !open(client.player, 604); i++) await ticks(1);
  assert.ok(open(client.player, 604) && open(client.player, 603), "the controls are open");
  client.player.getArea().state.ticks = 0; // the next update is four ticks away
  return client;
}
/** No gust and no change of the wind. */
async function steadyWind(run) {
  const random = Math.random;
  Math.random = () => 0.5;
  try { await run(); } finally { Math.random = random; }
}
/** How many ticks until this is so. */
async function after(done, max = 30) {
  for (let i = 1; i <= max; i++) { await ticks(1); if (done()) return i; }
  assert.fail(`not within ${max} ticks: ${done}`);
}

/** Logs out, and in again from what the disk holds. */
async function relog({ name, player }) {
  await leave(player);
  await GameConstants.PLAYER_PERSISTENCE.flush();
  const save = GameConstants.PLAYER_PERSISTENCE.load(name);
  assert.ok(save, "the save is on the disk");
  const again = connect(name, save);
  again.player.needsPlacement = false;
  await new Promise((resolve) => setImmediate(resolve));
  await ticks(2);
  return again.player;
}
const BREAD = 2309;
const INVENTORY = (149 << 16);
/** Every kind of packet `player:world-input` carries (NetworkBuilder.ts, WORLD_INTERACTIONS and a spell on the inventory), as it is decoded. */
const WORLD_INPUT = (player, slot) => {
  const [x, y, level] = at(player), on = { x, y: y + 1 };
  const item = { slot, itemId: BREAD, widgetId: INVENTORY }, spell = { spellWidget: 218, spellChild: 20, spellItemId: -1 };
  return {
    world: [
      { type: "move", worldX: x, worldY: y + 1, modifierFlags: 0 }, { type: "pathfind", id: 1, fromX: x, fromY: y, level, toX: x, toY: y + 1, size: 1 },
      { type: "teleport", ...on, level }, { type: "world_map_click", ...on, level },
      { type: "npc_option", index: 1, clickType: 1 }, { type: "object_option", id: 30569, ...on, clickType: 1 }, { type: "world_entity_option", index: 1, clickType: 1 },
      { type: "player_option", index: 2, option: 3 }, { type: "ground_item_action", itemId: BREAD, ...on, optionIndex: 3 },
      { type: "item_on_player", targetIndex: 2, ...item }, { type: "item_on_npc", targetIndex: 1, ...item }, { type: "item_on_object", objectId: 30569, ...on, ...item },
      { type: "item_on_ground", groundItemId: BREAD, ...on, ...item },
      { type: "spell_on_npc", targetIndex: 1, ...spell }, { type: "spell_on_player", targetIndex: 2, ...spell }, { type: "spell_on_object", objectId: 30569, ...on, ...spell },
      { type: "spell_on_ground", groundItemId: BREAD, ...on, ...spell },
      ...["npc", "loc", "ground", "player"].map((kind) => ({ type: "inventory_use_on", slot, itemId: BREAD, target: { kind, id: 1, ...on, level } })),
    ],
    inventory: [
      { type: "inventory_action", slot, itemId: BREAD, widgetId: INVENTORY, option: "Eat" },
      { type: "inventory_use_on", slot, itemId: BREAD, target: { kind: "inventory", slot: slot + 1, itemId: BREAD } },
      { type: "widget_target", targetWidgetId: INVENTORY, targetSlot: slot, targetItemId: BREAD, sourceWidgetId: (218 << 16) | 20, sourceSlot: -1, sourceItemId: -1 },
    ],
  };
};
const breadSlot = (player) => player.getInventory().getItems().findIndex((item) => item?.getId() === BREAD);
/** From the answer into the first wait or, two boxes on, the second. */
async function inWait(second) {
  const client = await enter(), { player } = client;
  player.getInventory().add(new core.Item(BREAD, 2), false);
  await askToSail(client);
  await click(client, answer(1));
  if (second) {
    await after(() => chatbox(player) === 229);
    await click(client, proceed(player));
    await click(client, proceed(player));
  }
  assert.equal(chatbox(player), -1);
  assert.ok(player.getDialogueManager().isActive(), "the talk waits");
  return client;
}
const controls = (p) => { const tile = p.getArea().sourceTile(1818, 4760, 1); return `60${beAdd(tile.getX())}${le(tile.getY())}00${leAdd(30569)}`; };

// ---- The reader's own checks of 5b36f95e54.
const SAILS = [["lowered", 0, 12], ["half", 1, 8], ["full", 2, 4]];
const WAIT = [12, 8, 4];
const points = (p) => Number(p.getAttribute("quest.points") ?? 0);
/** A seeded row of numbers. */
const dice = (seed) => () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };

// Each death tick of the landing (READER_DEATHS=from-to cuts it), each followed by a dropped connection at each later tick until the scroll.
for (const [sails, throttle, wait] of SAILS) {
  for (let died = 0; died <= wait + 6; died++) test(`${sails} sails, a death ${died} after the bar filled, then a logout at each tick`, async () => {
    for (let out = 0; died + out <= wait + 7; out++) {
      const where = `${sails}, died +${died}, left +${died + out}`;
      const client = await atSea({ progress: 90, throttle, lastThrottle: throttle }), had = points(client.player);
      await after(() => bar(client.player) === 100);
      await ticks(died);
      client.player.setHitpoints(0);
      client.player.appendDeath();
      await ticks(out);
      client.player.getSession().getChannel().close();
      for (let i = 0; i < 200 && client.player.isRegistered(); i++) await engine.run();
      const left = at(client.player);
      assert.ok(left[0] < 3300, `${where}: respawned before the save (${left})`);
      const player = await relog(client);
      await ticks(3);
      assert.deepEqual(at(player), left, `${where}: moved by the login`);
      await ticks(wait + 8);
      assert.deepEqual(at(player), left, `${where}: moved later`);
      assert.equal(quest().getStage(player), 11, where);
      assert.equal(points(player) - had, 1, `${where}: completed once`);
      assert.equal(open(player, 174), false, `${where}: no fade left`);
      await leave(player);
    }
  });
}

test("random sail clicks: every step and the landing wait follow the sails at the step before", () => steadyWind(async () => {
  for (let seed = 1; seed <= 24; seed++) {
    const roll = dice(seed * 7919), throttle = seed % 3;
    const client = await atSea({ throttle, lastThrottle: throttle }), { player } = client, sender = player.getPacketSender(), script = sender.sendInterfaceScript;
    let sent = 0;
    sender.sendInterfaceScript = function (id) { if (id === 1993) sent++; return script.apply(this, arguments); };
    let sails = throttle, due = WAIT[sails], got = 0, closes = null;
    for (let tick = 1; tick <= 400 && closes === null; tick++) {
      let hex = "", changed = 0;
      for (let n = Math.floor(roll() * 6) - 2; n > 0; n--) {
        const up = roll() < 0.5, next = Math.max(0, Math.min(2, sails + (up ? 1 : -1)));
        hex += button(up ? 11 : 12);
        if (next !== sails) changed++;
        sails = next;
      }
      if (hex) await client.connection.dispatch(decodeClientPackets(Buffer.from(hex, "hex")));
      sent = 0;
      await engine.run();
      const step = tick === due;
      if (step) { got += 10; due = tick + WAIT[sails]; }
      assert.equal(bar(player), got, `seed ${seed} tick ${tick}`);
      assert.equal(sent, changed + (step ? 1 : 0), `seed ${seed} tick ${tick}: script 1993 on steps and for clicks only`);
      if (player.getArea()?.state) player.getArea().state.bearing = 0;
      if (got === 100) closes = due - tick;
    }
    assert.equal(await after(() => !open(player, 604)), closes, `seed ${seed}: the landing wait`);
    assert.equal(await after(() => at(player).join() === "3723,3784,1"), 3);
    await leave(player);
  }
}));

test("the public recording's raw clicks, on the tick they were sent: each bar step", async (t) => {
  if (!process.env.READER_RECORDING) return t.skip("READER_RECORDING: the recording's lines as JSON");
  const rec = JSON.parse(require("node:fs").readFileSync(process.env.READER_RECORDING, "utf8"));
  const client = await atSea({}), { player } = client, seen = [];
  let last = 0;
  for (let tick = 2401; tick <= 2688; tick++) {
    for (const [, child] of rec.clicks.filter(([at]) => at === tick)) await client.connection.dispatch(decodeClientPackets(Buffer.from(button(child), "hex")));
    await engine.run();
    if (bar(player) !== last) seen.push([tick, last = bar(player)]);
    const wind = rec.scripts.find(([at]) => at === tick);
    if (wind) player.getArea().state.bearing = wind[1][0];
  }
  assert.deepEqual(seen, rec.bar.filter(([at]) => at <= 2688));
  assert.equal(seen.length, 36);
});

/** What the game did with each packet of `player:world-input`: [type, dropped]. */
async function watched(run) {
  const emit = PM.emitCustomEvent, seen = [];
  PM.emitCustomEvent = function (name, event) { const result = emit.apply(this, arguments); if (name === "player:world-input") seen.push([event.packet.type + (event.packet.target ? `:${event.packet.target.kind}` : ""), event.handled]); return result; };
  try { await run(); } finally { PM.emitCustomEvent = emit; }
  return seen;
}
for (const second of [false, true]) test(`each kind of packet alone in the ${second ? "second" : "first"} wait`, async (t) => {
  const kinds = WORLD_INPUT({ getLocation: () => new core.Location(...DECK) }, 0);
  for (const group of ["world", "inventory"]) for (let i = 0; i < kinds[group].length; i++) {
    const client = await inWait(second), { player } = client, packet = WORLD_INPUT(player, breadSlot(player))[group][i], spot = at(player);
    const seen = await watched(async () => { await client.connection.dispatch([packet]); await ticks(1); });
    t.diagnostic(`${second ? 2 : 1} ${group} ${JSON.stringify(seen)} talk ${player.getDialogueManager().isActive()}`);
    assert.equal(seen.length, 1, packet.type);
    assert.equal(seen[0][1], group === "world", packet.type);
    assert.equal(player.getDialogueManager().isActive() || chatbox(player) >= 0, group === "world", packet.type);
    if (group === "world") assert.deepEqual(at(player), spot);
    await leave(player);
  }
});

// Older than #12070: a login puts a player who died before the bar was full, and respawned, back on the barge.
for (const [sails, throttle] of SAILS) test(`a death at sea with ${sails} sails, before the bar is full, then a login: the player stays where they respawned`, async () => {
  const client = await atSea({ progress: 20, throttle, lastThrottle: throttle }), { player } = client;
  player.setHitpoints(0);
  player.appendDeath();
  await after(() => at(player)[0] < 3300, 12);
  const spot = at(player);
  assert.deepEqual(at(await relog(client)), spot);
});

// Older than #12070 too, in the first wait only.
const TABLET = 8007; // Varrock teleport
for (const [where, wait] of [["in the wait before the crew's first box", 1], ["over the crew's first box", 3]]) test(`a teleport tablet broken ${where}, then a login: the player stays where the tablet took them`, async () => {
  const client = await enter(), { player } = client;
  player.getInventory().add(new core.Item(TABLET, 1), false);
  await askToSail(client);
  await click(client, answer(1));
  await ticks(wait - 1);
  const slot = player.getInventory().getItems().findIndex((item) => item?.getId() === TABLET);
  await click(client, `19${int(INVENTORY)}${slot.toString(16).padStart(4, "0")}${TABLET.toString(16).padStart(4, "0")}`);
  await ticks(12);
  const gone = player.getInventory().getAmount(TABLET) === 0, spot = at(player);
  const back = await relog(client);
  if (gone) assert.deepEqual(at(back), spot);
});
