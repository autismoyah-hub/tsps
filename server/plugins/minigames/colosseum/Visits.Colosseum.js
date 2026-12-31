"use strict";

const { gone } = require("../../world/ScopedTalks");

const CHAT = (162 << 16) | 568;
const MAIN = (161 << 16) | 16;
const STATEMENT = (229 << 16) | 4;
const LINES = new Set([229, 231, 217, 193]);
const mounts = new WeakSet();
const amounts = new WeakSet();
const chats = new WeakMap();
const screens = new WeakMap();
let shutdown = 0;

// A completed or cancelled move still interrupts an outstanding decision.
function checkpoint(player) {
  const queue = player.getMovementQueue();
  const starts = player.getTeleportStarts?.(), opens = player.getInterfaceOpens?.();
  const serial = player.getTeleportSerial?.(), force = player.getForceMovementGeneration?.();
  const block = queue.getBlockMovementGeneration?.(), generation = shutdown;
  const from = player.getLocation().clone();
  return () => generation === shutdown && !gone(player) && !player.isLeavingWorld?.()
    && player.getTeleportStarts?.() === starts && player.getInterfaceOpens?.() === opens
    && !queue.isMovementBlocked?.() && queue.getBlockMovementGeneration?.() === block
    && player.getForceMovementGeneration?.() === force && player.getTeleportSerial?.() === serial
    && from.equals(player.getLocation());
}

function screen(run, group, items) {
  const { player } = run;
  const mount = player.getPacketSender().getSubInterfaceAt?.(MAIN);
  if (mount && mount.groupId === group) mounts.add(mount);
  const visit = { run, group, items, mount, alive: checkpoint(player), busy: player.getPacketSender().getBusyWrites?.() };
  screens.set(player, visit);
  return visit;
}

function owns(run, group) {
  if (!run) return false;
  const { player } = run, visit = screens.get(player);
  return visit?.run === run && visit.group === group && player.getInterfaceId() === group
    && (!visit.mount || visit.mount.groupId === group)
    && player.getPacketSender().getSubInterfaceAt?.(MAIN) === visit.mount;
}

function current(run, group, visit = screens.get(run?.player)) {
  return owns(run, group) && screens.get(run.player) === visit && !run.dying && visit.alive()
    && visit.busy === run.player.getPacketSender().getBusyWrites?.();
}

function close(run, group) {
  if (!owns(run, group)) return;
  const sender = run.player.getPacketSender();
  const visit = screens.get(run.player);
  if (sender.getBusyWrites?.() !== visit.busy) sender.holdBusyModal(() => sender.sendInterfaceRemoval());
  else sender.sendInterfaceRemoval();
}

function forget(run) {
  if (screens.get(run.player)?.run === run) screens.delete(run.player);
}

function remember({ player }) {
  const chat = chats.get(player);
  if (!chat) return;
  const sender = player.getPacketSender();
  if (sender.getChatboxOwner?.() !== chat.owner) return;
  const mount = sender.getSubInterfaceAt(CHAT);
  if (!LINES.has(mount?.groupId)) return;
  mounts.add(mount);
  chat.mount = mount;
}

function dialogue(player, owner, alive) {
  chats.set(player, { owner, alive });
  remember({ player });
}

function input(event) {
  const { player, packet, clickedMount, clickedAmount } = event;
  if (event.handled) return;
  if (packet.type === "dialogue_amount" && "clickedAmount" in event) {
    const action = player.getEnteredAmountAction();
    if (action !== clickedAmount && (amounts.has(action) || amounts.has(clickedAmount))) event.handled = true;
    return;
  }
  if (packet.type !== "widget_action" && packet.type !== "dialogue_continue") return;
  const packed = packet.widgetId >>> 16;
  const group = packet.groupId ?? packed;
  const chat = chats.get(player), screen = screens.get(player);
  if (!chat && !screen && !mounts.has(clickedMount)) return;
  const sender = player.getPacketSender();
  const line = sender.getSubInterfaceAt(CHAT), modal = sender.getSubInterfaceAt(MAIN);
  const matches = (mount) => mount && (mount.groupId === packed || mount.groupId === group);
  const live = matches(line) ? line : matches(modal) ? modal : null;
  if (mounts.has(clickedMount) && clickedMount !== live) {
    event.handled = true;
    return;
  }
  if (!mounts.has(live)) return;
  if ((clickedMount !== undefined && clickedMount !== live) || group !== packed
      || (packet.childId != null && packet.childId !== (packet.widgetId & 65535))) {
    event.handled = true;
    return;
  }
  if (live === modal) {
    if (screen?.mount !== live || !current(screen.run, screen.group)
        || (packet.type === "widget_action" && packet.widgetId !== screen.items && packet.slot != null && packet.slot !== -1)) {
      event.handled = true;
    }
    return;
  }
  if (chat?.mount !== live || sender.getChatboxOwner() !== chat.owner || !chat.alive()
      || player.getInterfaceId() >= 0) {
    event.handled = true;
    return;
  }
  if ((group === 229 && packet.widgetId !== STATEMENT)
      || (packet.type === "widget_action" ? packet.slot : packet.childIndex) !== -1) {
    event.handled = true;
    return;
  }
  if (packet.type === "widget_action") {
    event.handled = true;
    player.getDialogueManager().handleResume(packet.widgetId, packet.slot);
  }
}

function invalidate() {
  shutdown++;
}

function register(api) {
  api.onCustomEvent("player:input", input);
  api.onCustomEvent("interface:opened", remember);
  api.onCustomEvent("gameframe:ready", remember);
  api.onServerShutdown(invalidate);
}

module.exports = { register, checkpoint, screen, current, close, forget, dialogue, amounts, visit: (player) => screens.get(player) };
