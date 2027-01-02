/**
 * The chat animation live sends with each line of chapter 3's talks, by speaker and words, from the two whole-quest
 * recordings: rsprox.com 317dacf489ae4a2db13f59e894d3a491 and c083e0bca0444119b7e065a14d8b64d3. They agree on every line
 * both have. A line neither has keeps the default head.
 */
const CHATHEADS = require("../data/monkey-madness-i-chatheads.json");

const QUEST_PAGE = "Monkey Madness I";
const CHAPTER = "chapter-3-";
/** The throne room's guard and the monkey in the backpack have pages of their own. */
const OTHER_PAGES = new Set(["Elder Guard", "Monkey (Monkey Madness I)"]);

function isRecordedTalk(playing) {
  return OTHER_PAGES.has(playing?.page) || (playing?.page === QUEST_PAGE && playing.variant?.startsWith(CHAPTER) === true);
}

function setHead(event) {
  if (!isRecordedTalk(event.playing)) return;
  const { step, definition } = event;
  const spoken = typeof step?.player === "string";
  const speaker = spoken ? "player" : step?.speaker ?? definition?.getName?.();
  const head = CHATHEADS[speaker]?.[spoken ? step.player : step?.text ?? step?.npc];
  if (head !== undefined) event.expression = head;
}

module.exports = function registerChatHeads(api) {
  api.onCustomEvent("npc-dialogue:line", setHead);
};
