const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { Server } = require("../dist/Server");
const { decodeClientPackets } = require("../dist/net/protocol/ClientProtocol");
const { ClientPacketId } = require("../dist/net/protocol/NativeClientPackets");

const jail = [3123, 3243, 0];
const furnace = [2975, 3369, 0];
const village = [3113, 3261, 0];
let I, N;
before(async () => {
  h.key = "prince_ali_rescue";
  await h.setup([jail, furnace, village], { definitions: true });
  I = h.core.ItemIdentifiers;
  N = h.core.NpcIdentifiers;
  h.tick = h.worldTick;
});
after(h.teardown);

const crafting = f => f.player.getSkillManager().getExperience(h.core.Skill.CRAFTING);
const inventory = f => f.player.getInventory();
const amount = (f, id) => inventory(f).getAmount(id);
function actor(t, stage, items, at = jail) {
  // Check even pending player drops before the harness clears them.
  let owner;
  t.after(() => {
    if (owner) assert.equal(h.core.World.getItems().filter(pile => pile.getOwner() === owner).length, 0);
  });
  const f = h.actor(t, { at, stage, items, done: [], attributes: { "account:onboarded": true } });
  owner = f.player.getUsername();
  h.ticks(f, 2);
  return f;
}

async function advance(f) {
  const group = f.player.getPacketSender().getChatboxGroupId();
  assert.ok([231, 217].includes(group), JSON.stringify(h.shown(f)));
  const frame = Buffer.from([ClientPacketId.RESUME_PAUSEBUTTON, 127, 255, 0, 0, 0, 0]);
  frame.writeInt32BE((group << 16) | 5, 3);
  await f.connection.dispatch(decodeClientPackets(frame));
  h.tick(f);
}

async function statement(f, npc, pattern) {
  await h.talk(f, npc);
  for (let i = 0; i < 12 && !pattern.test(h.shown(f)?.text); i++) await advance(f);
  assert.match(h.shown(f)?.text, pattern);
}

async function tie(f) {
  const keli = f.npcs[0] ?? h.spawn(f, N.LADY_KELI, [3122, 3243, 0]);
  await h.dispatch(f, { type: "inventory_use_on", slot: 1, itemId: I.ROPE,
    target: { kind: "npc", id: keli.getIndex() } });
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), 229);
}

async function escape(t) {
  const f = actor(t, 50, [I.WIG, I.PINK_SKIRT, I.PASTE, I.BRONZE_KEY]);
  await statement(f, h.spawn(f, N.PRINCE_ALI, [3122, 3243, 0]), /uses it to escape/);
  return f;
}

test("the rope and the disguise settle on tick three and leave the key for Hassan", async t => {
  const f = actor(t, 40, [I.ROPE, I.ROPE]);
  await tie(f);
  h.ticks(f, 2);
  assert.equal(amount(f, I.ROPE), 2);
  h.tick(f);
  assert.equal(h.stage(f), 50);
  assert.equal(inventory(f).get(0).getId(), I.ROPE);
  assert.equal(amount(f, I.ROPE), 1);
  const g = await escape(t);
  h.ticks(g, 2);
  assert.equal(h.stage(g), 50);
  h.tick(g);
  assert.equal(h.stage(g), 100);
  assert.deepEqual([I.WIG, I.PINK_SKIRT, I.PASTE, I.BRONZE_KEY].map(id => amount(g, id)), [0, 0, 0, 1]);
});

for (const [name, interrupt] of Object.entries({
  "stopped forced movement": p => {
    p.setForceMovement(new h.core.ForceMovement(p.getLocation().clone(), new h.core.Location(0, 2), 0, 60, 0, 819));
    p.setForceMovement(null);
  },
  "cancelled teleport": p => { p.setTeleporting(true); p.setTeleporting(false); },
  death: p => p.setHitpoints(0),
  "same tile move": p => p.moveTo(p.getLocation().clone()),
  "logout": p => h.PM.emitPlayerLogout({ player: p, username: p.getUsername() }),
  "unregistration": p => p.setRegistered(false),
})) {
  test("Keli keeps the selected rope unspent after " + name, async t => {
    const f = actor(t, 40, [I.ROPE, I.ROPE]);
    await tie(f);
    interrupt(f.player);
    h.ticks(f, 4);
    assert.equal(h.stage(f), 40);
    assert.equal(amount(f, I.ROPE), 2);
    if (name === "unregistration") f.player.setRegistered(true);
  });
}

