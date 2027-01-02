// From server after yarn build: node --test tests/misthalin-mystery-fuse.test.cjs
// The fuse in Misthalin Manor from the click to the blown wall, by every way out of its room. Real client messages, the
// real engine, logout, server stop, SQLite saves and logins, with every plugin loaded.
process.env.DISABLE_PLAYER_BOTS = "1";
process.env.NODE_ENV = "test";
require("./helpers/isolated-plugin-runtime.cjs")("misthalin-fuse");
if (process.platform === "win32") process.env.TSPS_WORLD_ADMIN_SOCKET = `\\\\.\\pipe\\misthalin-fuse-${process.pid}`;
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

const FADE_UID = (161 << 16) | 1, FADE = 174, BUSY = 12393, BLAST = 1487;
const PACK = 149 << 16;
const CANDLES_LIT = 55, FUSE_LIT = 60, WALL_BLOWN = 65;
const BARREL = [1647, 4829], RUBY_DOOR = [1641, 4828], NORTH_DOOR = [1643, 4832], FIREPLACE_ROOM = [1643, 4834];
const SHORE = [3240, 3142], LANDING = [1637, 4802];
let core, engine, quest, exit, I, next = 0;
const saves = () => GameConstants.PLAYER_PERSISTENCE;

before(async () => {
  await CachePipeline.initialize(path.resolve(__dirname, ".."));
  require("./helpers/without-tutorial-island.cjs")();
  new NpcDefinitionLoader().load();
  core = PM.getCoreApi();
  I = core.ItemIdentifiers;
  core.ObjectDefinition.init();
  core.RegionManager.init();
  PM.emitServerStartup({});
  for (const [x, y] of [[1600, 4800], [1600, 4864], SHORE]) core.RegionManager.loadMapFiles(x, y, true);
  engine = new GameEngine();
  engine.scheduleNextRun = () => {}; // ticks are driven by hand
  quest = QuestRuntime.getRegisteredQuests().find((entry) => entry.key === "misthalin_mystery");
});
beforeEach((t) => {
  // The process lives on after a stop, so the world keeps its objects and NPCs.
  exit = t.mock.method(process, "exit", () => {});
  t.mock.method(core.ObjectManager, "removePluginObjects", () => 0);
  t.mock.method(PM, "removeUnownedPluginNpcs", () => 0);
});
afterEach(async () => {
  goOn();
  for (const player of [...World.getPlayers()]) if (player) await gone(player, () => player.getSession().getChannel().close());
  await saves().flush();
});

const ticks = async (n) => { for (let i = 0; i < n; i++) await engine.run(); };
function goOn() { Server.shuttingDown = false; saves().resumeSaves(); }
async function gone(player, leave) {
  await leave();
  for (let i = 0; i < 200 && player.isRegistered(); i++) await engine.run();
  assert.equal(player.isRegistered(), false);
}

/** A client, with what it is sent of the blast: the fades, the shake and the sound. */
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
  const { player } = connection, sender = player.getPacketSender(), f = { name, connection, player, sender, sent: [], shaking: false };
  const watch = (method, see) => {
    const send = sender[method].bind(sender);
    sender[method] = (...args) => { see(...args); return send(...args); };
  };
  watch("sendSubInterface", (uid, group, type, options) => { if (uid === FADE_UID && group === FADE) f.sent.push(options.postScripts[0].args[1] === 255 ? "black" : "clear"); });
  watch("closeSubInterface", (uid) => { if (uid === FADE_UID) f.sent.push("closed"); });
  watch("sendSoundEffect", (id) => { if (id === BLAST) f.sent.push("blast"); });
  watch("sendCameraShake", (slot, random) => { f.shaking = random > 0; f.sent.push(f.shaking ? "shake" : "still"); });
  return f;
}
const send = (f, ...messages) => f.connection.dispatch(messages);
async function login(name) {
  await saves().flush();
  const f = connect(name, saves().load(name));
  await ticks(2);
  return f;
}

