const assert = require('node:assert/strict');
const path = require('node:path');
const { before, after, test } = require('node:test');
process.env.DISABLE_PLAYER_BOTS = '1';
require('../dist/Server').Server.installProductionPathResolver();
const { CachePipeline } = require('../dist/game/cache/CachePipeline');
const { PluginManager: PM } = require('../dist/plugins/PluginManager');
const { Player } = require('../dist/game/entity/impl/player/Player');

const PLUGINS = path.resolve(__dirname, '../plugins');
const errors = [];
const reportError = console.error;
console.error = (...args) => { errors.push(args.map(String).join(' ')); reportError(...args); };
let core, Common, Graveyard, Telekinetic;

before(async () => {
  await CachePipeline.initialize(path.resolve(__dirname, '..'));
  PM.loadFromDirectory(PLUGINS);
  core = PM.getCoreApi();
  PM.emitServerStartup({});
  Common = require('../plugins/minigames/magetrainingarena/Common.MageTrainingArena');
  Graveyard = require('../plugins/minigames/magetrainingarena/Graveyard.MageTrainingArena');
  Telekinetic = require('../plugins/minigames/magetrainingarena/Telekinetic.MageTrainingArena');
});
after(() => {
  PM.emitServerShutdown({});
  console.error = reportError;
  assert.deepEqual(errors, []);
});

/** Where each training room puts a player arriving through its portal. */
const roomArrivals = () => ({
  telekinetic: Common.data.telekinetic.mazes[0].arrive,
  alchemists: Common.data.alchemists.arrive,
  enchanting: Common.data.enchanting.arrive,
  graveyard: Common.data.graveyard.arrive,
});

let next = 0;
/** A registered player at `tile` in no area yet, as at a login before the engine's first area pass. */
function newPlayer(t, [x, y, z]) {
  const player = new Player(null, new core.Location(x, y, z));
  player.setIndex(9500 + next);
  player.setUsername(`mta_plugins${next++}`);
  player.setRegistered(true);
  t.mock.method(player, 'getSession', () => ({ sendClientPacket: () => true, write: () => true }));
  t.after(() => {
    if (player.getArea()?.hasMember(player)) player.getArea().leave(player, true);
    PM.emitPlayerLogout({ player, username: player.getUsername() });
    core.TaskManager.cancelTasks(player);
    player.setRegistered(false);
    assert.equal(Telekinetic.sessionOf(player) ?? null, null);
  });
  return player;
}

/**
 * A registered player standing at `tile`, a member of the area there, as a portal would leave them;
 * `setup` runs first, as the portal's own would (the theatre's maze).
 */
function playerAt(t, tile, setup) {
  const player = newPlayer(t, tile);
  setup?.(player);
  const area = core.AreaManager.get(player.getLocation());
  if (area) {
    area.enter(player);
    player.setArea(area);
  }
  return player;
}

/** The portal's setup for each room: the theatre's maze starts before the player is moved in. */
const portalSetup = (room) => (room === 'telekinetic' ? (player) => Telekinetic.startSession(player, 0) : undefined);

test('the garden route on world 619 never opens the hall points display', (t) => {
  const player = newPlayer(t, [3363, 3294, 0]);
  const sender = player.getPacketSender();
  const route = [
    [3364, 3295], [3366, 3296], [3367, 3298], [3368, 3300], [3370, 3300],
    [3372, 3300], [3372, 3302], [3372, 3304], [3372, 3306], [3372, 3307],
    [3372, 3309], [3372, 3311], [3372, 3313], [3372, 3315], [3372, 3317],
    [3373, 3319], [3373, 3321], [3372, 3323], [3370, 3324],
  ];
  for (const [x, y] of route) {
    player.setLocation(new core.Location(x, y, 0));
    core.AreaManager.process(player);
    assert.equal(sender.isSubInterfaceOpen(Common.ids.interfaces.lobby), false, String([x, y]));
  }
  for (const z of [0, 1]) {
    for (const [x, y] of [[3363, 3300], [3359, 3305], [3367, 3305], [3363, 3310], [3363, 3318]]) {
      player.setLocation(new core.Location(x, y, z));
      core.AreaManager.process(player);
      assert.equal(sender.isSubInterfaceOpen(Common.ids.interfaces.lobby), true);
    }
  }
  player.setLocation(new core.Location(3363, 3298, 0));
  core.AreaManager.process(player);
  assert.equal(sender.isSubInterfaceOpen(Common.ids.interfaces.lobby), false);
});

