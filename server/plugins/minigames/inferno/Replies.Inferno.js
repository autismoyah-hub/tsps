"use strict";

// Only the native pages sent by this activity. Dialogue.redisplay calls send again
// when Play rebuilds the frame, so each presentation has its own identity.
const { gone } = require("../../world/ScopedTalks");
const CHAT = (162 << 16) | 568;
const NPC = 231, PLAYER = 217, STATEMENT = 229, ITEM = 193, DOUBLE_ITEM = 11;
const buttons = new Map([[NPC, 5], [PLAYER, 5], [STATEMENT, 4], [ITEM, 0], [DOUBLE_ITEM, 4]]);
const retired = new WeakSet();
const pages = new WeakMap();
let bank;

function uninterrupted(player) {
  const queue = player.getMovementQueue(), sender = player.getPacketSender();
  const serial = player.getTeleportSerial(), starts = player.getTeleportStarts();
  const generation = queue.getBlockMovementGeneration(), busy = sender.getBusyWrites();
  const opens = player.getInterfaceOpens();
  return () => !gone(player) && !player.isLeavingWorld?.() && !queue.isMovementBlocked() && !sender.isBusyModal()
    && player.getInterfaceId() !== bank && player.getInterfaceOpens() === opens
    && player.getTeleportSerial() === serial && player.getTeleportStarts() === starts
    && queue.getBlockMovementGeneration() === generation && sender.getBusyWrites() === busy;
}

function remember(player, entry) {
  const sender = player.getPacketSender(), mount = sender.getSubInterfaceAt(CHAT);
  if (!mount || !buttons.has(mount.groupId)) return;
  const previous = pages.get(player);
  if (previous) retired.add(previous.mount);
  const valid = previous?.entry === entry ? previous.valid : uninterrupted(player);
  pages.set(player, { entry, mount, valid });
}

function page(entry) {
  const send = entry.send;
  entry.send = function present(player) {
    send.call(this, player);
    remember(player, this);
  };
  return entry;
}

function line(event) {
  if (event.definition?.getName?.() !== "TzHaar-Ket-Keh") return;
  const before = event.onPage;
  event.onPage = (entry) => {
    before?.(entry);
    page(entry);
  };
}

function retire({ player }) {
  const current = pages.get(player);
  if (!current) return;
  retired.add(current.mount);
  pages.delete(player);
}

function input(event) {
  const { player, packet, clickedMount } = event;
  if (packet.type !== "dialogue_continue" && packet.type !== "widget_action") return;
  const packed = packet.widgetId >>> 16;
  if (!buttons.has(packed) && !buttons.has(packet.groupId)) return;
  if (retired.has(clickedMount)) {
    event.handled = true;
    return;
  }
  const current = pages.get(player);
  if (!current) return;
  const { mount, entry } = current, sender = player.getPacketSender();
  if (mount.groupId !== packed && mount.groupId !== packet.groupId) return;
  const manager = player.getDialogueManager();
  if (sender.getSubInterfaceAt(CHAT) !== mount || manager.getCurrent() !== entry) {
    retire({ player });
    if (clickedMount === mount) event.handled = true;
    return;
  }
  event.handled = true;
  if (clickedMount !== undefined && clickedMount !== mount) return;
  const child = buttons.get(mount.groupId);
  if (packed !== mount.groupId || (packet.widgetId & 0xffff) !== child) return;
  if (packet.type === "widget_action" && (packet.groupId !== packed || packet.childId !== child
      || packet.buttonNum !== 1 || packet.slot !== -1)) return;
  if (!current.valid()) return;
  manager.handleResume(packet.widgetId, packet.childIndex ?? -1);
}

function attach(api) {
  bank = api.core.Bank.MAIN_INTERFACE_ID;
  api.onCustomEvent("npc-dialogue:line", line);
  api.onCustomEvent("player:input", input);
  api.onPlayerDeath(retire);
  api.onPlayerLogout(retire);
}

module.exports = { attach, page, retire, uninterrupted };
