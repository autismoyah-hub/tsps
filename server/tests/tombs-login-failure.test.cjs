// Run after `yarn build`: node --test tests/tombs-login-failure.test.cjs
// The login after a logout in the middle of a challenge of the Tombs of Amascut, alone and with no death invocation:
// rsprox.net 231/00390 ticks 0-9, probably after the logout at the end of 231/00389. Packets tick by tick, then every way out of the
// scene at every tick of it, and the logins that have no such scene.
// Real engine: every plugin, real raids, logouts, saves, logins, teleports, deaths and World ticks.
process.env.DISABLE_PLAYER_BOTS = "1";
process.env.NODE_ENV = "test";
require("./helpers/isolated-plugin-runtime.cjs")("tombs-login-failure");
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const path = require("node:path");
const { before, test } = require("node:test");
const { Server } = require("../dist/Server");
Server.installProductionPathResolver();
const { CachePipeline } = require("../dist/game/cache/CachePipeline");
const { PluginManager: PM } = require("../dist/plugins/PluginManager");
const { ClientConnection } = require("../dist/net/NetworkBuilder");
const { PlayerSession } = require("../dist/net/PlayerSession");
const P = require("../dist/net/protocol/ClientProtocol");
const { World } = require("../dist/game/World");
const { GameConstants } = require("../dist/game/GameConstants");
const { ForceMovement } = require("../dist/game/model/ForceMovement");
const Raid = require("../plugins/minigames/toa/RaidState.TombsOfAmascut");
const Invocations = require("../plugins/minigames/toa/Invocations.TombsOfAmascut");
const Parties = require("../plugins/minigames/toa/Parties.TombsOfAmascut");
const Shared = require("../plugins/minigames/toa/Shared.TombsOfAmascut");

const ATMOSPHERE = (161 << 16) | 1;
const OVERLAY_HUD = (161 << 16) | 8;
const WELCOME_SCREEN = 378;
const [WHIP, TAB, NECTAR, FILLER, BONES] = [4151, 8007, 27315, 1265, 526]; // bones: what any death leaves
const NO_FADES = { fadeOutDelay: 0, fadeOutSpeed: 0, fadeInDelay: 0, fadeInSpeed: 0 };
const EIGHT_DASHES = Array(8).fill("-").join("<br>");
const fade = (...args) => P.encodeWidgetOpenSub(ATMOSPHERE, 174, 1, { postScripts: [{ scriptId: 948, args }] });
/** What the scene is made of, by the frame the client gets. */
const PARTS = {
  "welcome screen": P.encodeWidgetSetRoot(WELCOME_SCREEN),
  "raid panel": P.encodeWidgetOpenSub(ATMOSPHERE, 481, 1),
  "black": fade(0, 0, 0, 0, 0),
  "minimap dark": P.encodeVarbit(6719, 2),
  "failure line": P.encodeChatMessage("game", "You failed to survive the Tombs of Amascut."),
  "silence": P.encodePlaySong(147, NO_FADES),
  "jingle": P.encodePlayJingle(90, 4718),
  "damage taken 0": P.encodeVarbit(14323, 0),
  "fade in": fade(0, 0, 0, 255, 50),
  "minimap lit": P.encodeVarbit(6719, 0),
  "lobby music": P.encodePlaySong(734, NO_FADES),
  "fade closed": P.encodeWidgetCloseSub(ATMOSPHERE),
  "lobby overlay": P.encodeWidgetOpenSub(OVERLAY_HUD, 773, 1),
  "eight dashes": P.encodeWidgetSetText((773 << 16) | 5, EIGHT_DASHES),
  "busy": P.encodeVarbit(12393, 1),
};
const EXPECTED = [
  // Login bootstrap, before the recorded scene.
  [0, "fade closed"], [0, "fade closed"], [0, "minimap lit"],
  [0, "minimap dark"], [0, "raid panel"], [0, "black"],
  [3, "failure line"], [3, "silence"], [3, "jingle"],
  [6, "damage taken 0"],
  [7, "minimap lit"], [7, "fade in"], [7, "lobby music"],
  [9, "fade closed"], [9, "lobby overlay"], [9, "eight dashes"],
];

let core;
let next = 0;
let tick = 0;
/** session -> [tick, part] of each of those frames. */
const sent = new WeakMap();
const { sendClientPacket } = PlayerSession.prototype;
PlayerSession.prototype.sendClientPacket = function (frame) {
  const part = Object.keys(PARTS).find((name) => PARTS[name].equals(frame) || (name === "eight dashes" && isDashes(frame)));
  if (part) (sent.get(this) ?? sent.set(this, []).get(this)).push([tick, part]);
  return sendClientPacket.call(this, frame);
};
const isDashes = (frame) => frame[0] === PARTS["eight dashes"][0] && frame.includes(EIGHT_DASHES);

