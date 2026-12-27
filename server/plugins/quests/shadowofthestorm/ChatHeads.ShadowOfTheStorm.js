"use strict";

/**
 * The chat animation live sends with a line, by speaker and by the words as the player reads them (data/shadow-of-the-storm-chatheads.json;
 * rev 243, normal worlds: 6fda120df59944eb819955286a075c63 and db1de8c79abf40dcbc4a6e81251646b3, and Reen's first line from
 * 7540d1398ade4e04aee69237b00be6fd too). A line none of them has keeps the default: to a female character, or with an incantation in
 * another order than theirs, it is other words. "[player name]" is whatever name the character has.
 */
const CHATHEADS = require("../data/shadow-of-the-storm-chatheads.json");

module.exports = function setHead(event) {
  const { step, text } = event;
  const lines = CHATHEADS[typeof step?.player === "string" ? "player" : step?.speaker ?? event.definition?.getName?.()];
  event.expression = lines?.[text] ?? lines?.[text.split(event.player.getDisplayName()).join("[player name]")] ?? event.expression;
};