const button = (group, child) => ({ type: "widget_action", widgetId: (group << 16) | child, groupId: group, childId: child,
  buttonNum: 1, slot: -1, itemId: -1, simple: true });
const ALL_SETTINGS = button(116, 32), EQUIPMENT_STATS = button(387, 1);
const window = f => f.player.getInterfaceId();

/** The click that opens a window, sent as it is, without waiting for the player to be free. */
async function open(f, packet) {
  await f.connection.dispatch([packet]);
  f.connection.processTurnPackets();
  assert.ok(window(f) > 0);
}
async function close(f) {
  await f.connection.dispatch([{ type: "interface_close" }]);
  f.connection.processTurnPackets();
  assert.ok(!(window(f) > 0));
}

/** What ordinary play does in the three ticks. Each leaves the exchange to finish. */
const PLAY = {
  "Continue and a step": async f => {
    const from = f.player.getLocation().clone();
    await h.continueLine(f);
    await f.connection.dispatch([{ type: "move", worldX: from.getX(), worldY: from.getY() - 1, modifierFlags: 0, run: false }]);
    h.tick(f);
    assert.ok(!from.equals(f.player.getLocation()));
  },
  "All Settings opened": f => open(f, ALL_SETTINGS),
  "All Settings opened and closed": async f => { await open(f, ALL_SETTINGS); await close(f); },
  "equipment stats opened": f => open(f, EQUIPMENT_STATS),
  "equipment stats opened and closed": async f => { await open(f, EQUIPMENT_STATS); await close(f); },
  "a bank opened": f => f.player.getPacketSender().sendInterface(12),
  "a BUSY write": f => f.player.getPacketSender().sendVarbit(12393, 0),
  "a movement hold taken and returned": f => f.player.getMovementQueue().setBlockMovement(true).setBlockMovement(false),
};
for (const [name, play] of Object.entries(PLAY)) {
  test("the tie and the escape finish after " + name, async t => {
    // One at a time: a tick runs every player's exchange.
    async function finish(f, from, to) {
      await play(f);
      assert.equal(h.stage(f), from);
      const left = window(f);
      h.ticks(f, 3);
      assert.equal(h.stage(f), to);
      assert.equal(window(f), left);
    }
    const f = actor(t, 40, [I.ROPE, I.ROPE]);
    await tie(f);
    await finish(f, 40, 50);
    assert.equal(amount(f, I.ROPE), 1);
    const g = await escape(t);
    await finish(g, 50, 100);
    assert.deepEqual([I.WIG, I.PINK_SKIRT, I.PASTE, I.BRONZE_KEY].map(id => amount(g, id)), [0, 0, 0, 1]);
  });
}

test("All Settings opened before the last Continue leaves both talks to finish", async t => {
  const f = actor(t, 40, [I.ROPE]);
  await h.talk(f, h.spawn(f, N.LADY_KELI, [3122, 3243, 0]));
  await reachBox(f, /^What\?$/);
  const g = actor(t, 50, [I.WIG, I.PINK_SKIRT, I.PASTE, I.BRONZE_KEY]);
  await statement(g, h.spawn(g, N.PRINCE_ALI, [3122, 3243, 0]), /Thank you, my friend/);
  for (const [one, text, stage] of [[f, /You overpower Keli/, 50], [g, /uses it to escape/, 100]]) {
    await open(one, ALL_SETTINGS);
    await advance(one);
    assert.match(h.shown(one)?.text, text);
    h.ticks(one, 3);
    assert.equal(h.stage(one), stage);
  }
});

test("losing the key during the escape leaves every part of the disguise", async t => {
  const f = await escape(t);
  inventory(f).deleteNumber(I.BRONZE_KEY, 1);
  h.ticks(f, 3);
  assert.equal(h.stage(f), 50);
  for (const id of [I.WIG, I.PINK_SKIRT, I.PASTE]) assert.equal(amount(f, id), 1);
});

