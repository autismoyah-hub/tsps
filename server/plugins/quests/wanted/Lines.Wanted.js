/**
 * Wanted!'s lines as live shows them: its own breaks and the head's animation, for every line the public recordings have
 * (data/lines.json). The head goes with the rows the line fills: each further row is the next animation, which holds on all of
 * the 404 recorded lines. A player's name changes how a line wraps, so both are worked out for the player it is said to.
 */
const { player: PLAYER_LINES, npc: NPC_LINES, reworded: REWORDED } = require("./data/lines.json");

const plain = (text) => String(text).replace(/<br>/g, " ").replace(/\s+/g, " ").replace(/- /g, "-").trim();
const byWords = (lines) => new Map(Object.entries(lines).map(([text, head]) => [plain(text), { text, head }]));
const LINES = { player: byWords(PLAYER_LINES), npc: byWords(NPC_LINES) };
for (const [words, live] of Object.entries(REWORDED)) LINES.npc.set(plain(words), LINES.npc.get(plain(live)));

module.exports = function createLines(api) {
  const { formatPlayerText } = require("../../npcs/NpcDialogues.plugin.js");

  /** The chatboxes and heads of the transcript's `words`, or null when no recording has the line. */
  function recorded(player, isPlayer, words) {
    const line = LINES[isPlayer ? "player" : "npc"].get(plain(words));
    if (!line) return null;
    const boxes = api.core.ChatTextLayout.pages(formatPlayerText(line.text, player));
    return { boxes, heads: boxes.map((box) => line.head + box.split("<br>").length - 1) };
  }

  /** "npc-dialogue:line": the same for a talk of the quest's page. */
  function animate(event) {
    if (event.playing?.page !== "Wanted!" || !event.step) return;
    const { step } = event;
    const line = recorded(event.player, typeof step.player === "string", step.player ?? step.npc ?? step.text);
    if (!line) return;
    event.boxes = line.boxes;
    event.expression = line.heads;
  }

  return { recorded, animate };
};
