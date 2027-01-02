/**
 * The chat animation live sends with each line of chapter 3's talks, of Zooknock making a greegree and of the Monkey
 * minder, by speaker and words: rsprox.com 317dacf489ae4a2db13f59e894d3a491, c083e0bca0444119b7e065a14d8b64d3 and
 * 3f908fd3c76e4d478418e3a62a74bd61. They agree on every line more than one has. A line none has keeps the default head.
 */
const CHATHEADS = require("../data/monkey-madness-i-chatheads.json");

const QUEST_PAGE = "Monkey Madness I";
/** Chapter 3, and the greegrees Zooknock makes, which the Wiki files under chapter 2. */
const VARIANTS = ["chapter-3-", "chapter-2-creating-the-monkey-gree-gree-"];
/** The throne room's guard, the monkey in the backpack and the zoo's minder have pages of their own. */
const OTHER_PAGES = new Set(["Elder Guard", "Monkey (Monkey Madness I)", "Monkey minder"]);

function isRecordedTalk(playing) {
  return OTHER_PAGES.has(playing?.page) || (playing?.page === QUEST_PAGE && VARIANTS.some((start) => playing.variant?.startsWith(start)));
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
