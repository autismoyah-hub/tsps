/**
 * The quest's talks, on the surface and in the rift. Each is played with an owner of its own, which its lines and menus
 * carry, and that is looked at on every continue. A teleport, a death or any other move that takes the player out of the
 * talk ends it: the line or menu still on screen goes on to nothing. So does another box or menu that comes in its place,
 * which is then its own opener's to close. A walk closes the chat by itself. The talks after the quest are on Tolna's own
 * page. Ours: no public recording continues such a line.
 */
const { taken } = require("../../world/Landing");
const { HEAD, PAGE } = require("./Common.SoulsBane");

const AFTER_PAGE = "Tolna";
/** In Tolna's tale at the rift (rsprox 00053d5d tick 3354, ef167fcf tick 4213). */
const WIKI_WORDS = "At least what ever it is";
const RECORDED_WORDS = "At least whatever it is";
const START_PROMPT = "Start the A Soul's Bane quest?";
const STARTING_LINE = "Don't worry. I'll investigate.";
/**
 * The heads of the player's lines whose words other quests speak with another head: rsprox 00053d5d ticks 336 and 3376,
 * and rsprox.net 3226 ticks 9406 and 9410 (after the quest).
 */
const PLAYER_HEADS = new Map([
  ["Hi there.", HEAD.HAPPY],
  ["Thanks.", HEAD.NEUTRAL],
  ["Hello again. Can you tell me about this training area?", HEAD.NEUTRAL],
]);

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

/** Where the recordings differ from the Wiki's words, or from another quest's head for the same words. */
function asRecorded(event) {
  const head = PLAYER_HEADS.get(event.step?.player);
  if (head !== undefined) event.expression = head;
  if (!event.text?.includes(WIKI_WORDS)) return;
  event.text = event.text.replace(WIKI_WORDS, RECORDED_WORDS);
  event.expression = HEAD.NEUTRAL_LONGER;
}

/** Last of the line handlers: what they set to follow the line's continue waits for the check, and the next line for the continue. */
function holdLine(event) {
  if (!ours(event)) return;
  asRecorded(event);
  const { player, after } = event;
  event.after = () => {
    if (!over(player)) after?.();
  };
}

/** The quest starts with this line, not with the answer three lines before it (rsprox 00053d5d tick 395, ef167fcf tick 1714). */
const starts = (event) => ours(event) && event.step?.player === STARTING_LINE;

/** An option picked: the menu is closed by then. */
function holdChoice(event) {
  if (ours(event) && over(event.player)) event.end = true;
}

/** The start's answers have a full stop, which the Wiki leaves out (rsprox 00053d5d tick 384, ef167fcf tick 1703). */
function holdMenu(event) {
  if (!ours(event)) return;
  if (over(event.player)) event.handled = true;
  else if (event.prompt === START_PROMPT) event.options = event.options.map((option) => ({ ...option, text: `${option.text}.` }));
}

/** For a prompt of the quest's own: called as it opens, it returns the check for its answer. */
function asked(player) {
  const serial = serialOf(player);
  return () => !taken(player) && serialOf(player) === serial;
}

module.exports = { AFTER_PAGE, play, onContinue, holdLine, holdChoice, holdMenu, asked, starts };
