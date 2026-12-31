/**
 * Temple Trekking: what the units share - the plugin api, the data from
 * plugins/minigames/data/temple-trekking.json, tick timing, the captured fade, the saved
 * attributes and the dialogue helpers.
 */
const { restoreSideTabs } = require("../../quests/QuestScenes");
const ScopedTalks = require("../../world/ScopedTalks");
const fs = require("fs");
const path = require("path");

/** Points of each reward token the player holds, by token item id, oldest first. */
const TOKEN_POINTS_ATTRIBUTE = "temple-trekking:token-points";
/** The followers' shared backpack (Wiki: it serves every follower): [{ id, amount }]. */
const PACK_ATTRIBUTE = "temple-trekking:follower-pack";
/** Where a player who logs out mid-trek comes back: the trek's start. */
const RETURN_ATTRIBUTE = "temple-trekking:return";

const OVERLAY_ATMOSPHERE_UID = (161 << 16) | 1;
const FADE_OVERLAY = 174;
const FADE_SCRIPT = 948;
const FADE_CYCLES = 50;
const MINIMAP_OFF = 2;
const MINIMAP_TREK = 3;

/** Toplevel side tabs: live closes these while the map plays and reopens them in a room. */
const TOPLEVEL = 161;
const COMBAT_TAB = 76;
const MAGIC_TAB = 82;
const HIDDEN_TABS = [[77, 320], [78, 629], [79, 149], [80, 387], [81, 541], [87, 116], [88, 216]];

let api = null;
let core = null;
let data = null;
let NpcLine, PlayerLine;
const npcIds = {};

/** Set once by the plugin before any unit attaches. */
function init(pluginApi) {
  api = pluginApi;
  core = pluginApi.core;
  if (core.NpcDialogue) NpcLine = trackedLine(core.NpcDialogue);
  if (core.PlayerDialogue) PlayerLine = trackedLine(core.PlayerDialogue);
  data = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "data", "temple-trekking.json"), "utf8"));
  for (const follower of data.followers) npcIds[follower.id] = follower;
}

/** Runs `action` `ticks` ticks from now (at least one). */
function later(ticks, action) {
  const { Task, TaskManager } = core;
  TaskManager.submit(new (class extends Task {
    constructor() {
      super(Math.max(1, ticks), null, false);
    }
    execute() {
      this.stop();
      action();
    }
  })());
}

const toLocation = ([x, y, z]) => new core.Location(x, y, z ?? 0);

function present(player) {
  return !ScopedTalks.gone(player) && !player.isLeavingWorld?.() && player.getDisconnectSource() == null;
}

function available(player) {
  const sender = player.getPacketSender();
  return present(player)
    && !player.getDialogueManager().isActive() && sender.getChatboxGroupId() < 0 && !sender.hasInputPrompt();
}

/** Route and reward buttons belong to one opening of a main window, even across a Play redraw. */
const MAIN = (161 << 16) | 16;

function openWindow(player, group) {
  const sender = player.getPacketSender();
  sender.sendInterface(group);
  return {
    ...position(player), group, mount: sender.getSubInterfaceAt(MAIN), opens: sender.getInterruptibleInterfaceOpens(),
  };
}

function position(player) {
  return {
    tile: player.getLocation().clone(), area: player.getPrivateArea(),
    serial: player.getTeleportSerial(), starts: player.getTeleportStarts(),
    forced: player.getForceMovementGeneration(), blocked: player.getMovementQueue().getBlockMovementGeneration(),
    busy: player.getPacketSender().getBusyWrites(),
  };
}

function ownsWindow(player, window) {
  return window && player.getInterfaceId() === window.group
    && player.getPacketSender().getSubInterfaceAt(MAIN) === window.mount
    && (!window.mount || window.mount.groupId === window.group);
}

function currentWindow(player, window) {
  return ownsWindow(player, window) && available(player)
    && window.opens === player.getPacketSender().getInterruptibleInterfaceOpens() && samePlace(player, window);
}

