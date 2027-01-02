"use strict";

/**
 * Necrovarus's tomb in the Temple of Phasmatys, as the user's revision 242 capture plays it
 * (20261112T092603-5ab63b4, ticks 1642-1713):
 *
 * - The petition burned, Necrovarus drops the bone key on his own tile, on the
 *   Continue of the messagebox "In his rage, Necrovarus drops a key on the floor.": the player's
 *   alone for its whole 200 ticks (normal-world recordings, docs/quests/ghosts-ahoy/README.md).
 * - The tomb door (3656,3514,1) while locked: a Ghost disciple asks "What are you doing going
 *   in there?" (1668, 1675, 1682). The bone key on it: "You unlock the door." (spam, 1689),
 *   ahoy_templedoor_unlocked; the key is kept. Once unlocked it is a pass-through door
 *   (plugins/objects/Doors.plugin.js).
 * - The coffin: Open says "The coffin creaks open..." (1696), Search gives the robes in an item
 *   box then "Nothing interesting happens." (1699-1702), Close says "You close the coffin."
 *   (1705).
 */

const State = require("./State.GhostsAhoy");

const DOOR = Object.freeze({ x: 3656, y: 3514, z: 1 });
const PAGE = "Ghosts Ahoy";
const TOMB_VARIANT = "robes-of-necrovarus-entering-necrovarus-tomb";
/** "If the player attempts to use the door without the key (or ... did not use the key on the door):" */
const DISCIPLE_CONDITION = "8bTImV";
/** How far a Ghost disciple can be to speak (the capture's was about 6 tiles away). */
const DISCIPLE_RANGE = 16;

const MESSAGE = Object.freeze({
  UNLOCK: "You unlock the door.",
  ALREADY_UNLOCKED: "The door is already unlocked.", // Transcript:Ghosts Ahoy; not in the capture
  COFFIN_OPENS: "The coffin creaks open...",
  COFFIN_CLOSE: "You close the coffin.",
  ROBES: "You take the Robes of Necrovarus from the remains of his mortal body.",
  NOTHING: "Nothing interesting happens.",
});

let api;
let core;
let ids;
let quest;
let box;
let startTranscript;

const isDoor = (location) => location && location.x === DOOR.x && location.y === DOOR.y && location.z === DOOR.z;

function nearestDisciple(player) {
  const at = player.getLocation();
  let best = null;
  for (const npc of core.World.getNpcs?.() ?? []) {
    if (!npc || npc.getId?.() !== ids.GHOST_DISCIPLE) continue;
    const there = npc.getLocation();
    if (there.getZ() !== at.getZ()) continue;
    const distance = Math.max(Math.abs(there.getX() - at.getX()), Math.abs(there.getY() - at.getY()));
    if (distance <= DISCIPLE_RANGE && (!best || distance < best.distance)) best = { npc, distance };
  }
  return best?.npc ?? null;
}

/** The locked door: the disciple's warning. Unlocked, Doors passes the player through. */
function toggleDoor(request) {
  if (request.handled || !isDoor(request.location) || request.objectId !== ids.TOMB_DOOR) return;
  const { player } = request;
  if (State.get(player, State.VARBIT.TEMPLE_DOOR) === 1) return;
  request.handled = true;
  const disciple = nearestDisciple(player);
  startTranscript(api, player, ids.GHOST_DISCIPLE, PAGE, TOMB_VARIANT,
    (steps) => steps.find((step) => step?.id === DISCIPLE_CONDITION)?.steps ?? [], disciple);
}

function keyOnDoor(event) {
  const { player, itemId, location } = event;
  if (itemId !== ids.BONE_KEY || event.objectId !== ids.TOMB_DOOR || !isDoor(location)) return;
  event.handled = true;
  if (State.get(player, State.VARBIT.TEMPLE_DOOR) === 1) {
    player.sendMessage(MESSAGE.ALREADY_UNLOCKED);
    return;
  }
  player.getPacketSender().sendTypedMessage(core.ChatType.SPAM, MESSAGE.UNLOCK);
  State.set(player, State.VARBIT.TEMPLE_DOOR, 1);
}

function replaceLoc(object, id) {
  const { GameObject, Location, ObjectManager } = core;
  const location = object.getLocation();
  ObjectManager.deregister(object, true);
  ObjectManager.register(new GameObject(id, new Location(location.getX(), location.getY(), location.getZ()),
    object.getType(), object.getFace(), object.getPrivateArea?.() ?? null), true);
}

function openCoffin(event) {
  if (event.objectId !== ids.COFFIN) return false;
  const { player, object } = event;
  player.sendMessage(MESSAGE.COFFIN_OPENS);
  core.Sounds.sendSound(player, new core.Sound(54, 1, 0, 0));
  replaceLoc(object, ids.COFFIN_OPEN);
  return true;
}

