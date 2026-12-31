"use strict";

const { test, before, after } = require("node:test");
const assert = require("node:assert/strict");
require("./helpers/clean-hook-log.cjs");
const h = require("./quest-capture-harness.cjs");
if (process.platform === "win32") process.env.TSPS_WORLD_ADMIN_SOCKET = "\\\\.\\pipe\\isles-tax-" + process.pid;
const { encodeSound, encodeWidgetSetItem, encodeVarbit } = require("../dist/net/protocol/ClientProtocol");

const SHOP = [2416, 3817, 0];
const CHAT = (162 << 16) | 568;
const answer = () => ({ type: "dialogue_amount", amount: 5000 });
const widget = (groupId, childId) => ({ type: "widget_action", groupId, childId, widgetId: (groupId << 16) | childId,
  buttonNum: 1, slot: 0 });
const next = group => ({ type: "dialogue_continue", widgetId: (group << 16) | (group === 193 ? 0 : 5), childIndex: -1 });

before(async () => {
  h.tick = h.worldTick;
  h.key = "the_fremennik_isles";
  await h.setup([SHOP, [3222, 3218, 0]], { definitions: true });
});
after(h.teardown);

function customer(t, at = [2417, 3817, 0]) {
  const f = h.actor(t, { at, stage: 11, items: [h.core.ItemIdentifiers.EMPTY_TAX_BAG] });
  f.keepa = h.spawn(f, h.core.NpcIdentifiers.KEEPA_KETTILON, SHOP);
  f.keepa.setScriptedMovement(true);
  f.sender = f.player.getPacketSender();
  f.mount = () => f.sender.getSubInterfaceAt(CHAT);
  return f;
}

async function ask(f) {
  await h.talk(f, f.keepa);
  for (let i = 0; i < 10 && h.shown(f); i++) await h.continueLine(f);
  assert.ok(f.player.getEnteredAmountAction(), JSON.stringify(f.said.slice(-3)));
  assert.equal(f.sender.getChatboxGroupId(), -1);
  return f.player.getEnteredAmountAction();
}

async function pay(f) {
  await h.dispatch(f, answer());
  for (let i = 0; i < 6 && h.shown(f)?.who !== "menu"; i++) await h.continueLine(f);
  await h.choose(f, "But rules are rules. Pay up!");
  assert.match(h.shown(f).text, /Pay up!/);
}

test("Keepa stays busy through the count prompt, menu and receipt, including the walk to the shop", async t => {
  const f = customer(t, [2414, 3816, 0]);
  const wire = t.mock.method(f.player.getSession(), "sendClientPacket");
  const count = packet => wire.mock.calls.filter(call => packet.equals(call.arguments[0])).length;
  await ask(f);
  assert.equal(f.sender.getVarbit(12393), 1);
  await pay(f);
  assert.equal(f.sender.getVarbit(12393), 1);
  assert.equal(count(encodeSound(3406, { loops: 1, delay: 0 })), 0);
  await h.continueLine(f);
  assert.equal(f.mount().groupId, 193);
  assert.equal(count(encodeWidgetSetItem((193 << 16) | 1, 10832, 400)), 1);
  assert.equal(count(encodeSound(3406, { loops: 1, delay: 0 })), 1);
  assert.equal(count(encodeVarbit(3312, 5)), 1);
  assert.equal(f.sender.getVarbit(12393), 1);
  await h.continueLine(f);
  assert.equal(f.sender.getVarbit(12393), 0);
  assert.equal(f.sender.getChatboxGroupId(), -1);
});