function samePlace(player, window) {
  return window.tile.equals(player.getLocation()) && window.area === player.getPrivateArea()
    && window.serial === player.getTeleportSerial() && window.starts === player.getTeleportStarts()
    && window.forced === player.getForceMovementGeneration()
    && window.blocked === player.getMovementQueue().getBlockMovementGeneration()
    && window.busy === player.getPacketSender().getBusyWrites();
}

function closeWindow(player, window) {
  if (!ownsWindow(player, window)) return false;
  if (window.mount) player.getPacketSender().closeSubInterfaceMount(window.mount);
  player.setInterfaceId(-1);
  return true;
}

function unusedSlot(slot) {
  return slot == null || slot === -1 || slot === 65535;
}

// NetworkBuilder passes widgetId as buttonId alongside the split group and child.
// Dialogue continues have no opId. Neither they nor a queued click on a prior mount can select.
function button(event, window, indexed = false) {
  return event.opId === 1 && event.buttonId >>> 16 === event.groupId && (event.buttonId & 0xffff) === event.childId
    && (indexed || unusedSlot(event.slot))
    && (event.clickedMount === undefined || event.clickedMount === (window.mount ?? null));
}

/** Copy the queue before changing inventory. Older saves may store decimal strings. */
function tokenQueue(player, token) {
  const saved = player.getAttribute(TOKEN_POINTS_ATTRIBUTE) ?? {};
  if (typeof saved !== "object" || Array.isArray(saved)) return null;
  const queue = Object.hasOwn(saved, token) ? saved[token] : [];
  if (!Array.isArray(queue)) return null;
  for (const value of queue) {
    if (typeof value !== "number" && !(typeof value === "string" && /^\d+$/.test(value))) return null;
    const points = Number(value);
    if (!Number.isInteger(points) || points < data.points.min || points > data.points.max) return null;
  }
  return { ...saved, [token]: [...queue] };
}

function varbit(player, name, value) {
  player.getPacketSender().sendVarbit(data.varbits[name], value);
}

/** The follower varp as live sends it: the npc id over its index. */
function followerVarp(player, npc) {
  const value = npc ? ((npc.getId() << 16) | npc.getIndex()) : -1;
  player.getPacketSender().sendConfig(data.varps.followerNpc, value);
}

function fade(player, out) {
  const args = out ? [0, 255, 0, 0, FADE_CYCLES] : [0, 0, 0, 255, FADE_CYCLES];
  return player.getPacketSender().mountSubInterface(OVERLAY_ATMOSPHERE_UID, FADE_OVERLAY, 1, {
    postScripts: [{ scriptId: FADE_SCRIPT, args }],
  });
}

function closeFade(player, mount) {
  if (mount) player.getPacketSender().closeSubInterfaceMount(mount);
}

function minimap(player, state) {
  varbit(player, "minimap_state", state === "off" ? MINIMAP_OFF : state === "trek" ? MINIMAP_TREK : 0);
}

function sound(player, id) {
  player.getPacketSender().sendSound(id, 1, 0);
}

function jingle(player, name) {
  player.getPacketSender().sendJingle(data.jingles[name], 0);
}

function song(player, name) {
  player.getPacketSender().sendSong(data.songs[name]);
}

function hideTabs(player) {
  const sender = player.getPacketSender();
  for (const slot of [COMBAT_TAB, MAGIC_TAB, ...HIDDEN_TABS.map(([tab]) => tab)]) {
    sender.closeSubInterface((TOPLEVEL << 16) | slot);
  }
}

function restoreTabs(player) {
  restoreSideTabs(player, [COMBAT_TAB, MAGIC_TAB, ...HIDDEN_TABS.map(([slot]) => slot)], api);
}

function questComplete(player, key) {
  const request = { player, key, complete: null };
  api.emitCustomEvent("quest:is-complete", request);
  return request.complete === true;
}

const follower = (npcId) => npcIds[npcId] ?? null;