function closeCoffin(event) {
  if (event.objectId !== ids.COFFIN_OPEN) return false;
  const { player, object } = event;
  player.getPacketSender().sendTypedMessage(core.ChatType.SPAM, MESSAGE.COFFIN_CLOSE);
  core.Sounds.sendSound(player, new core.Sound(53, 1, 0, 0));
  replaceLoc(object, ids.COFFIN);
  return true;
}

/** Ours: no robes to take (held, handed in, or before the crone asks for them) is the same tail line. */
function searchCoffin(event) {
  if (event.objectId !== ids.COFFIN_OPEN) return false;
  const { player } = event;
  const wanted = quest.getStage(player) >= quest.STAGE.CRONE_HELP && !quest.isComplete(player)
    && player.getInventory().getAmount(ids.MYSTICAL_ROBES) === 0
    && State.get(player, State.VARBIT.GIVEN_ROBES) !== 1;
  if (!wanted) {
    player.sendMessage(MESSAGE.NOTHING);
    return true;
  }
  player.getInventory().adds(ids.MYSTICAL_ROBES, 1);
  box.item(player, ids.MYSTICAL_ROBES, MESSAGE.ROBES, () => player.sendMessage(MESSAGE.NOTHING));
  return true;
}

/** The petition is burned and its key hasn't fallen yet: from the burning's box to the key's Continue. Saved, as the petition is gone. */
const KEY_OWED_ATTRIBUTE = "ghosts-ahoy:bone-key-owed";
const KEY_TICKS = 200;
const MESSAGE_BOX = 229;

const owesKey = (player) => player.getAttribute(KEY_OWED_ATTRIBUTE) === 1;
const oweBoneKey = (player) => player.setAttribute(KEY_OWED_ATTRIBUTE, 1);

/** The bone key falls once: on Necrovarus's tile (both recordings), or at the player's feet when they leave the talk. */
function dropBoneKey(player, npc = null) {
  if (!owesKey(player)) return;
  player.setAttribute(KEY_OWED_ATTRIBUTE, 0);
  const at = (npc ?? player).getLocation();
  api.getItemOnGroundManager().registerLocation(player, new core.Item(ids.BONE_KEY, 1),
    new core.Location(at.getX(), at.getY(), at.getZ()), player.getPrivateArea(), { goesGlobal: false, despawnDelay: KEY_TICKS });
}

/**
 * Ours: a player who walks off, teleports or dies with either box up still gets the key; it can't be had again. One who is
 * leaving the world has it in the pack: a logout closes the chat first, and the floor is not saved.
 */
function chatClosed({ player, interfaceId }) {
  if (interfaceId !== MESSAGE_BOX) return;
  if (player.isLeavingWorld() || player.isQueuedToLeave()) leave({ player });
  else if (!waitingForRoom.has(player)) dropBoneKey(player);
}

/** Into the pack. With no room it stays owed: a login gives it once there is room, or the box's Continue if a stop is called off. */
function leave({ player }) {
  if (!owesKey(player) || player.getInventory().getFreeSlots() === 0) return;
  player.setAttribute(KEY_OWED_ATTRIBUTE, 0);
  player.getInventory().adds(ids.BONE_KEY, 1);
}

/** A server stop runs no logout hook. */
function serverStops() {
  for (const player of core.World.getPlayers()) if (player) leave({ player });
}

/** Players owed the key since their login: no box is up for it, so closing some other one doesn't drop it. */
const waitingForRoom = new WeakSet();

/** A key still owed at login comes into the pack, as soon as it has room. Never on the floor, which a logout or a stop would lose. */
function login({ player }) {
  leave({ player });
  if (!owesKey(player)) return;
  const { Task, TaskManager } = core;
  waitingForRoom.add(player);
  TaskManager.submit(new (class BoneKeyTask extends Task {
    execute() {
      if (!player.isFinishingDeath() && !player.isQueuedToLeave()) leave({ player });
      if (owesKey(player)) return;
      waitingForRoom.delete(player);
      this.stop();
    }
  })(1, player));
}

function attach(registry, shared) {
  api = registry;
  core = registry.core;
  ({ ids, quest, box } = shared);
  ({ startTranscript } = require("../QuestRuntime"));
  api.persistAttribute(KEY_OWED_ATTRIBUTE, 0);
  api.onServerShutdown(serverStops);
}

module.exports = { attach, toggleDoor, keyOnDoor, openCoffin, closeCoffin, searchCoffin, oweBoneKey, dropBoneKey, chatClosed, leave, login, DOOR, MESSAGE };