/** A player at `stage` who logged in on `at`, as anyone who comes back to the manor does. */
async function inManor(stage = FUSE_LIT, at = RUBY_DOOR) {
  const first = connect(`mmfuse${next++}`, null), { name, player, sender } = first;
  PM.emitCustomEvent("account:skip-onboarding", { player });
  await ticks(1);
  sender.sendInterfaceRemoval();
  player.getInventory().resetItems();
  for (const [id, amount] of [[I.TINDERBOX, 1], [I.VARROCK_TELEPORT, 5], [I.AIR_RUNE, 50], [I.FIRE_RUNE, 50], [I.LAW_RUNE, 50]]) player.getInventory().adds(id, amount);
  player.getSkillManager().setMaxLevels(core.Skill.MAGIC, 99, false).setCurrentLevel(core.Skill.MAGIC, 99, false);
  quest.setStage(player, stage);
  player.moveTo(new core.Location(...at, 0));
  await ticks(1);
  await gone(player, () => send(first, { type: "logout" }));
  return login(name);
}

const at = ({ player }) => [player.getLocation().getX(), player.getLocation().getY()];
const stage = ({ player }) => quest.getStage(player);
const loc = (id, [x, y]) => ({ type: "object_option", id, x, y, clickType: 1 });
const rubyDoor = () => loc(core.ObjectIdentifiers.DOOR_558, [1640, 4828]);
const northDoor = () => loc(11470, NORTH_DOOR);
const walk = ([worldX, worldY]) => ({ type: "move", worldX, worldY, modifierFlags: 0, run: false });
const item = ({ player }, itemId) => ({ itemId, slot: player.getInventory().getSlotForItemId(itemId), widgetId: PACK });
const tablet = (f) => ({ type: "inventory_action", ...item(f, I.VARROCK_TELEPORT), option: "Break" });
const spell = () => { const { widgetId } = core.CacheDefinitions.getSpellByName("Varrock Teleport"); return { type: "widget_action", widgetId, groupId: widgetId >>> 16, childId: widgetId & 0xffff, buttonNum: 1 }; };

/** Nothing of the blast is left on the player: free, no black, no busy, no shake. */
function assertFree(f, what) {
  const { player, sender } = f;
  assert.deepEqual({ held: player.getMovementQueue().isMovementBlocked(), untargetable: player.isUntargetable(), busy: sender.getVarbit(BUSY), black: sender.getSubInterfaceAt(FADE_UID)?.groupId, shaking: f.shaking },
    { held: false, untargetable: false, busy: 0, black: undefined, shaking: false }, what);
}
/** Ticks until `done`, which may not take more than `limit`. */
async function until(done, what, limit = 20) {
  for (let i = 0; i <= limit; i++) { if (done()) return i; await ticks(1); }
  assert.fail(`${what}: not within ${limit} ticks`);
}
/** What each of the next `n` ticks sends of the blast. */
async function perTick(f, n) {
  const seen = [];
  for (let i = 0; i < n; i++) { f.sent.length = 0; await ticks(1); seen.push(`${f.sent.join("+") || "-"}@${stage(f)}/${f.sender.getVarbit(BUSY)}`); }
  return seen;
}
// rsprox.com 010163dc49cc4ea598fddb9a6f7a612f (revision 243, world 514): out at 11198, black 11199, busy and shake 11200,
// stage, blast and clear 11202, busy and shake off 11203, overlay closed 11204. Six more runs have the same ticks.
const BLAST_TICKS = ["black@60/0", "shake@60/1", "-@60/1", "blast+clear@65/1", "still@65/0", "closed@65/0"];
const blown = (f) => stage(f) === WALL_BLOWN;
/** It has gone off once, and nothing is left of it. */
async function assertBlownOnce(f, what, limit = 12) {
  await until(() => blown(f), what, limit);
  await ticks(4);
  assert.equal(f.sent.filter((entry) => entry === "blast").length, 1, what);
  assertFree(f, what);
}