async function print(t) {
  const f = actor(t, 20, [I.KEY_PRINT, I.KEY_PRINT, I.BRONZE_BAR, ...Array(25).fill(I.LOGS)], furnace);
  await h.dispatch(f, { type: "inventory_use_on", slot: 1, itemId: I.KEY_PRINT,
    target: { kind: "loc", id: 24009, x: 2976, y: 3368, level: 0 } });
  assert.equal(f.animations.at(-1)?.id, 899);
  assert.equal(amount(f, I.BRONZE_KEY), 0);
  return f;
}

test("the selected print becomes a key in a full pack", async t => {
  const f = await print(t);
  const xp = crafting(f);
  h.tick(f);
  assert.equal(crafting(f) - xp, 2);
  assert.equal(amount(f, I.BRONZE_KEY), 1);
  assert.equal(amount(f, I.BRONZE_BAR), 0);
  assert.equal(inventory(f).get(0).getId(), I.KEY_PRINT);
  assert.equal(amount(f, I.KEY_PRINT), 1);
});

for (const what of ["replacement", "reset"]) test("furnace stops on " + what, async t => {
  const f = await print(t);
  const xp = crafting(f);
  if (what === "replacement") inventory(f).setItem(1, new h.core.Item(I.KEY_PRINT, 1));
  else h.quest().setStage(f.player, 0);
  h.ticks(f, 2);
  assert.equal(amount(f, I.BRONZE_KEY), 0);
  assert.equal(crafting(f), xp);
  assert.equal(amount(f, I.BRONZE_BAR), 1);
  assert.equal(amount(f, I.KEY_PRINT), 2);
});

test("Smelt finishes under a bank and leaves it and a newer overlay alone", async t => {
  const f = actor(t, 20, [I.KEY_PRINT, I.BRONZE_BAR], furnace);
  const sender = f.player.getPacketSender();
  await h.dispatch(f, { type: "object_option", id: 24009, x: 2976, y: 3368, clickType: 2 });
  assert.equal(f.animations.at(-1)?.id, 899);
  const xp = crafting(f);
  sender.sendInterface(12).sendSubInterface((161 << 16) | 74, 77, 1);
  h.ticks(f, 2);
  assert.equal(f.player.getInterfaceId(), 12);
  assert.ok(sender.getOpenSubInterfaces().some(mount => mount.groupId === 77));
  assert.equal(crafting(f) - xp, 2);
  assert.equal(amount(f, I.KEY_PRINT), 0);
  assert.equal(amount(f, I.BRONZE_BAR), 0);
  assert.equal(amount(f, I.BRONZE_KEY), 1);
});

for (const coins of [15, 16]) test("Leela replaces a key with a full pack and " + coins + " coins", async t => {
  const f = actor(t, 30, [I.COINS, ...Array(27).fill(I.LOGS)], village);
  inventory(f).adds(I.COINS, coins - 1);
  const leela = h.spawn(f, N.LEELA, [3114, 3261, 0]);
  await h.converse(f, () => h.talk(f, leela));
  assert.match(JSON.stringify(f.said), /15 coins/);
  assert.equal(amount(f, I.COINS), coins === 15 ? 0 : coins);
  assert.equal(amount(f, I.BRONZE_KEY), coins === 15 ? 1 : 0);
  assert.equal(h.stage(f), 30);
});

async function reachBox(f, pattern, choices = []) {
  for (let i = 0; i < 40; i++) {
    const line = h.shown(f);
    if (pattern.test(line?.text)) return;
    if (line?.who === "menu") {
      const choice = choices.shift();
      const option = h.MultiChatboxPrompt.getPending(f.player).options.find(text => choice?.test(text));
      assert.ok(option, JSON.stringify(line));
      await h.choose(f, option);
    } else if (line) await advance(f);
    else break;
  }
  assert.fail(JSON.stringify(f.said.slice(-4)));
}

function checkBox(f, id) {
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), 193);
  assert.deepEqual(f.calls.filter(c => c.name === "sendItemOnInterfaces").at(-1)?.args.slice(0, 3),
    [(193 << 16) | 1, id, 400]);
}

