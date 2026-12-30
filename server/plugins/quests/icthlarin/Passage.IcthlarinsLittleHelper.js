"use strict";

const { gone } = require("../../world/ScopedTalks");
const { tileOf } = require("../../world/LastClick");
const CHATBOX = (162 << 16) | 568;
const PRAYER_BOOK = 541;
const MODAL = new Set([0, 3]);

/** A conversation and the short hold it hands off to each own their chatbox. */
function createPassage(api, common) {
  const { Task, TaskManager, CacheDefinitions } = api.core;
  const active = new Map();

  function checkpoint(job) {
    const { player } = job;
    job.from = tileOf(player);
    job.area = player.getPrivateArea();
    job.serial = player.getTeleportSerial();
  }

  function end(job) {
    const { player, owner, mount } = job;
    if (active.get(player) !== job) return;
    active.delete(player);
    const out = player.getPacketSender();
    if (owner) out.closeChatboxFor(owner, mount);
    job.cancel?.();
    job.release?.();
  }

  function valid(job) {
    const { player, owner } = job;
    if (active.get(player) !== job) return false;
    const out = player.getPacketSender(), mount = out.getSubInterfaceAt(CHATBOX);
    if (!gone(player) && !player.isLoggingOut() && player.getTeleportStarts() === job.starts
      && player.getTeleportSerial() === job.serial && job.from.equals(player.getLocation()) && player.getPrivateArea() === job.area
      && player.getMovementQueue().getBlockMovementGeneration() === job.generation
      && player.getInterfaceOpens() === job.windows && player.getInterfaceId() < 0
      && !out.isBusyModal() && !out.hasInputPrompt() && out.getChatboxOwner() === owner
      && mount?.groupId === out.getChatboxGroupId()
      && !out.getOpenSubInterfaces().some(m => m.targetUid !== CHATBOX && MODAL.has(m.type))
      && (!job.ready || job.ready())) {
      job.mount = mount;
      return true;
    }
    end(job);
    return false;
  }

  function watch(job) {
    const { player } = job;
    checkpoint(job);
    job.windows = player.getInterfaceOpens();
    job.starts = player.getTeleportStarts();
    job.generation = player.getMovementQueue().getBlockMovementGeneration();
    job.mount = player.getPacketSender().getSubInterfaceAt(CHATBOX);
    active.set(player, job);
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, job, false); }
      execute() {
        if (valid(job)) job.advance?.();
        if (active.get(player) !== job) this.stop();
      }
      stop() { end(job); super.stop(); }
    })());
  }

  function retire({ player }) {
    const job = active.get(player);
    if (job) end(job);
  }

  function play(player, npcId, variant, npc = null, ready = null) {
    retire({ player });
    if (gone(player) || player.getMovementQueue().isMovementBlocked()) return false;
    const job = { player, ready };
    const request = { player, npcId, npc, exact: true, variant: { page: common.PAGE, variant },
      beforeSelect: () => valid(job) };
    api.emitCustomEvent("npc-dialogue:start", request);
    if (!request.handled) return false;
    job.owner = player.getPacketSender().getChatboxOwner();
    job.cancel = request.cancel;
    if (job.owner) watch(job);
    return true;
  }

  function input(event) {
    const { player, packet } = event, job = active.get(player);
    if (!job) return;
    const out = player.getPacketSender();
    if (packet.type === "dialogue_input" || packet.type === "dialogue_amount") {
      if (out.hasInputPrompt()) end(job);
      return;
    }
    // QuestScenes holds ordinary input for the entire ceremony, including both blank boxes.
    if (job.holdSceneClicks && packet.type !== "dialogue_continue") return;
    // Ground and Wanderer clicks during the blackout leave the arrival intact (3335, 1626).
    if (job.advance && (packet.type === "move" || packet.type === "npc_option") && valid(job)) {
      event.handled = true;
      return;
    }
    if (packet.type === "move" || packet.type === "interface_close" || packet.type === "emote"
      || (packet.type === "widget_action" && (packet.groupId === PRAYER_BOOK
        || packet.widgetId === CacheDefinitions.getComponentId("orbs:prayerbutton")))) {
      end(job);
      return;
    }
    if (packet.type !== "dialogue_continue") return;
    const own = out.getChatboxOwner() === job.owner && packet.widgetId >>> 16 === out.getChatboxGroupId();
    if ((!valid(job) || job.advance) && own) event.handled = true;
  }

  function clicked(event) {
    const { player, clickedMount, groupId } = event, job = active.get(player);
    if (!job || clickedMount === undefined) return;
    const out = player.getPacketSender();
    if (out.getChatboxOwner() === job.owner && groupId === out.getChatboxGroupId()
      && clickedMount !== out.getSubInterfaceAt(CHATBOX)) event.handled = true;
  }

  function opened({ player, type, targetUid }) {
    const job = active.get(player);
    if (job && !job.presenting && MODAL.has(type) && (targetUid !== CHATBOX || player.getPacketSender().getChatboxOwner() !== job.owner)) end(job);
  }

  function shutdown() {
    for (const job of active.values()) end(job);
  }

  api.onInterfaceActionClick(clicked);
  api.onCustomEvent("player:input", input);
  api.onCustomEvent("interface:opened", opened);
  api.onCustomEvent("player:death-began", retire);
  api.onPlayerLogout(retire);
  api.onServerShutdown(shutdown);
  return { play, watch, checkpoint, end, retire };
}

module.exports = { createPassage };