/**
 * A chain of chatbox lines: ["npc", npcId, text] or ["player", text], then `onEnd` (if any)
 * once the last is continued. Without `onEnd` the chatbox closes after the last line.
 */
function chat(player, lines, onEnd = null, cancel = null) {
  const { ActionDialogue, DialogueChainBuilder, EndDialogue } = core;
  const builder = new DialogueChainBuilder();
  let index = 0;
  for (const line of lines) {
    if (line[0] === "npc") builder.add(new NpcLine(index++, line[1], line[2]));
    else builder.add(new PlayerLine(index++, line[1]));
  }
  retireTalk({ player });
  if (!onEnd) {
    builder.add(new EndDialogue(index));
    player.getDialogueManager().startDialogues(builder);
    return;
  }
  const talk = { ...position(player), cancel, main: player.getPacketSender().getSubInterfaceAt(MAIN) };
  builder.add(new ActionDialogue(index, { execute() {
    if (talks.get(player) !== talk) return;
    const complete = currentTalk(player, talk);
    if (complete) talk.cancel = null;
    retireTalk({ player });
    if (complete) onEnd();
  } }));
  talks.set(player, talk);
  player.getDialogueManager().startDialogues(builder, talk);
  // A replacement or a walk can dismiss a line without sending a continuation.
  if (talks.get(player) !== talk) return;
  talk.watch = new (class extends core.Task {
    constructor() { super(1, talk, false); }
    execute() {
      if (talks.get(player) !== talk) this.stop();
      else if (!currentTalk(player, talk)) retireTalk({ player });
    }
  })();
  core.TaskManager.submit(talk.watch);
}

const PLAYER_CHAT = 217;
const NPC_CHAT = 231;
const CONTINUE = 5;
const CHAT = (162 << 16) | 568;
const talks = new Map();
const linesSeen = new WeakSet();

// Both advance and Play call send synchronously. A queued packet can outlive
// even a callback-free line replaced before the next world tick.
function trackedLine(Base) {
  return class extends Base {
    send(player) {
      const talk = talks.get(player);
      if (talk && !samePlace(player, talk)) return retireTalk({ player });
      super.send(player);
      const mount = player.getPacketSender().getSubInterfaceAt(CHAT);
      if (mount) linesSeen.add(mount);
      if (talk) talk.mount = mount;
    }
  };
}

function currentTalk(player, talk) {
  const sender = player.getPacketSender();
  const mount = sender.getSubInterfaceAt(CHAT);
  if (!mount || player.getDialogueManager().getOwner() !== talk || sender.getChatboxOwner() !== talk
      || mount.groupId !== sender.getChatboxGroupId()) return false;
  return mount === talk.mount && present(player) && samePlace(player, talk) && !sender.hasInputPrompt()
    && sender.getSubInterfaceAt(MAIN) === talk.main;
}

function retireTalk({ player }) {
  const talk = talks.get(player);
  if (!talk) return;
  talks.delete(player);
  talk.watch?.stop();
  player.getPacketSender().closeChatboxFor(talk, talk.mount);
  if (player.getDialogueManager().getOwner() === talk) player.getDialogueManager().reset();
  talk.cancel?.();
}

function checkLine(input) {
  const { player, packet, clickedMount } = input;
  const group = packet.type === "widget_action" ? packet.groupId
    : packet.type === "dialogue_continue" ? packet.widgetId >>> 16 : -1;
  if (group !== PLAYER_CHAT && group !== NPC_CHAT) return;
  const talk = talks.get(player);
  const mount = player.getPacketSender().getSubInterfaceAt(CHAT);
  if (linesSeen.has(clickedMount) && clickedMount !== mount) input.handled = true;
  if (!linesSeen.has(mount)) return;
  if (talk && !currentTalk(player, talk)) {
    retireTalk({ player });
    input.handled = true;
  }
  if (input.handled) return;
  const widget = packet.type === "widget_action";
  const id = (group << 16) | CONTINUE;
  if (group !== mount.groupId || (clickedMount !== undefined && clickedMount !== mount)
      || (packet.widgetId !== undefined && packet.widgetId !== id)
      || (packet.groupId !== undefined && packet.groupId !== group)
      || ((widget || packet.childId !== undefined) && packet.childId !== CONTINUE)
      || !unusedSlot(packet.childIndex) || !unusedSlot(packet.slot)
      || (widget && packet.buttonNum !== undefined && packet.buttonNum !== 1)) {
    input.handled = true;
    return;
  }
  // Widget ops otherwise fall through to option selection, dismissing the line.
  if (widget) {
    input.handled = true;
    player.getDialogueManager().handleResume(id, -1);
  }
}