async function continueItem(f) {
  await h.dispatch(f, { type: "dialogue_continue", widgetId: 193 << 16, childIndex: 0 });
}

test("Ned hands over the grey wig beside the message after taking three wool", async t => {
  const f = actor(t, 20, Array(3).fill(I.BALL_OF_WOOL), [3097, 3257, 0]);
  await h.talk(f, h.spawn(f, N.NED, [3098, 3257, 0]));
  await reachBox(f, /Ned gives you/, [/other things apart from rope/, /wig/, /make me a wig/]);
  checkBox(f, I.WIG_2);
  assert.equal(amount(f, I.BALL_OF_WOOL), 0);
  assert.equal(amount(f, I.WIG_2), 1);
});

test("Keli shows the key before the clay becomes a print", async t => {
  const f = actor(t, 20, [I.SOFT_CLAY, ...Array(27).fill(I.LOGS)]);
  await h.talk(f, h.spawn(f, N.LADY_KELI, [3122, 3243, 0]));
  await reachBox(f, /Keli shows/, [/famous in Gielinor/, /latest plan/, /try to free/, /see the key/]);
  checkBox(f, I.BRONZE_KEY);
  assert.equal(amount(f, I.BRONZE_KEY), 0);
  assert.equal(amount(f, I.SOFT_CLAY), 1);
  await continueItem(f);
  await reachBox(f, /take an imprint/, [/touch the key/]);
  checkBox(f, I.KEY_PRINT);
  assert.equal(amount(f, I.SOFT_CLAY), 0);
  assert.equal(amount(f, I.KEY_PRINT), 1);
});

test("Joe takes one then two beers at the matching item boxes", async t => {
  const f = actor(t, 30, Array(3).fill(I.BEER));
  await h.talk(f, h.spawn(f, N.JOE_5, [3122, 3243, 0]));
  await reachBox(f, /You hand a beer/, [/Fancy one/]);
  checkBox(f, I.BEER);
  assert.equal(h.stage(f), 31);
  assert.equal(amount(f, I.BEER), 2);
  await continueItem(f);
  await reachBox(f, /You hand two more/);
  assert.equal(h.stage(f), 40);
  assert.equal(amount(f, I.BEER), 0);
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), 11);
  assert.deepEqual(f.calls.filter(c => c.name === "sendItemOnInterfaces").slice(-2).map(c => c.args.slice(0, 3)),
    [[(11 << 16) | 1, I.BEER, 400], [(11 << 16) | 3, I.BEER, 400]]);
  await h.dispatch(f, { type: "dialogue_continue", widgetId: (11 << 16) | 4, childIndex: -1 });
  assert.match(h.shown(f)?.text, /Franksh/);
});

test("a called-off shutdown cancels pending payment and permits a fresh attempt", async t => {
  const f = actor(t, 40, [I.ROPE, I.ROPE]);
  await tie(f);
  await new Promise(resolve => Server.shutdown("test", {
    afterPersist() { throw new Error("cancel test shutdown"); }, onCancelled: resolve,
  }));
  assert.equal(Server.shuttingDown, false);
  h.ticks(f, 4);
  assert.equal(h.stage(f), 40);
  assert.equal(amount(f, I.ROPE), 2);
  assert.equal(f.player.isLocked(), false);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  await tie(f);
  h.ticks(f, 3);
  assert.equal(h.stage(f), 50);
  assert.equal(amount(f, I.ROPE), 1);
});

test("each registration keeps its own pending exchanges, one for a player", t => {
  const { createExchanges } = require("../plugins/quests/princealirescue/Exchange.PrinceAliRescue");
  const f = actor(t, 40, [I.ROPE]);
  const make = () => createExchanges({ Task: h.core.Task, TaskManager: h.core.TaskManager, stageOf: () => 40 });
  const one = make(), other = make(), done = [];
  const begin = (from, name) => from.exchange(f.player, 1, [I.ROPE], () => done.push(name));
  assert.deepEqual([begin(one, "one"), begin(one, "again"), begin(other, "other")], [true, false, true]);
  one.cancel(f.player);
  h.ticks(f, 2);
  assert.deepEqual(done, ["other"]);
});