test("the fuse is lit, and the room is safe for as long as the player stays in it", async () => {
  const f = await inManor(CANDLES_LIT, BARREL);
  await send(f, { type: "item_on_object", objectId: 29651, x: 1647, y: 4830, ...item(f, I.TINDERBOX) });
  await until(() => stage(f) === FUSE_LIT, "the fuse is lit", 5);
  // 3dbbd0ed20244e8bbb768da411822849 stays from 2690 to 2718, and walks inside the room.
  for (const tile of [[1642, 4827], [1646, 4831], NORTH_DOOR, RUBY_DOOR]) { await send(f, walk(tile)); await ticks(12); assert.deepEqual(at(f), tile); }
  assert.deepEqual([stage(f), f.sent], [FUSE_LIT, []]);
  assertFree(f);
});

test("out by the ruby door, the wall blows on the recorded ticks", async () => {
  const f = await inManor();
  await send(f, rubyDoor());
  await until(() => at(f)[0] === 1640, "through the door");
  assert.deepEqual(await perTick(f, 6), BLAST_TICKS);
  assertFree(f);
});

test("out by the north door, the wall blows on the same ticks and not on a later way out", async () => {
  const f = await inManor(FUSE_LIT, [1643, 4830]);
  await send(f, northDoor());
  await ticks(3);
  assert.deepEqual([stage(f), at(f), f.sent], [FUSE_LIT, NORTH_DOOR, []], "still in the room, with the door open");
  await send(f, walk(FIREPLACE_ROOM));
  await until(() => at(f)[1] > 4832, "through the door");
  assert.deepEqual(await perTick(f, 6), BLAST_TICKS);
  assertFree(f);
  await send(f, walk(RUBY_DOOR));
  await until(() => at(f)[1] === 4828, "back in the room");
  f.sent.length = 0;
  await send(f, rubyDoor());
  await until(() => at(f)[0] === 1640, "through the ruby door");
  await ticks(8);
  assert.deepEqual([stage(f), f.sent], [WALL_BLOWN, []], "once only");
});

test("a save made north of the room with the fuse lit blows the wall at login", async () => {
  await assertBlownOnce(await inManor(FUSE_LIT, FIREPLACE_ROOM), "in the fireplace room");
});

test("a crossing that is broken off: no blast inside the room, one outside it", async () => {
  for (let n = 0; n <= 6; n++) {
    const f = await inManor(FUSE_LIT, [1645, 4828]);
    await send(f, rubyDoor());
    await ticks(n);
    await send(f, walk([1646, 4828]), rubyDoor(), walk([1646, 4828]));
    await ticks(14);
    if (at(f)[0] > 1640) {
      assert.deepEqual([stage(f), f.sent], [FUSE_LIT, []], `turned back after ${n}`);
      await send(f, rubyDoor());
    }
    await assertBlownOnce(f, `turned back after ${n}`);
  }
});

const DOORS = { "the ruby door": [RUBY_DOOR, async (f) => send(f, rubyDoor())], "the north door": [[1643, 4831], async (f) => { await send(f, northDoor()); await ticks(2); await send(f, walk(FIREPLACE_ROOM)); }] };
for (const [door, [start, leave]] of Object.entries(DOORS)) {
  test(`out by ${door}, and a logout, a lost connection or a stop at each tick: the login has the blast, once`, async () => {
    const ends = {
      logout: (f) => gone(f.player, () => send(f, { type: "logout" })),
      "lost connection": (f) => gone(f.player, () => f.player.getSession().getChannel().close()),
      stop: async (f) => {
        const before = exit.mock.callCount();
        await Server.gracefulShutdown("test");
        assert.equal(exit.mock.callCount(), before + 1);
        const save = saves().load(f.name);
        goOn();
        await gone(f.player, () => f.player.getSession().getChannel().close());
        f.save = save;
      },
    };
    for (const [end, play] of Object.entries(ends)) for (let n = 0; n <= 8; n++) {
      const f = await inManor(FUSE_LIT, start), what = `${end} after ${n}`;
      await leave(f);
      await ticks(n);
      const was = stage(f);
      await play(f);
      let back;
      if (f.save) { back = connect(f.name, f.save); await ticks(2); } else back = await login(f.name);
      assert.ok(stage(back) >= was, what);
      if (stage(back) === FUSE_LIT && !back.sent.length) {
        await ticks(6);
        assert.deepEqual([stage(back), back.sent], [FUSE_LIT, []], `${what}: still in the room`);
        await send(back, rubyDoor());
      }
      if (back.sent.length || stage(back) === FUSE_LIT) await assertBlownOnce(back, what, 20);
      assertFree(back, what);
    }
  });

  test(`out by ${door}, and a stop that is called off at each tick: the blast goes on`, async (t) => {
    for (let n = 0; n <= 8; n++) {
      const f = await inManor(FUSE_LIT, start), reasons = [];
      await leave(f);
      await ticks(n);
      const log = t.mock.method(console, "error", () => {});
      await Server.gracefulShutdown("test", "exit", { afterPersist() { throw new Error("called off"); }, onCancelled: (reason) => reasons.push(reason) });
      log.mock.restore();
      assert.deepEqual([reasons, exit.mock.callCount(), Server.isShuttingDown()], [["called off"], 0, false]);
      await assertBlownOnce(f, `called off after ${n}`, 20);
    }
  });
}

