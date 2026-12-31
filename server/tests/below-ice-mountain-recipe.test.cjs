const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { Server } = require("../dist/Server");

h.key = "below_ice_mountain";
before(async () => h.setup([[3086, 3471]]));
after(() => h.teardown());

const CHATBOX = (162 << 16) | 568;
const MAKE = 270, CRUMBS = 15, SANDWICH = 16;
const BUSY = 12393;
const reply = (child = SANDWICH, amount = 3) => ({
  type: "dialogue_continue", widgetId: (MAKE << 16) | child, childIndex: amount,
});
const use = (f, from, to) => {
  const id = slot => f.player.getInventory().get(slot).getId();
  return h.dispatch(f, { type: "inventory_use_on", slot: from, itemId: id(from),
    target: { kind: "inventory", slot: to, itemId: id(to) } });
};

function actor(t, stage = 1, learned = 10) {
  const I = h.core.ItemIdentifiers;
  const items = [I.BREAD, I.COOKED_MEAT, I.KNIFE, I.BREAD, I.COOKED_MEAT, I.BREAD, I.COOKED_MEAT,
    I.ASGARNIAN_ALE, I.COINS];
  while (items.length < 28) items.push(I.LOGS);
  const f = h.actor(t, { stage, at: [3085, 3471, 0], items, attributes: { "quest.below_ice_mountain.marley": learned } });
  h.quest("recipe_for_disaster").setStage(f.player, 4);
  return f;
}

function counts(f, made, crumbs = 0) {
  const I = h.core.ItemIdentifiers, inv = f.player.getInventory();
  assert.deepEqual([I.BREAD, I.COOKED_MEAT, I.STEAK_SANDWICH, I.BREADCRUMBS, I.KNIFE, I.ASGARNIAN_ALE, I.COINS]
    .map(id => inv.getAmount(id)), [3 - made - crumbs, 3 - made, made, crumbs, 1, 1, 1]);
}

async function open(f) {
  await use(f, 2, 5);
  assert.deepEqual(f.player.getCreationMenu()?.getItems(), [h.core.ItemIdentifiers.BREADCRUMBS, h.core.ItemIdentifiers.STEAK_SANDWICH]);
}

async function begin(t) {
  const f = actor(t);
  await open(f);
  await h.dispatch(f, reply());
  counts(f, 1);
  return f;
}

for (const [from, to, stage] of [[5, 6, 1], [6, 5, 5]]) {
  test(`bread and meat from slots ${from} and ${to} use both selected ingredients in a full pack`, async t => {
    const f = actor(t, stage);
    const piles = h.core.World.getItems().length;
    await use(f, from, to);
    counts(f, 1);
    const I = h.core.ItemIdentifiers, inv = f.player.getInventory();
    assert.deepEqual([0, 1, 5, 6].map(i => inv.get(i).getId()), [I.BREAD, I.COOKED_MEAT, I.STEAK_SANDWICH, -1]);
    assert.equal(h.core.World.getItems().length, piles);
  });
}

test("bread and meat require the recipe and a knife", async t => {
  const f = actor(t, 1, 5);
  await use(f, 5, 6);
  counts(f, 0);
  f.player.setAttribute("quest.below_ice_mountain.marley", 10);
  f.player.getInventory().deleteAtSlot(2, 1);
  await use(f, 5, 6);
  assert.equal(f.player.getInventory().getAmount(h.core.ItemIdentifiers.BREAD), 3);
});

for (const child of [CRUMBS, SANDWICH]) test(`menu button ${child} uses the selected loaf first`, async t => {
  const f = actor(t);
  await open(f);
  await h.dispatch(f, reply(child, 1));
  const inv = f.player.getInventory(), I = h.core.ItemIdentifiers;
  assert.equal(inv.get(0).getId(), I.BREAD);
  assert.notEqual(inv.get(5).getId(), I.BREAD);
  counts(f, Number(child === SANDWICH), Number(child === CRUMBS));
});

test("a three-loaf batch spends one pair at a time, three ticks apart", async t => {
  const f = await begin(t);
  for (let tick = 1; tick <= 9; tick++) {
    h.tick(f);
    counts(f, Math.min(3, 1 + Math.floor(tick / 3)));
  }
});

for (const [name, interrupt] of Object.entries({
  "released movement hold": p => p.getMovementQueue().setBlockMovement(true).setBlockMovement(false),
  "cancelled teleport": p => { p.setTeleporting(true); p.setTeleporting(false); },
  "new BUSY write": p => p.getPacketSender().sendVarbit(BUSY, 1),
  "zero HP": p => {
    // Observe the killing blow before the death task distributes the player's items.
    p.getSkillManager().setCurrentLevel(h.core.Skill.HITPOINTS, 0, false);
    assert.equal(p.getHitpoints(), 0);
  },
  "logout": p => h.PM.emitPlayerLogout({ player: p, username: p.getUsername() }),
  "unregistered": p => p.setRegistered(false),
  "bank": p => p.getPacketSender().sendInterface(12),
  "walk": p => p.setLocation(new h.core.Location(3085, 3472, 0)),
})) test(`${name} interrupts a batch before the next pair`, async t => {
  const f = await begin(t);
  const p = f.player;
  interrupt(p);
  h.ticks(f, 7);
  counts(f, 1);
  if (name === "bank") assert.equal(p.getInterfaceId(), 12);
  if (name === "new BUSY write") assert.equal(p.getPacketSender().getVarbit(BUSY), 1);
  if (name === "unregistered") p.setRegistered(true);
});

