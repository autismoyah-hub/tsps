"use strict";

/**
 * How live shows the quest's lines: the chat animation of each, by whom the player is talking to, who speaks and the
 * transcript's words (data/chatheads.json), and the rows of the lines live breaks itself. The Wiki's transcript has neither.
 * A line none of the recordings has keeps the default. Recordings: docs/quests/ghosts-ahoy/README.md.
 */
const CHATHEADS = require("./data/chatheads.json");

/** Lines live breaks before the chatbox is full, by their own start: the break comes after it. */
const BREAKS = Object.freeze([
  "You only just asked me the same thing!",
  "A petition you say?",
  "Yes, of course I will.",
  "Silence!!",
  "The ghost signs your petition.",
  "So are you going to pay up then?",
  "Err ... how about another game?",
  "He was more than happy to oblige (cough).",
]);

/** `text` with live's own break, or as it was. */
function rows(text) {
  const start = BREAKS.find((words) => text.startsWith(`${words} `));
  return start ? `${start}<br>${text.slice(start.length + 1)}` : text;
}

/** `event`: an "npc-dialogue:line" of one of the quest's talks. */
function showLine(event) {
  const { step, definition } = event;
  const byPlayer = typeof step?.player === "string";
  const met = definition?.getName?.();
  if (!byPlayer && step?.speaker !== undefined && step.speaker !== met) return;
  event.expression = CHATHEADS[met]?.[byPlayer ? "player" : "npc"]?.[step?.player ?? step?.text ?? step?.npc] ?? event.expression;
  event.text = rows(String(event.text ?? ""));
}

module.exports = { rows, showLine };
