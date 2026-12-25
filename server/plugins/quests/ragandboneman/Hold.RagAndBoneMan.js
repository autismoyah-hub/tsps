/**
 * Rag and Bone Man: a talk of the quests ends when the player is taken out of it (moved elsewhere by a teleport or
 * `moveTo`, dead, on the way out with a teleport or on a forced move), or when another chatbox has come in its place. The
 * line, box or menu still open then goes on to nothing: no line, no bone, no stage, no reward, no shop. A walk closes the
 * chat by itself. Ours: no public recording continues such a line.
 *
 * Every talk here has an owner of its own, the Wiki's pages for Fortunato and for Bone Voyage's Odd Old Man too, so only
 * its own chatbox is closed (`closeChatboxFor`). Whatever has come over it stays, and answers its own continue.
 */
const { taken } = require("../../world/Landing");

/** The page the quests' own talks name in their events (`playing`): their words are not the Wiki's. */
const PAGE = "Rag and Bone Man (recorded)";

/**
 * A talk's `startedOn`, one object for all its events -> { serial, owner, cancel }: the player's teleports as it began,
 * whose chatboxes are its own, and what ends it.
 */
const talks = new WeakMap();
/** Each player's latest talk here. */
const latest = new WeakMap();
/** The talk being started, until its first event names it. */
let opening = null;

const serialOf = (player) => player.getTeleportSerial?.();

/** Whether nothing has taken the player away since `serial`, or is taking them: a forced move only counts its teleport as it lands. */
const stillHere = (player, serial) => !taken(player) && player.getForceMovement?.() == null && serialOf(player) === serial;

/** The talk of an event, or null for one that isn't of these quests. */
function talkOf({ startedOn }) {
  if (!startedOn) return null;
  if (opening && !talks.has(startedOn)) {
    talks.set(startedOn, opening);
    opening = null;
  }
  return talks.get(startedOn) ?? null;
}

/** Whether another chatbox, with an owner or without, has come over the talk's. */
function covered(player, { owner }) {
  const sender = player.getPacketSender();
  return owner !== undefined && sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== owner;
}

/** Ends the talk: the runner's own cancel is `closeChatboxFor(owner)`, and a reset of the dialogue while it is this talk's. */
const end = (talk) => void talk.cancel?.();

function holds(player, talk) {
  if (!covered(player, talk) && stillHere(player, talk.serial)) return true;
  end(talk);
  return false;
}

/** Whether the event's talk goes on; it is ended here when it doesn't. Asked at every line, choice and step. */
function goesOn(event) {
  const talk = talkOf(event);
  return !talk || holds(event.player, talk);
}

/** Ends the event's talk for what takes its place on the same tick; false when it was already over. */
function finish(event) {
  const talk = talkOf(event);
  if (!talk || !holds(event.player, talk)) return false;
  end(talk);
  return true;
}

/**
 * Every continue, before the dialogue manager has it. A talk that is over ends here, so the continue of a lone box over it
 * closes that box instead of being spent on the talk under it.
 */
function resumed({ player, groupId }) {
  const talk = latest.get(player);
  if (!talk || groupId !== player.getPacketSender().getChatboxGroupId()) return;
  const mine = player.getDialogueManager().getOwner() === talk.owner || player.getPacketSender().getChatboxOwner() === talk.owner;
  if (!mine) latest.delete(player);
  else holds(player, talk);
}

/** Holds the talk that `play` starts, given its cancel; false when none came of it. */
function hold(player, play) {
  const talk = { serial: serialOf(player), owner: undefined, cancel: null };
  opening = talk;
  try {
    talk.cancel = play();
  } finally {
    opening = null;
  }
  if (!talk.cancel) return false;
  talk.owner = player.getDialogueManager().getOwner() ?? player.getPacketSender().getChatboxOwner();
  if (talk.owner) latest.set(player, talk);
  return true;
}

/** Plays the quests' own steps as one talk. */
function start(api, { player, npc, npcId }, steps) {
  const { startDialogue } = require("../../npcs/NpcDialogues.plugin.js");
  const definition = api.core.NpcDefinition.forId(npcId);
  const context = { player, npc, npcId, definition, pages: [], playing: Object.freeze({ page: PAGE }) };
  return hold(player, () => startDialogue(api, { player, npc, npcId, definition, explicit: true }, steps, {}, context));
}

/** Plays the NPC's Wiki page, the variant the quests choose, as Talk-to would but with an owner of its own. */
function startPage(api, { player, npc, npcId }) {
  const request = { player, npc, npcId };
  return hold(player, () => {
    api.emitCustomEvent("npc-dialogue:start", request);
    return request.cancel;
  });
}

module.exports = { PAGE, finish, goesOn, resumed, serialOf, start, startPage, stillHere };
