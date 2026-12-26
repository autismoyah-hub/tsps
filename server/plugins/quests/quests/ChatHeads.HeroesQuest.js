"use strict";

/**
 * The chat animation live sends with each line of the quest's talks, by speaker and words
 * (data/heroes-quest-chatheads.json). A line no public recording has keeps the default.
 */
const CHATHEADS = require("../data/heroes-quest-chatheads.json");

module.exports = function createSetHead(page) {
  return function setHead(event) {
    if (event.playing?.page !== page) return;
    const { step, definition } = event;
    const speaker = typeof step?.player === "string" ? "player" : step?.speaker ?? definition?.getName?.();
    event.expression = CHATHEADS[speaker]?.[step?.player ?? step?.text ?? step?.npc] ?? event.expression;
  };
};