test("a queued tax answer and a different amount prompt cannot answer one another", async t => {
  const f = customer(t);
  await ask(f);
  await f.connection.dispatch([answer()]);
  let value;
  const foreign = { execute: n => { value = n; } };
  f.player.setEnteredAmountAction(foreign);
  f.sender.sendEnterAmountPrompt("Quantity");
  f.connection.processTurnPackets();
  assert.equal(value, undefined);
  assert.ok(f.player.getEnteredAmountAction() === foreign);
  await h.dispatch(f, answer());
  assert.equal(value, 5000);

  f.player.setEnteredAmountAction(foreign);
  await f.connection.dispatch([answer()]);
  f.sender.abortInputPrompt();
  // Open the replacement before processing the queued answer.
  const npc = f.keepa;
  h.PM.emitNpcInteraction({ player: f.player, npc, npcId: npc.getId(), definition: npc.getCurrentDefinition(f.player), clickType: 1, handled: false });
  for (let n = 0; n < 10 && h.shown(f); n++) f.player.getDialogueManager().advance();
  const action = f.player.getEnteredAmountAction();
  assert.ok(action);
  f.connection.processTurnPackets();
  assert.ok(f.player.getEnteredAmountAction() === action);
  await pay(f);
});

test("changing the offered bag after the menu cancels the payment even with a second bag", async t => {
  const f = customer(t);
  await ask(f);
  await pay(f);
  const inv = f.player.getInventory();
  inv.setItem(0, new h.core.Item(h.core.ItemIdentifiers.EMPTY_TAX_BAG, 1));
  await h.continueLine(f);
  assert.equal(f.sender.getVarbit(3312), 0);
  assert.equal(inv.getAmount(h.core.ItemIdentifiers.EMPTY_TAX_BAG), 1);
  assert.equal(f.sender.getChatboxGroupId(), -1);
  await ask(f);
});

for (const phase of ["opening", "amount", "answer", "receipt"]) {
  test("a called-off shutdown releases " + phase + " without clearing a newer busy write", async t => {
    const f = customer(t);
    if (phase === "opening") await h.talk(f, f.keepa);
    else await ask(f);
    if (phase === "answer") await h.dispatch(f, answer());
    if (phase === "receipt") {
      await pay(f);
      await h.continueLine(f);
    }
    const old = f.player.getEnteredAmountAction();
    f.sender.sendVarbit(12393, 1);
    h.PM.emitServerShutdown({});
    old?.execute(5000);
    assert.equal(f.sender.getChatboxGroupId(), -1);
    assert.ok(!f.player.getEnteredAmountAction());
    assert.equal(f.sender.getVarbit(12393), 1);
    assert.equal(f.sender.getVarbit(3312), phase === "receipt" ? 5 : 0);
    f.sender.sendVarbit(12393, 0);
    if (phase !== "receipt") await ask(f);
  });
}

function interruptions() {
  const { Location, TeleportHandler, TeleportType, ForceMovement } = h.core;
  const away = new Location(3222, 3218, 0);
  return [
    p => p.setLocation(new Location(2417, 3816, 0)),
    p => p.moveTo(p.getLocation().clone()),
    p => { p.setHitpoints(0); p.appendDeath(); },
    p => TeleportHandler.teleport(p, away, TeleportType.NORMAL, false),
    p => TeleportHandler.teleport(p, away, TeleportType.TELE_TAB, false),
    p => { p.setForceMovement(new ForceMovement(p.getLocation(), new Location(1, 0, 0), 0, 30, 0, -1)); p.setForceMovement(null); },
    p => { p.getMovementQueue().setBlockMovement(true); p.getMovementQueue().setBlockMovement(false); },
    p => p.setRemovingNow(),
    p => h.PM.emitPlayerLogout({ player: p, username: p.getUsername() }),
    p => p.getPacketSender().sendInterface(12),
  ];
}

for (const [index, exit] of ["a step", "a same-tile move", "death", "spell", "tablet", "forced movement",
  "a movement block", "world exit", "logout", "a bank"].entries()) {
  test("a tax answer cannot resume after " + exit, async t => {
    const interrupt = interruptions()[index];
    const f = customer(t), action = await ask(f);
    interrupt(f.player);
    action.execute(5000);
    assert.ok(!f.player.getEnteredAmountAction(), String(interrupt));
    assert.equal(f.sender.getChatboxGroupId(), -1, String(interrupt));
    assert.equal(f.sender.getVarbit(3312), 0);
  });
}