test('the hall and each room release only their own display, including a same-group replacement', (t) => {
  const hud = (161 << 16) | 8;
  for (const [name, tile] of Object.entries({ hall: Common.data.lobby.arrive, ...roomArrivals() })) {
    const player = playerAt(t, tile, portalSetup(name));
    const sender = player.getPacketSender();
    const original = sender.getSubInterfaceAt(hud);
    assert.ok(original, name);
    const other = sender.mountSubInterface(hud, original.groupId, 1);
    player.getArea().leave(player, true);
    player.setArea(null);
    assert.equal(sender.getSubInterfaceAt(hud), other, name);
    sender.closeSubInterfaceMount(other);
  }
});

test('a maze display opened before hall departure stays up until the maze ends', (t) => {
  const player = playerAt(t, Common.data.lobby.arrive);
  Telekinetic.startSession(player, 0);
  t.after(() => Telekinetic.removeSession(player));
  player.getArea().leave(player, false);
  player.setArea(null);
  assert.ok(player.getPacketSender().isSubInterfaceOpen(Common.data.telekinetic.interface));
  Telekinetic.removeSession(player);
  assert.equal(player.getPacketSender().isSubInterfaceOpen(Common.data.telekinetic.interface), false);
});

const mainModal = (161 << 16) | 16;

function shopFixture(t) {
  const Rewards = require('../plugins/minigames/magetrainingarena/Rewards.MageTrainingArena');
  const { ClientConnection } = require('../dist/net/NetworkBuilder');
  const client = new ClientConnection({ kind: 'test', remoteAddress: '127.0.0.1', isOpen: () => true,
    send: () => true, close() {}, onData() {}, onError() {}, onClose() {} });
  const player = playerAt(t, [3363, 3317, 1]);
  client.player = player;
  player.setAttribute(Common.HAT_GIVEN_ATTRIBUTE, true);
  for (const type of Common.POINT_TYPES) Common.addPoints(player, type, 1000);
  const sender = player.getPacketSender();
  const open = () => {
    PM.emitCustomEvent('npc-dialogue:action', { player, npcId: Common.ids.npcs.rewardsGuardian, action: 'open_interface' });
    assert.equal(sender.getSubInterfaceAt(mainModal)?.groupId, Common.ids.interfaces.shop);
  };
  const queue = (key, itemId, buttonNum = 1) => {
    const widgetId = Common.ids.components[key];
    return client.dispatch([{ type: 'widget_action', widgetId, groupId: widgetId >>> 16,
      childId: widgetId & 65535, buttonNum, slot: itemId ? Rewards.stock().indexOf(itemId) : -1, itemId: -1 }]);
  };
  const flush = () => client.processTurnPackets();
  const click = async (...args) => { await queue(...args); flush(); };
  const points = () => Common.POINT_TYPES.map((type) => Common.points(player, type));
  return { player, sender, open, queue, flush, click, points, Rewards };
}

test('queued reward selection, quantity and confirm belong to the shop clicked', async (t) => {
  const { player, sender, open, queue, flush, click, points, Rewards } = shopFixture(t);
  const { death, blood } = Common.ids.items;
  const before = points();
  for (const args of [['shopRewards', blood], ['shopMake10'], ['shopConfirm']]) {
    open();
    await click('shopRewards', blood);
    await queue(...args);
    sender.closeSubInterface(mainModal);
    open();
    Rewards.select({ player, slot: Rewards.stock().indexOf(death) });
    flush();
    assert.deepEqual(points(), before);
    assert.equal(Rewards.choices.get(player).slot, Rewards.stock().indexOf(death));
    assert.equal(Rewards.choices.get(player).quantity, 1);
  }
  await click('shopRewards', blood, 3);
  await click('shopMake5');
  await click('shopConfirm');
  assert.equal(player.getInventory().getAmount(death), 5);
  assert.equal(player.getInventory().getAmount(blood), 0);
  assert.deepEqual(points(), Common.POINT_TYPES.map((type, i) => before[i] - 5 * Rewards.price(death)[type]));
  assert.deepEqual(errors, []);
});

test('a replacement window, displacement, death or shutdown retires a purchase and permits a fresh trade', async (t) => {
  const { player, sender, open, queue, flush, click, points, Rewards } = shopFixture(t);
  const before = points();
  const tile = player.getLocation().clone();
  const id = Common.ids.items.death;
  for (const interrupt of [
    () => sender.mountSubInterface(mainModal, Common.ids.interfaces.shop, 0),
    () => sender.mountSubInterface(mainModal, core.Bank.MAIN_INTERFACE_ID, 0),
    () => player.setLocation(tile.transform(1, 0)),
    () => player.getSkillManager().setCurrentLevel(core.Skill.HITPOINTS, 0, false),
    () => PM.emitServerShutdown({}),
    () => PM.emitPlayerLogout({ player, username: player.getUsername() }),
  ]) {
    open();
    await click('shopRewards', id);
    await queue('shopConfirm');
    const replacement = interrupt();
    core.AreaManager.process(player);
    flush();
    assert.deepEqual(points(), before);
    assert.equal(Rewards.choices.has(player), false);
    if (replacement?.targetUid === mainModal) assert.equal(sender.getSubInterfaceAt(mainModal), replacement);
    player.setLocation(tile.clone());
    player.getSkillManager().setCurrentLevel(core.Skill.HITPOINTS, 10, false);
  }
  open();
  await click('shopRewards', id);
  await click('shopConfirm');
  assert.equal(player.getInventory().getAmount(id), 1);
  assert.deepEqual(errors, []);
});

