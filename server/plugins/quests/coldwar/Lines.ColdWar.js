/**
 * The quest's lines as live sends them: its words where the Wiki's differ, its chatboxes where it takes more than one, and each
 * box's chat animation. data/lines.json holds every line the recordings named in it have, by the words our dialogue has; the
 * others keep the Wiki's words and the default head.
 */
const LINES = require("./data/lines.json");

const PAGES = new Set(["Cold War", "Larry", "Agility Instructor"]);

/** The boxes ([words, animation]) of a line, or null for one no recording has. `variant`: the transcript, for a line said two ways. */
function boxesOf(byPlayer, text, variant) {
  const lines = byPlayer ? LINES.player : LINES.npc;
  return LINES.inVariant[variant]?.[text] ?? lines[text] ?? null;
}

function setLine(event) {
  const { step, playing } = event;
  if (!PAGES.has(playing?.page)) return;
  if (step.headId !== undefined) event.speakerId = step.headId;
  const boxes = boxesOf(typeof step.player === "string", event.text, playing.variant);
  if (!boxes) return;
  event.boxes = boxes.map(([words]) => words);
  event.expression = boxes.map(([, animation]) => animation);
}

module.exports = { setLine, boxesOf };