for (const type of ["dialogue_continue", "widget_action"]) {
  test(type + " queued on an old page cannot close another owner's same-group box", async t => {
    for (const group of [217, 231, 193]) {
      const f = customer(t);
      if (group === 193) {
        await ask(f);
        await pay(f);
        await h.continueLine(f);
      } else {
        await h.talk(f, f.keepa);
        if (group === 231) await h.continueLine(f);
      }
      assert.equal(f.mount().groupId, group);
      await f.connection.dispatch([type === "dialogue_continue" ? next(group) : widget(group, group === 193 ? 0 : 5)]);
      const owner = {};
      f.sender.withChatboxOwner(owner, () => f.sender.sendChatboxInterface(group));
      const mounted = f.mount();
      h.tick(f);
      assert.ok(f.mount() === mounted);
      assert.ok(f.sender.getChatboxOwner() === owner);
    }
  });
}

test("Inventory with an occupied slot and Music leave the line usable, an answered text prompt retires it", async t => {
  const f = customer(t);
  await h.talk(f, f.keepa);
  const mounted = f.mount();
  assert.ok(f.player.getInventory().isSlotOccupied(0));
  await h.dispatch(f, widget(161, 62));
  await h.dispatch(f, widget(239, 15));
  assert.ok(f.mount() === mounted);
  await h.continueLine(f);
  assert.equal(f.mount().groupId, 231);
  let text;
  f.player.setEnteredSyntaxAction({ execute: value => { text = value; } });
  f.sender.sendEnterInputPrompt("Name");
  await f.connection.dispatch([{ type: "dialogue_input", value: "ok" }, next(231)]);
  f.connection.processTurnPackets();
  assert.equal(text, "ok");
  assert.equal(f.sender.getChatboxGroupId(), -1);
  await ask(f);
});

test("a player walking away cannot spend another player's prompt or answer their own later", async t => {
  const a = customer(t), b = customer(t);
  const old = await ask(a);
  await ask(b);
  await h.dispatch(a, { type: "move", worldX: 2417, worldY: 3816, modifierFlags: 0 });
  old.execute(5000);
  assert.equal(a.sender.getChatboxGroupId(), -1);
  assert.ok(!a.player.getEnteredAmountAction());
  await pay(b);
  await h.continueLine(b);
  assert.equal(b.sender.getVarbit(3312), 5);
  assert.equal(a.sender.getVarbit(3312), 0);
});

test("a native menu takes over from the tax menu and accepts its own answer", async t => {
  const f = customer(t);
  await ask(f);
  await h.dispatch(f, answer());
  for (let i = 0; i < 6 && h.shown(f)?.who !== "menu"; i++) await h.continueLine(f);
  assert.equal(h.shown(f).who, "menu");
  const reply = () => ({ type: "dialogue_continue", widgetId: (219 << 16) | 1, childIndex: 1 });
  await f.connection.dispatch([reply()]);
  const { OptionDialogue } = require("../dist/game/model/dialogues/entries/impl/OptionDialogue");
  let picked = 0;
  f.player.getDialogueManager().startDialogues(new h.core.DialogueChainBuilder()
    .add(new OptionDialogue(0, { executeOption: () => picked++ }, "One", "Two")));
  h.tick(f);
  assert.equal(picked, 0);
  await h.dispatch(f, reply());
  assert.equal(picked, 1);
});

for (const [name, packet] of [["Escape", { type: "interface_close" }],
  ["an emote", widget(216, 2)], ["the run orb", { type: "varp_transmit", varpId: 173, value: 1 }]]) {
  test(name + " retires a tax prompt and a new attempt still works", async t => {
    const f = customer(t), action = await ask(f);
    await h.dispatch(f, packet);
    action.execute(5000);
    assert.ok(!f.player.getEnteredAmountAction());
    assert.equal(f.sender.getChatboxGroupId(), -1);
    assert.equal(f.sender.getVarbit(3312), 0);
    await ask(f);
  });
}