test('a purchase refreshes all four hall counters without rewriting a replacement display', async (t) => {
  const { encodeWidgetSetText } = require('../dist/net/protocol/ClientProtocol');
  const { player, sender, open, click, Rewards } = shopFixture(t);
  const id = Common.ids.items.death;
  const packets = [];
  const session = player.getSession();
  session.sendClientPacket = (packet) => { packets.push(packet); return true; };
  player.getSession = () => session;
  open();
  await click('shopRewards', id);
  await click('shopConfirm');
  const widgets = ['lobbyTelekinetic', 'lobbyAlchemist', 'lobbyEnchantment', 'lobbyGraveyard'];
  for (const [i, type] of Common.POINT_TYPES.entries()) {
    const text = String(1000 - Rewards.price(id)[type]);
    const expected = encodeWidgetSetText(Common.ids.components[widgets[i]], text);
    assert.ok(packets.some((packet) => packet.equals(expected)), type);
  }
  const replacement = sender.mountSubInterface((161 << 16) | 8, Common.ids.interfaces.lobby, 1);
  packets.length = 0;
  await click('shopConfirm');
  assert.equal(player.getInventory().getAmount(id), 2);
  assert.equal(sender.getSubInterfaceAt(replacement.targetUid), replacement);
  assert.equal(packets.some((packet) => packet.equals(encodeWidgetSetText(Common.ids.components.lobbyTelekinetic, '996'))), false);
});

for (const room of ['enchanting', 'graveyard', 'telekinetic']) {
  test(room + ' keeps the fitting runes and drops only the excess on the player tile', (t) => {
    const Enchanting = require('../plugins/minigames/magetrainingarena/Enchanting.MageTrainingArena');
    const player = newPlayer(t, room === 'telekinetic' ? roomArrivals().telekinetic : Common.data.lobby.arrive);
    const { blood, water, law } = Common.ids.items;
    const id = { enchanting: blood, graveyard: water, telekinetic: law }[room];
    const inventory = player.getInventory();
    const ground = core.ItemOnGroundManager;
    // Flush removals queued by the preceding shutdown before measuring
    // this award, then check the real world list (ownedBy hides pending piles).
    ground.process();
    const prior = new Set(core.World.getItems());
    const mine = () => ground.ownedBy(player.getUsername());
    t.after(() => {
      for (const pile of mine()) ground.deregister(pile);
      ground.process();
      assert.equal(core.World.getItems().length, prior.size);
      assert.ok(core.World.getItems().every((pile) => prior.has(pile) && !pile.isPendingRemoval()));
    });
    inventory.adds(id, 0x7ffffffe);
    if (room === 'enchanting') {
      player.setAttribute(Enchanting.ORBS_ATTRIBUTE, 20);
      Enchanting.payRunes(player, () => 0);
      assert.equal(player.getAttribute(Enchanting.ORBS_ATTRIBUTE), 0);
    } else if (room === 'graveyard') {
      inventory.adds(core.ItemIdentifiers.BRONZE_FULL_HELM, 27);
      player.setAttribute(Graveyard.RUNES_OWED_ATTRIBUTE, 6);
      Graveyard.payRunes(player);
      assert.equal(player.getAttribute(Graveyard.RUNES_OWED_ATTRIBUTE), 0);
      assert.equal(mine().length, 5);
    } else {
      player.setAttribute(Telekinetic.STREAK_ATTRIBUTE, 4);
      Telekinetic.complete({ player, npc: null });
      assert.equal(player.getAttribute(Telekinetic.STREAK_ATTRIBUTE), 0);
    }
    assert.equal(inventory.getAmount(id), 0x7fffffff);
    const piles = mine().filter((pile) => pile.getItem().getId() === id);
    assert.equal(piles.length, 1);
    assert.equal(piles[0].getItem().getAmount(), { enchanting: 2, graveyard: 1, telekinetic: 9 }[room]);
    for (const pile of mine()) assert.ok(pile.getPosition().equals(player.getLocation()));
  });
}