for (const type of ["dialogue_continue", "widget_action"]) for (const wait of [0, 1]) {
  test(`an old ${type} cannot answer an unrelated make menu at +${wait}`, async t => {
    const f = actor(t), sender = f.player.getPacketSender();
    await open(f);
    const menu = f.player.getCreationMenu();
    sender.sendCreationMenu(menu);
    h.PM.emitCustomEvent("gameframe:ready", { player: f.player });
    await f.connection.dispatch([type === "dialogue_continue" ? reply() : {
      type, groupId: MAKE, childId: SANDWICH, widgetId: reply().widgetId, buttonNum: 1, slot: 1,
    }]);
    const calls = [];
    const other = new h.core.CreationMenu("Other", [1, 2], { execute: id => calls.push(id) });
    sender.sendCreationMenu(other);
    const mount = sender.getSubInterfaceAt(CHATBOX);
    h.ticks(f, wait);
    f.connection.processTurnPackets();
    assert.deepEqual(calls, []);
    assert.equal(sender.getSubInterfaceAt(CHATBOX), mount);
    await h.dispatch(f, reply());
    assert.deepEqual(calls, [2]);
    counts(f, 0);
  });
}

test("a menu cannot substitute another loaf after the selected one is lost", async t => {
  const f = actor(t);
  await open(f);
  const inv = f.player.getInventory();
  inv.deleteAtSlot(5, 1);
  await h.dispatch(f, reply());
  h.ticks(f, 7);
  assert.equal(inv.getAmount(h.core.ItemIdentifiers.BREAD), 2);
  assert.equal(inv.getAmount(h.core.ItemIdentifiers.COOKED_MEAT), 3);
});

test("a withdrawn knife ends the batch even when returned before the next cut", async t => {
  const f = await begin(t);
  const inv = f.player.getInventory();
  inv.deleteAtSlot(2, 1);
  h.tick(f);
  inv.adds(h.core.ItemIdentifiers.KNIFE, 1);
  h.ticks(f, 7);
  counts(f, 1);
});

test("a second recipe cancels the first batch", async t => {
  const f = await begin(t);
  await use(f, 3, 4);
  h.ticks(f, 7);
  counts(f, 2);
});

test("a fresh reply survives stale replies from both sides of a redraw", async t => {
  const f = actor(t);
  await open(f);
  const sender = f.player.getPacketSender();
  await f.connection.dispatch([reply()]);
  sender.sendCreationMenu(f.player.getCreationMenu());
  h.PM.emitCustomEvent("gameframe:ready", { player: f.player });
  f.connection.processTurnPackets();
  counts(f, 0);
  await h.dispatch(f, reply(SANDWICH, 1));
  counts(f, 1);
});

test("invalid menu replies and unrelated tabs leave the recipe available", async t => {
  const f = actor(t);
  await open(f);
  const menu = f.player.getCreationMenu();
  for (const packet of [
    { ...reply(), groupId: 239, childId: 15 },
    { ...reply(), widgetId: (239 << 16) | 15, groupId: MAKE, childId: SANDWICH },
    { ...reply(), childId: CRUMBS }, { ...reply(), slot: 27 }, reply(SANDWICH, -1),
  ]) {
    await h.dispatch(f, packet);
    assert.equal(f.player.getCreationMenu(), menu);
  }
  for (const [groupId, childId] of [[239, 15], [161, 62]]) {
    const packet = { type: "widget_action", groupId, childId, widgetId: (groupId << 16) | childId, buttonNum: 1, slot: -1 };
    const input = { player: f.player, packet, handled: false };
    h.PM.emitCustomEvent("player:input", input);
    assert.equal(input.handled, false);
  }
  await h.dispatch(f, reply(SANDWICH, 1));
  counts(f, 1);
});

test("a queued sandwich cannot close a bank or replace its overlay", async t => {
  const f = actor(t);
  await open(f);
  await f.connection.dispatch([reply()]);
  const sender = f.player.getPacketSender();
  const layer = (161 << 16) | 20;
  sender.sendInterface(12);
  sender.sendSubInterface(layer, 77, 1);
  const mount = sender.getSubInterfaceAt(layer);
  assert.equal(mount.groupId, 77);
  h.ticks(f, 5);
  assert.equal(sender.getSubInterfaceAt(layer), mount);
  assert.equal(f.player.getInterfaceId(), 12);
  counts(f, 0);
});

test("a cancelled shutdown leaves only the finished sandwich and no pending batch", async t => {
  const f = await begin(t);
  const result = await new Promise(resolve => Server.shutdown("test", {
    afterPersist() { throw new Error("keep running"); }, onCancelled: resolve,
  }));
  assert.equal(result, "keep running");
  h.ticks(f, 8);
  counts(f, 1);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  await use(f, 3, 4);
  counts(f, 2);
});
