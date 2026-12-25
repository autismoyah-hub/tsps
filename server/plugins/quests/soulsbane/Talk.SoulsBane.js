/**
 * The quest's talks, on the surface and in the rift. Each is played with an owner of its own, which its lines and menus
 * carry, and that is looked at on every continue. A teleport, a death or any other move that takes the player out of the
 * talk ends it: the line or menu still on screen goes on to nothing. So does another box or menu that comes in its place,
 * which is then its own opener's to close. A walk closes the chat by itself. The talks after the quest are on Tolna's own
 * page. Ours: no public recording continues such a line.
 */
const { taken } = require("../../world/Landing");
const { PAGE } = require("./Common.SoulsBane");

const AFTER_PAGE = "Tolna";

/** Player -> { owner, serial, playing }: whose the boxes of their last talk are, their teleport serial as it began, and what its events name. */
const talks = new WeakMap();

const serialOf = (player) => player.getTeleportSerial?.();

/** Plays one variant of the quest's page, or of Tolna's own. */
function play(api, player, npc, npcId, variant, { page = PAGE, select } = {}) {
  const { startTranscript } = require("../QuestRuntime");
  const talk = { owner: undefined, serial: serialOf(player), playing: undefined };
  talks.set(player, talk);
  startTranscript(api, player, npcId, page, variant, select, npc, { scoped: true });
  talk.owner = player.getDialogueManager().getOwner();
  if (!talk.owner) talks.delete(player);
}

/** Whether a dialogue event is of the player's talk; the first one comes as it starts. */
function ours({ player, playing }) {
  const talk = talks.get(player);
  if (talk && !talk.owner) talk.playing ??= playing;
  return !!playing && talk?.playing === playing;
}

/** Whether the player's talk goes no further: they have left it, or another's box is on screen. It is ended then, and nothing else. */
function over(player) {
  const talk = talks.get(player);
  if (!talk?.owner) return !talk; // none, or one just starting
  const sender = player.getPacketSender();
  const displaced = sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== talk.owner;
  if (!displaced && !taken(player) && talk.serial === serialOf(player)) return false;
  talks.delete(player);
  const dialogues = player.getDialogueManager();
  if (dialogues.getOwner() === talk.owner) dialogues.reset();
  sender.closeChatboxFor(talk.owner);
  return true;
}

/** Every continue, before the dialogue hears of it: one on another's box ends the talk under it, and then closes that box as it would alone. */
function onContinue(event) {
  const { player } = event;
  const talk = talks.get(player);
  const sender = player.getPacketSender();
  if (!talk || event.groupId !== sender.getChatboxGroupId()) return;
  const own = sender.getChatboxOwner() === talk.owner;
  if (over(player) && own) event.handled = true;
}

/** Last of the line handlers: what they set to follow the line's continue waits for the check, and the next line for the continue. */
function holdLine(event) {
  if (!ours(event)) return;
  const { player, after } = event;
  event.after = () => {
    if (!over(player)) after?.();
  };
}

/** An option picked: the menu is closed by then. */
function holdChoice(event) {
  if (ours(event) && over(event.player)) event.end = true;
}

function holdMenu(event) {
  if (ours(event) && over(event.player)) event.handled = true;
}

/** For a prompt of the quest's own: called as it opens, it returns the check for its answer. */
function asked(player) {
  const serial = serialOf(player);
  return () => !taken(player) && serialOf(player) === serial;
}

module.exports = { AFTER_PAGE, play, onContinue, holdLine, holdChoice, holdMenu, asked, over };