function attachTalks(api) {
  api.onCustomEvent("player:input", checkLine);
  api.onCustomEvent("gameframe:ready", ({ player }) => {
    const talk = talks.get(player);
    if (talk && !currentTalk(player, talk)) retireTalk({ player });
  });
  api.onPlayerDeath(retireTalk);
  api.onPlayerDisconnect(retireTalk);
  api.onPlayerLogout(retireTalk);
  api.onServerShutdown(() => {
    for (const player of talks.keys()) retireTalk({ player });
  });
}

/** Closes the finished chat, then carries on (another chat, a choice or the map). */
function then(player, action) {
  closeChat(player);
  action();
}

/** A chatbox choice: options are [text, action] pairs. */
function choose(player, title, options) {
  api.sendMultiChatboxPrompt(player, title, ...options.flatMap(([text, action]) => [text, () => action()]));
}

function statement(player, text, onEnd = null) {
  const { ActionDialogue, DialogueChainBuilder, EndDialogue, StatementDialogue } = core;
  const builder = new DialogueChainBuilder().add(new StatementDialogue(0, text));
  builder.add(onEnd ? new ActionDialogue(1, { execute: () => then(player, onEnd) }) : new EndDialogue(1));
  player.getDialogueManager().startDialogues(builder);
}

function itemStatement(player, itemId, text, onEnd = null) {
  const { ActionDialogue, DialogueChainBuilder, EndDialogue, ItemStatementDialogue } = core;
  const builder = new DialogueChainBuilder().add(new ItemStatementDialogue(0, itemId, text));
  builder.add(onEnd ? new ActionDialogue(1, { execute: () => then(player, onEnd) }) : new EndDialogue(1));
  player.getDialogueManager().startDialogues(builder);
}

function closeChat(player) {
  player.getDialogueManager().reset();
  player.getPacketSender().sendInterfaceRemoval();
}

const randomInt = (low, high) => low + Math.floor(Math.random() * (high - low + 1));
const randomOf = (list) => list[Math.floor(Math.random() * list.length)];

function weighted(entries) {
  const total = entries.reduce((sum, [, weight]) => sum + weight, 0);
  let roll = Math.random() * total;
  for (const [value, weight] of entries) {
    roll -= weight;
    if (roll < 0) return value;
  }
  return entries[entries.length - 1]?.[0] ?? null;
}

module.exports = {
  init,
  attachTalks,
  position,
  samePlace,
  present,
  available,
  openWindow,
  MAIN,
  ownsWindow,
  currentWindow,
  closeWindow,
  button,
  later,
  toLocation,
  varbit,
  followerVarp,
  fade,
  closeFade,
  minimap,
  sound,
  jingle,
  song,
  hideTabs,
  restoreTabs,
  questComplete,
  follower,
  chat,
  choose,
  statement,
  itemStatement,
  closeChat,
  randomInt,
  randomOf,
  weighted,
  tokenQueue,
  OVERLAY_ATMOSPHERE_UID,
  CHAT,
  TOKEN_POINTS_ATTRIBUTE,
  PACK_ATTRIBUTE,
  RETURN_ATTRIBUTE,
  get api() {
    return api;
  },
  get core() {
    return core;
  },
  get data() {
    return data;
  },
};