for (const [how, cast] of [["a tablet", tablet], ["a spell", spell]]) test(`${how} at each tick of the way out leaves nothing of the blast on the player`, async () => {
  let interrupted = 0;
  for (let n = 0; n <= 12; n++) {
    const f = await inManor(), what = `${how} after ${n}`;
    await send(f, rubyDoor());
    await ticks(n);
    await send(f, cast(f));
    await ticks(14);
    assertFree(f, what);
    if (stage(f) === FUSE_LIT) interrupted++;
  }
  assert.ok(interrupted > 0, "one of them left with the fuse still burning");
});

test("a death at each tick of the way out leaves nothing of the blast on the player", async () => {
  for (let n = 0; n <= 8; n++) {
    const f = await inManor();
    await send(f, rubyDoor());
    await ticks(n);
    f.player.setHitpoints(0);
    await until(() => at(f)[0] > 3000, "respawned", 20);
    await ticks(4);
    assertFree(f, `death after ${n}`);
  }
});

/** With the fuse lit, out by a teleport and back to the island: arrived, with the boat's black still up. */
async function rowedBack() {
  const f = await inManor(FUSE_LIT, BARREL);
  await send(f, tablet(f));
  await until(() => at(f)[0] > 3000, "teleported");
  await ticks(2);
  assert.equal(stage(f), FUSE_LIT);
  f.player.moveTo(new core.Location(...SHORE, 0));
  await ticks(1);
  f.sent.length = 0;
  await send(f, loc(core.ObjectIdentifiers.ROWBOAT_9, [3238, 3139]));
  await until(() => at(f)[1] === LANDING[1], "landed");
  return f;
}

test("back by the rowboat with the fuse lit: the trip ends, then the blast plays whole", async () => {
  const f = await rowedBack();
  assert.deepEqual(f.sent, ["black"], "the boat's own fade only");
  await until(() => f.sent.at(-1) === "black" && f.sent.length > 1, "the blast begins", 6);
  assert.deepEqual(f.sent, ["black", "clear", "black"]);
  assert.deepEqual(await perTick(f, 5), BLAST_TICKS.slice(1));
  assertFree(f);
});

test("the rowboat clicked again at each tick after landing: no shake and no hold go along", async () => {
  const left = [];
  for (let n = 0; n <= 10; n++) {
    const f = await rowedBack(), what = `boat after ${n}`;
    await ticks(n);
    await send(f, loc(core.ObjectIdentifiers.ROWBOAT_10, [1638, 4800]));
    await ticks(14);
    assertFree(f, what);
    if (at(f)[0] > 3000) left.push([n, stage(f)]);
    else assert.equal(stage(f), WALL_BLOWN, what);
    // Aboard before the blast began: it waits for the next landing.
    if (stage(f) === FUSE_LIT) assert.equal(f.sent.includes("shake"), false, what);
  }
  assert.ok(left.some(([, reached]) => reached === WALL_BLOWN), "the boat leaves once the wall is blown");
});