before(async () => {
  await CachePipeline.initialize(path.resolve(__dirname, ".."));
  require("./helpers/without-tutorial-island.cjs")();
  core = PM.getCoreApi();
  core.RegionManager.init();
  for (const [x, y] of [[3358, 9113], [3943, 5280], [3213, 3424], [3222, 3218]]) core.RegionManager.loadMapFiles(x, y, true);
  require("../plugins/skills/shootingstars/Noticeboard.ShootingStars").resetForTests();
  PM.emitServerStartup({});
});

const ticks = (n) => { for (let i = 0; i < n; i++) { tick++; World.process(); } };
const online = (name) => World.getPlayerByName(name);
const flush = () => GameConstants.PLAYER_PERSISTENCE.flush();
const loc = (x, y, z = 0) => new core.Location(x, y, z);
const LOBBY = () => Shared.loc(Shared.LOBBY_RETURN);

function channel() {
  const listeners = [];
  return {
    kind: "test", remoteAddress: "127.0.0.1", readyState: 1, connected: true,
    isOpen() { return this.readyState === 1; },
    send() { return true; },
    onData() {}, onError() {}, onClose(listener) { listeners.push(listener); },
    close() {
      if (this.readyState !== 1) return;
      this.readyState = 3;
      this.connected = false;
      for (const listener of listeners) listener(1006, "");
    },
    disconnect() { this.close(); },
  };
}

/** Enters the world on the saved character; the tick it does so is 0. */
function pendingLogin(name, { save = GameConstants.PLAYER_PERSISTENCE.load(name) ?? null, reconnect = false } = {}) {
  const connection = new ClientConnection(channel());
  connection.pending = {
    username: name, credentialName: name, isNewLoginAccount: !save, profile: "main",
    passwordHash: "x", save, loginTokens: null, reconnect,
  };
  tick = 0;
  return connection;
}

function login(name, options) {
  const connection = pendingLogin(name, options);
  connection.enterWorld(options?.phone ? 1 : 0, 0);
  connection.player.needsPlacement = false;
  return { name, connection, player: connection.player };
}

const LEAVE = {
  "lost connection": ({ player }) => player.getSession().getChannel().close(),
  "logout button": (client) => dispatch(client, { type: "logout" }),
  kick: ({ player }) => player.requestLogout(),
};
async function gone(client, way = "logout button") {
  await LEAVE[way](client);
  for (let i = 0; i < 40 && online(client.name) === client.player; i++) ticks(1);
  assert.notEqual(online(client.name), client.player, "out of the world");
  await flush();
}

/** Characters in the lobby, a party of them in the Path of Crondis with its challenge on. */
async function raiders(t, { size = 1, attempts = false, fight = true, crystal = false, mode = "Entry" } = {}) {
  const party = Array.from({ length: size }, () => {
    const client = login(`failer${next++}`);
    client.player.getSkillManager().setMaxLevels(core.Skill.HITPOINTS, 99, false).setCurrentLevel(core.Skill.HITPOINTS, 99, false);
    client.player.getSkillManager().setMaxLevels(core.Skill.ATTACK, 80, false).setCurrentLevel(core.Skill.ATTACK, 80, false);
    client.player.moveTo(LOBBY());
    return client;
  });
  t.after(async () => {
    for (const { name } of party) if (online(name)) { online(name).getForcedLogoutTimer().start(0); online(name).requestLogout(); }
    ticks(3);
  });
  await new Promise(setImmediate);
  for (const { player } of party) PM.emitCustomEvent("account:skip-onboarding", { player });
  ticks(1);
  const lobby = Parties.createParty(party[0].player);
  for (const { player } of party.slice(1)) lobby.addPlayer(player);
  if (attempts) lobby.settings.toggle("HARDCORE_RUN");
  for (const { key, category } of Invocations.definitions()) {
    if (lobby.settings.mode === mode) break;
    if (category !== "ATTEMPTS") lobby.settings.toggle(key);
  }
  const raid = Raid.begin(party[0].player);
  assert.equal(raid.settings.mode, mode);
  assert.equal(raid.permittedTeamDeaths, attempts ? 1 : -1);
  for (const { player } of party) raid.enterRoom(player, "CRONDIS_PUZZLE", { leaderOnly: false });
  ticks(5);
  if (fight) raid.room.start();
  for (const { player } of party) {
    if (fight) player.moveTo(Shared.loc(raid.room.def.challenge));
    player.getInventory().resetItems();
    player.getInventory().adds(WHIP, 1);
    player.getInventory().adds(NECTAR, 1);
    player.getInventory().adds(TAB, 5);
    if (crystal) player.getInventory().adds(Shared.escapeCrystalId(), 1);
    player.getSkillManager().setCurrentLevel(core.Skill.HITPOINTS, 40, false).setCurrentLevel(core.Skill.ATTACK, 95, false);
  }
  ticks(1);
  return { raid, party, client: party[0] };
}

