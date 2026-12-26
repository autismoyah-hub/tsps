"use strict";

/**
 * The chat animation live sends with a line, by speaker and words (data/shadow-of-the-storm-chatheads.json; rev 243, normal worlds:
 * 6fda120df59944eb819955286a075c63 and db1de8c79abf40dcbc4a6e81251646b3). A line neither recording has keeps the default.
 */
const CHATHEADS = require("../data/shadow-of-the-storm-chatheads.json");

module.exports = function setHead(event) {
  const { step } = event;
  const speaker = typeof step?.player === "string" ? "player" : step?.speaker ?? event.definition?.getName?.();
  event.expression = CHATHEADS[speaker]?.[event.text] ?? CHATHEADS[speaker]?.[step?.player ?? step?.text ?? step?.npc] ?? event.expression;
};
