/**
 * The chat animation live sends with each line, by speaker and words, and the boxes it sends otherwise than the Wiki has
 * them (a sung verse on its own rows, one of Astrid's words, Ghrim's capital Sir), from rsprox.com f239706f and d98bfe20 (the whole quest) and
 * 7077741c (two talks after it). What the player says to Prince Brand has its own list: the recordings court Astrid.
 * A line none of them has keeps the default.
 */
const { heads: HEADS, boxes: BOXES } = require("../data/throne-of-miscellania-chatheads.json");
const PAGE = "Throne of Miscellania";
const BRAND = "Prince Brand";
const TREATY_TALK = "negotiating-the-peace-deal-with-queen-sigrid-talking-to-king-vargas-after-getting-the-treaty";
/** f239706f, tick 2049: the king asks before he is shown the treaty. The Wiki has the line only in his talk before it. */
const KING_ASKS = {
  type: "line", speaker: "King Vargas", speaker_ids: [3668],
  text: "How are you getting on, [Fremennik name]? Have you convinced Sigrid yet?",
};

function setHead(event) {
  if (event.playing?.page !== PAGE) return;
  const { step, definition } = event;
  const listener = definition?.getName?.();
  const isPlayer = typeof step?.player === "string";
  const speaker = isPlayer ? (listener === BRAND ? `player to ${BRAND}` : "player") : step?.speaker ?? listener;
  const words = isPlayer ? step.player : step?.text;
  event.expression = HEADS[speaker]?.[words] ?? event.expression;
  const box = BOXES[speaker]?.[words];
  if (box) event.boxes = [box];
  if (event.playing.variant === TREATY_TALK && words === "Your Majesty.") event.steps = [KING_ASKS];
}

function attach(api) {
  api.onCustomEvent("npc-dialogue:line", setHead);
}

module.exports = { attach };