/** Logged back in to the failure, `at` ticks into it. */
async function failing(t, at = 0, { way, ...options } = {}) {
  const { client } = await raiders(t);
  await gone(client, way);
  const back = login(client.name, options);
  await new Promise(setImmediate); // the welcome screen opens after the login itself
  ticks(at);
  return back;
}

const partsOf = ({ player }) => sent.get(player.getSession()) ?? [];
const plays = (client) => partsOf(client).some(([, part]) => part === "black");
const levels = ({ player }) => [core.Skill.HITPOINTS, core.Skill.ATTACK].map((skill) => player.getSkillManager().getCurrentLevel(skill));
const has = ({ player }, id) => player.getInventory().getAmount(id);
const dispatch = async (client, packet) => { await client.connection.dispatch([packet]); client.connection.processTurnPackets(); };
const walk = (client, x, y) => dispatch(client, { type: "move", worldX: x, worldY: y, modifierFlags: 0, run: false });

function released(player, where) {
  const Failure = require("../plugins/minigames/toa/LoginFailure.TombsOfAmascut");
  assert.equal(Failure.holds(player), false, where);
  assert.equal(player.getSession().isAreaMusicHeld(), false, where);
  assert.equal(Raid.tombsDeaths.has(player), false, where);
  const sender = player.getPacketSender();
  assert.equal(sender.getVarbit(12393), 0, where);
  assert.equal(sender.getVarbit(6719), 0, where);
  assert.equal([174, 481].includes(sender.getSubInterfaceAt(ATMOSPHERE)?.groupId), false, where);
}

/** Whatever happened: in the light, with nothing of the scene left on the screen or the player, and every item once. */
function settled(client, where, { whips = 1 } = {}) {
  const { player } = client;
  released(player, where);
  const parts = partsOf(client);
  const last = (...names) => parts.filter(([, part]) => names.includes(part)).at(-1)?.[1];
  const sender = player.getPacketSender();
  if (last("minimap dark")) assert.equal(last("minimap dark", "minimap lit"), "minimap lit", `${where}: the minimap`);
  if (last("black")) assert.equal(last("black", "fade in", "fade closed"), "fade closed", `${where}: the fade`);
  assert.equal(player.getAttribute("music:hold") ?? null, null, `${where}: the music`);
  assert.equal(player.getAttribute(Raid.ATTR_LOGOUT) ?? null, null, `${where}: the note`);
  assert.equal(player.getLocation().getZ(), 0, `${where}: the plane`);
  assert.equal(player.getPrivateArea(), null, `${where}: no instance`);
  assert.equal(player.getMovementQueue().isMovementBlocked(), false, `${where}: free to walk`);
  assert.equal(has(client, WHIP), whips, `${where}: the whip`);
  assert.equal(has(client, NECTAR), 0, `${where}: no raid supplies`);
  assert.deepEqual(core.ItemOnGroundManager.ownedBy(client.name).map((item) => item.getItem().getId()).filter((id) => id !== BONES), [], `${where}: the floor`);
  const inLobby = Shared.inLobby(player.getLocation());
  assert.equal(sender.getSubInterfaceAt(OVERLAY_HUD)?.groupId === 773, inLobby, `${where}: the lobby's overlay`);
}
async function walksFreely(client, where) {
  const from = client.player.getLocation().clone();
  await walk(client, from.getX(), from.getY() + 2);
  ticks(3);
  assert.ok(!client.player.getLocation().equals(from), `${where}: walks`);
}

const loginFaults = [
  "login hook", "serial", "hold", "schedule", "before bootstrap", "handshake", "interfaces",
  "tabs", "scripts", "inventory", "equipment", "skills", "energy", "before bootstrap-complete", "minimap", "HUD", "after black",
];
for (const at of [...loginFaults, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) {
  test(`the login scene releases input, music and its overlay after an exception at ${typeof at === "number" ? "tick " + at : at}`, async (t) => {
    const { PacketSender } = require("../dist/net/packet/PacketSender");
    const { client } = await raiders(t);
    await gone(client);
    const fault = new Error(`injected scene failure at ${at}`);
    let logged = 0;
    for (const level of ["error", "warn"]) {
      const report = console[level];
      t.mock.method(console, level, (...args) => {
        if (args.includes(fault)) logged++;
        else report(...args);
      });
    }
    const once = (object, key, matches = () => true, after = false) => {
      const original = object[key];
      const hook = t.mock.method(object, key, function (...args) {
        if (!matches(...args)) return original.apply(this, args);
        hook.mock.restore();
        if (after) original.apply(this, args);
        throw fault;
      });
    };
    const duringBootstrap = () => new Error().stack.includes("sendPlayerBootstrap");
    switch (at) {
      case "login hook": once(Raid.tombsDeaths, "delete", () => new Error().stack.includes("loggedIn")); break;
      case "serial": once(core.Player.prototype, "getTeleportSerial", () => new Error().stack.includes("LoginFailure.TombsOfAmascut")); break;
      case "hold": once(PlayerSession.prototype, "holdAreaMusic"); break;
      case "schedule": once(Shared, "repeat", () => new Error().stack.includes("LoginFailure.TombsOfAmascut")); break;
      case "before bootstrap": once(ClientConnection.prototype, "sendPlayerBootstrap"); break;
      case "handshake": once(ClientConnection.prototype, "getPlayerAppearance", duringBootstrap); break;
      case "interfaces": once(PacketSender.prototype, "forgetClosedSubInterfaces", duringBootstrap); break;
      case "tabs": once(PacketSender.prototype, "sendTabInterface", duringBootstrap); break;
      case "scripts": once(PacketSender.prototype, "sendInterfaceScript", id => id === 828 && duringBootstrap()); break;
      case "inventory": once(PacketSender.prototype, "sendItemContainer", (_, id) => id === 3214 && duringBootstrap()); break;
      case "equipment": once(PacketSender.prototype, "sendItemContainer", (_, id) => id === core.Equipment.INVENTORY_INTERFACE_ID && duringBootstrap()); break;
      case "skills": once(PacketSender.prototype, "sendSkillsSnapshot", duringBootstrap); break;
      case "energy": once(PacketSender.prototype, "sendRunEnergy", duringBootstrap); break;
      case "before bootstrap-complete": once(PM, "emitCustomEvent", name => name === "player:bootstrap-complete"); break;
      case "minimap": once(PacketSender.prototype, "sendVarbit", (id, value) => id === 6719 && value === 2, true); break;
      case "HUD": once(PacketSender.prototype, "mountSubInterface", (uid, group) => uid === ATMOSPHERE && group === 481, true); break;
      case "after black": once(PacketSender.prototype, "mountSubInterface", (uid, group) => uid === ATMOSPHERE && group === 174, true); break;
    }
    if (at === 0) once(PacketSender.prototype, "mountSubInterface", (uid, group) => uid === ATMOSPHERE && group === 174);
    const connection = pendingLogin(client.name);
    connection.inject([{ type: "handshake", name: client.name, clientType: 0, capabilities: 0 }]);
    await connection.input;
    if (typeof at === "number") connection.player.needsPlacement = false;
    await new Promise(setImmediate);
    const { player } = connection;
    const back = { name: client.name, player, connection };
    const sender = player.getPacketSender();
    if (typeof at === "string") ticks(1);
    if (at > 0) {
      ticks(at - 1);
      if (at === 3) once(sender, "sendJingle", id => id === 90);
      else if (at === 6) once(sender, "sendVarbit", id => id === 14323);
      else if (at === 7) once(sender, "mountSubInterface", (uid, group) => uid === ATMOSPHERE && group === 174);
      // The scene has ended at 9. A failing task on the next turn cannot reactivate it.
      else if (at === 10) Shared.later({}, 1, () => { throw fault; });
      else if (at === 9) once(sender, "closeSubInterfaceMount", mount => mount.groupId === 174);
      else once(player, "getForceMovement", () => new Error().stack.includes("LoginFailure.TombsOfAmascut"));
      ticks(1);
    }
    assert.equal(logged, 1, "the engine saw the original exception");
    released(player, String(at));
    assert.equal(sender.getSubInterfaceAt(ATMOSPHERE), undefined);
    assert.equal(sender.getVarbit(6719), 0);
    await walksFreely(back, "immediately after the failure");
    ticks(27);
    released(player, "after 30 ticks");
    assert.equal(player.getSession().getCurrentMusicTrack(), 734);
    assert.equal(sender.getSubInterfaceAt(ATMOSPHERE), undefined);
  });
}

test("a forced handoff leaves Ket-Rak in silence until its arena music starts", async (t) => {
  const Challenge = require("../plugins/minigames/tzhaarketrak/Challenge.TzHaarKetRak");
  for (const at of [0, 3, 5, 6]) {
    const back = await failing(t, at);
    const { player } = back;
    player.setAudioSettings({ [core.Music.MODE_VARP]: core.Music.SHUFFLE_MODE });
    player.moveTo(loc(2495, 5116));
    const challenge = Challenge.start(player, 1);
    assert.ok(challenge);
    for (let turn = 0; turn < 17; turn++) {
      assert.equal(Challenge.challengeOf(player), challenge);
      assert.equal(challenge.silent, true);
      assert.equal(player.getAttribute(PlayerSession.MUSIC_HOLD_ATTRIBUTE), true, `t${at}, turn ${turn}`);
      ticks(1);
    }
    assert.equal(challenge.silent, false);
    assert.equal(player.getAttribute(PlayerSession.MUSIC_HOLD_ATTRIBUTE), false);
    assert.ok(plays(back), "the challenge took over a playing failure");
  }
});

test("another scene releasing its hold cannot start the lobby song early", async (t) => {
  const Common = require("../plugins/minigames/tzhaarketrak/Common.TzHaarKetRak");
  const back = await failing(t, 2);
  Common.holdMusic(back.player, false);
  ticks(7);
  assert.deepEqual(partsOf(back), EXPECTED);
});

test("the login after a solo logout in a challenge plays the failure tick by tick (231/00390 ticks 0-9)", async (t) => {
  for (const options of [{}, { phone: true }]) {
    const back = await failing(t, 0, options);
    assert.deepEqual(levels(back), [40, 95], "as they left");
    const at = [];
    for (let i = 0; i <= 12; i++) {
      at.push(levels(back).join());
      ticks(1);
    }
    assert.deepEqual(partsOf(back), EXPECTED, JSON.stringify(options));
    assert.deepEqual([at[5], at[6]], ["40,95", "99,80"], "every level at its base with the move");
    assert.ok(back.player.getLocation().equals(LOBBY()));
    settled(back, "button");
    await walksFreely(back, "button");
  }
});

test("a click on the world does nothing until the move to the lobby, and walks after it", async (t) => {
  for (let at = 0; at <= 10; at++) {
    const back = await failing(t, at);
    await walk(back, 3358, 9115);
    ticks(1);
    const moved = !back.player.getLocation().equals(LOBBY());
    assert.equal(moved, at >= 6, `tick ${at}`);
    ticks(12);
    settled(back, `tick ${at}`);
  }
});

const VARROCK = () => loc(3213, 3424);
/** What can take a player away, or cut into the scene, and where they are afterwards (null: the lobby). */
const EXITS = {
  "a spell": async (client) => {
    const { player } = client;
    player.getSkillManager().setMaxLevels(core.Skill.MAGIC, 99, false).setCurrentLevel(core.Skill.MAGIC, 99, false);
    const { LAW_RUNE, AIR_RUNE, FIRE_RUNE } = core.ItemIdentifiers;
    for (const [id, count] of [[LAW_RUNE, 1], [AIR_RUNE, 3], [FIRE_RUNE, 1]]) player.getInventory().adds(id, count);
    const { widgetId } = core.CacheDefinitions.getSpellByName("Varrock Teleport");
    await dispatch(client, { type: "widget_action", widgetId, groupId: widgetId >>> 16, childId: widgetId & 65535, slot: -1, buttonNum: 1 });
    return "varrock";
  },
  "a teleport tablet": async (client) => {
    const slot = client.player.getInventory().getSlotForItemId(TAB);
    await dispatch(client, { type: "inventory_action", itemId: TAB, slot, widgetId: 3214, option: "Break" });
    return "varrock";
  },
  "a move by something else": ({ player }) => { player.moveTo(VARROCK()); return VARROCK(); },
  "a move without a teleport serial change": ({ player }) => { player.setLocation(loc(3359, 9113)); return loc(3359, 9113); },
  "a move to the same tile": ({ player }) => { player.moveTo(player.getLocation().clone()); return null; },
  "a forced move": ({ player }) => {
    const from = player.getLocation().clone();
    player.setForceMovement(new ForceMovement(from, loc(0, 2), 30, 60, 0, -1));
    core.TaskManager.submit(new (class extends core.Task {
      constructor() { super(2, player, false); }
      execute() { this.stop(); player.setForceMovement(null); player.moveTo(loc(from.getX(), from.getY() + 2)); }
    })());
    return loc(from.getX(), from.getY() + 2);
  },
  "every task of the player's cancelled": ({ player }) => { core.TaskManager.cancelTasks(player); return null; },
  "a bank opened over it": ({ player }) => { player.getBank(player.getCurrentBankTab()).open(); return null; },
  "a talk": ({ player }) => { Shared.statement(player, "Something else."); return null; },
};
for (const [exit, leave] of Object.entries(EXITS)) {
  test(`${exit} at every tick of the failure leaves nothing of it behind`, async (t) => {
    for (let at = 0; at <= 10; at++) {
      const back = await failing(t, at);
      const to = await leave(back);
      ticks(16);
      const where = `${exit}, tick ${at}`;
      const here = back.player.getLocation();
      if (to === "varrock") {
        assert.ok(Math.abs(here.getX() - 3213) <= 2 && Math.abs(here.getY() - 3424) <= 2, where);
        assert.equal(has(back, TAB), exit === "a spell" ? 5 : 4);
        const { LAW_RUNE, AIR_RUNE, FIRE_RUNE } = core.ItemIdentifiers;
        for (const id of [LAW_RUNE, AIR_RUNE, FIRE_RUNE]) assert.equal(has(back, id), 0);
      } else assert.ok(here.equals(to ?? LOBBY()), `${where}: ${here}`);
      if (exit === "a bank opened over it") {
        assert.ok(back.player.getPacketSender().isSubInterfaceOpen(12), `${where}: the bank stays open`);
        assert.equal(back.player.getPacketSender().getVarbit(12393), 1, `${where}: the bank's own busy stands`);
        back.player.getPacketSender().sendInterfaceRemoval();
      }
      settled(back, where);
      if (to === "varrock" || exit === "a forced move") assert.ok(back.player.getSession().getCurrentMusicTrack() > 0, where);
      if (exit === "a talk") assert.equal(back.player.getPacketSender().getChatboxGroupId(), 229, `${where}: the talk stays open`);
      assert.deepEqual(levels(back), [99, 80], `${where}: levels`);
      back.player.getPacketSender().sendInterfaceRemoval();
      await walksFreely(back, where);
    }
  });
}

const SWORD = 11802;

function die(player) {
  player.setHitpoints(0);
  player.appendDeath();
}

for (const first of ["move", "death"]) {
  test(`same tick, ${first} first: only a killing blow on the undisturbed tile can keep the extra swords`, async (t) => {
    for (let at = 0; at <= 10; at++) {
      const back = await failing(t, at);
      const { player } = back;
      player.getInventory().adds(SWORD, 5);
      if (first === "death") die(player);
      player.moveTo(VARROCK());
      if (first === "move") die(player);
      ticks(16);
      const kept = first === "death" && at < 6;
      assert.equal(has(back, SWORD), kept ? 5 : 3, `tick ${at}`);
      assert.equal(has(back, WHIP), kept ? 1 : 0);
      assert.equal(has(back, TAB), kept ? 5 : 0);
      assert.equal(Shared.inLobby(player.getLocation()), kept);
      assert.equal(Raid.tombsDeaths.has(player), false);
      assert.equal(player.getAttribute("music:hold") ?? null, null);
    }
  });
}

for (const exit of ["a spell", "a teleport tablet", "a forced move", "a move without a teleport serial change", "a move to the same tile"]) {
  test(`${exit} before the killing blow on the same tick ends item protection`, async (t) => {
    for (let at = 0; at <= 10; at++) {
      const back = await failing(t, at);
      const { player } = back;
      player.getInventory().adds(SWORD, 5);
      await EXITS[exit](back);
      if (exit === "a spell" || exit === "a teleport tablet") assert.ok(player.isTeleportingReturn());
      die(player);
      ticks(16);
      assert.equal(has(back, SWORD), 3, `tick ${at}`);
      assert.equal(has(back, WHIP), 0);
      assert.equal(Shared.inLobby(player.getLocation()), false);
      assert.equal(Raid.tombsDeaths.has(player), false);
    }
  });
}

test("a displaced player can walk before the next scene tick", async (t) => {
  for (let at = 0; at <= 10; at++) {
    const back = await failing(t, at);
    back.player.setLocation(loc(3359, 9113));
    await walksFreely(back, `tick ${at}`);
    ticks(10);
    settled(back, `tick ${at}`);
  }
});

test("a real death at every tick: the raid's before the move, with every item kept, and never a player left in the dark", async (t) => {
  for (let at = 0; at <= 10; at++) {
    const back = await failing(t, at);
    const { player } = back;
    player.getInventory().adds(SWORD, 5);
    die(player);
    ticks(16);
    assert.equal(has(back, SWORD), at < 6 ? 5 : 3);
    released(player, "respawn");
    assert.ok(player.getSession().getCurrentMusicTrack() > 0);
    await walksFreely(back, "respawn");
    assert.ok(player.getHitpoints() > 0, `tick ${at}: up again`);
    if (at < 6) {
      settled(back, `tick ${at}`);
      assert.ok(Shared.inLobby(player.getLocation()));
    } else {
      // In the lobby already: a death as any other there. What it does with the items isn't this scene's.
      assert.equal(player.getAttribute("music:hold") ?? null, null);
      assert.equal(partsOf(back).filter(([, part]) => part.startsWith("minimap")).at(-1)[1], "minimap lit");
      assert.equal(player.getPacketSender().getSubInterfaceAt(ATMOSPHERE) ?? null, null);
    }
    assert.equal(Raid.tombsDeaths.has(player), false);
  }
});

for (const way of Object.keys(LEAVE)) {
  test(`${way} at every tick, and an ordinary login after it`, async (t) => {
    for (let at = 0; at <= 10; at++) {
      const back = await failing(t, at);
      await gone(back, way);
      released(back.player, way);
      const again = login(back.name);
      await new Promise(setImmediate);
      ticks(12);
      const where = `${way}, tick ${at}`;
      assert.equal(plays(again), false, `${where}: once only`);
      assert.ok(partsOf(again).some(([, part]) => part === "welcome screen"), `${where}: the welcome screen`);
      assert.ok(again.player.getLocation().equals(LOBBY()), where);
      assert.deepEqual(levels(again), [99, 80], `${where}: settled`);
      settled(again, where);
      assert.equal(again.player.getSession().getCurrentMusicTrack(), 734);
      await walksFreely(again, where);
    }
  });
}

function savedItems(name) {
  const items = GameConstants.PLAYER_PERSISTENCE.load(name).getInventory();
  return [WHIP, TAB, NECTAR].map((id) => items.reduce((sum, item) => sum + (item?.getId() === id ? item.getAmount() : 0), 0));
}

test("a second login is refused at every tick and the first saves its items for a fresh login", async (t) => {
  for (let at = 0; at <= 10; at++) {
    const back = await failing(t, at);
    const replies = [];
    const second = new ClientConnection({ ...channel(), send(frame) { replies.push(frame); return true; } });
    await second.dispatch([{ type: "login", username: back.name, password: "password", revision: CachePipeline.getActive().revision, flags: 0 }]);
    assert.ok(replies.some((frame) => frame.equals(P.encodeLoginResponse(false, 5, "Your account is already logged in."))));
    assert.equal(online(back.name), back.player);
    await gone(back);
    released(back.player, "displaced session");
    assert.deepEqual(savedItems(back.name), [1, 5, 0]);
    const again = login(back.name);
    await new Promise(setImmediate);
    ticks(12);
    assert.equal(plays(again), false);
    assert.equal(has(again, TAB), 5);
    settled(again, "fresh login");
    assert.equal(again.player.getSession().getCurrentMusicTrack(), 734);
    await walksFreely(again, "fresh login");
  }
});

test("forced World queue replacement releases the scene and saves the displaced player's inventory", async (t) => {
  for (let at = 0; at <= 10; at++) {
    const back = await failing(t, at);
    const twin = new core.Player(new PlayerSession(channel()), LOBBY());
    twin.getSession().setPlayer(twin);
    twin.setUsername(back.name);
    World.getAddPlayerQueue().push(twin);
    ticks(3);
    assert.notEqual(online(back.name), back.player, `tick ${at}: the first is out`);
    assert.equal(back.player.getAttribute("music:hold") ?? null, null);
    await flush();
    released(back.player, "displaced session");
    assert.deepEqual(savedItems(back.name), [1, 5, 0]);
    twin.requestLogout();
    ticks(3);
  }
});

test("a save made at any tick and loaded after a crash puts the player in the lobby with everything", async (t) => {
  for (let at = 0; at <= 10; at++) {
    const back = await failing(t, at);
    assert.equal(World.savePlayers("shutdown").failed, 0);
    await flush();
    const save = GameConstants.PLAYER_PERSISTENCE.load(back.name);
    assert.deepEqual(savedItems(back.name), [1, 5, 0]);
    await gone(back);
    const again = login(back.name, { save });
    await new Promise(setImmediate);
    ticks(12);
    assert.equal(plays(again), false);
    assert.ok(again.player.getLocation().equals(LOBBY()), `tick ${at}`);
    assert.deepEqual(levels(again), at < 6 ? [40, 95] : [99, 80]);
    assert.equal(has(again, TAB), 5);
    settled(again, `tick ${at}`);
  }
});

test("what a login gives back to a full inventory falls in the lobby, where its owner can take it", async (t) => {
  const { client } = await raiders(t);
  await gone(client);
  const save = GameConstants.PLAYER_PERSISTENCE.load(client.name);
  save.attributes["inventory:window-items"] = [{ id: WHIP, amount: 1, meta: null }];
  const back = login(client.name, { save });
  back.player.getInventory().adds(FILLER, back.player.getInventory().getFreeSlots());
  ticks(12);
  const [dropped, ...more] = core.ItemOnGroundManager.ownedBy(back.name);
  assert.deepEqual([dropped.getItem().getId(), more.length, has(back, WHIP)], [WHIP, 0, 1]);
  assert.ok(dropped.getPosition().equals(LOBBY()));
  core.ItemOnGroundManager.deregister(dropped);
});

test("an escape crystal in the lobby's dark does nothing and is kept", async (t) => {
  for (let at = 0; at <= 10; at++) {
    const back = await failing(t, at);
    const crystal = Shared.escapeCrystalId();
    back.player.getInventory().adds(crystal, 1);
    await dispatch(back, { type: "inventory_action", itemId: crystal, slot: back.player.getInventory().getSlotForItemId(crystal), widgetId: 3214, option: "Teleport" });
    ticks(14);
    assert.equal(has(back, crystal), 1, `tick ${at}`);
    assert.ok(back.player.getLocation().equals(LOBBY()));
    settled(back, `tick ${at}`);
  }
});

/** The logins that stay as they are: straight to the lobby (or the party), with no scene. */
for (const [what, options, way] of [
  ["lost connection", {}, "lost connection"],
  ["Normal", { mode: "Normal" }],
  ["Expert", { mode: "Expert" }],
  ["outside a challenge", { fight: false }],
  ["with a death invocation", { attempts: true }],
  ["with an escape crystal", { crystal: true }],
  ["taken out by the server", {}, "kick"],
]) {
  test(`${what}: no failure scene, in the lobby at once`, async (t) => {
    const { client } = await raiders(t, options);
    await gone(client, way);
    const back = login(client.name);
    await new Promise(setImmediate);
    ticks(1);
    assert.ok(back.player.getLocation().equals(LOBBY()));
    ticks(11);
    assert.equal(plays(back), false);
    assert.ok(partsOf(back).some(([, part]) => part === "welcome screen"));
    assert.ok(!partsOf(back).some(([, part]) => ["jingle", "failure line"].includes(part)));
    if (["lost connection", "Normal", "Expert"].includes(what)) assert.deepEqual(levels(back), [40, 95]);
    settled(back, what);
  });
}

test("with the party still inside the login rejoins it; with the party gone it is straight to the lobby", async (t) => {
  const { raid, party: [first, second] } = await raiders(t, { size: 2 });
  await gone(second);
  const back = login(second.name);
  ticks(12);
  assert.ok(raid.players.includes(back.player), "back with the party");
  assert.equal(plays(back), false);
  await gone(back);
  await gone(first);
  for (const { name } of [first, second]) {
    const late = login(name);
    ticks(12);
    assert.equal(plays(late), false);
    assert.ok(late.player.getLocation().equals(LOBBY()));
    settled(late, name);
  }
});

test("someone else in the lobby sees and hears nothing of it, and a second player's failure is their own", async (t) => {
  const [one, two] = [await failing(t, 4), await failing(t, 0)];
  tick = 0;
  ticks(12);
  for (const client of [one, two]) {
    settled(client, client.name);
    assert.equal(partsOf(client).filter(([, part]) => part === "jingle").length, 1);
  }
  const { party: [bystander] } = await raiders(t, { fight: false });
  await gone(bystander);
  const watching = login(bystander.name);
  await failing(t, 12);
  assert.ok(!partsOf(watching).some(([, part]) => ["jingle", "black", "failure line"].includes(part)));
});

test("a login somewhere else than the lobby, or after a restart, has no scene", async (t) => {
  const { client } = await raiders(t);
  await gone(client);
  const save = GameConstants.PLAYER_PERSISTENCE.load(client.name);
  save.setPosition(VARROCK());
  const away = login(client.name, { save });
  ticks(12);
  assert.equal(plays(away), false);
  assert.ok(away.player.getLocation().equals(VARROCK()));
  const other = await raiders(t);
  await gone(other.client);
  Raid.failedAlone?.clear(); // what a restart leaves of it
  const back = login(other.client.name);
  await new Promise(setImmediate);
  ticks(12);
  assert.equal(plays(back), false);
  assert.ok(partsOf(back).some(([, part]) => part === "welcome screen"));
  assert.deepEqual(levels(back), [40, 95]);
  settled(back, "after a restart");
});
