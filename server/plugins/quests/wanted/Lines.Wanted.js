/**
 * Wanted!'s lines as live shows them: its own breaks and the head's animation, for the lines the public recordings have
 * (data/lines.json) and no others: the same NPC talked to, the same speaker and the same words as the player reads them. Any
 * other form of a line ("Well old gal", say) keeps the default. A player's name changes how a line wraps, so its breaks are worked
 * out for the player it is said to, and it keeps the default when it then fills a number of rows no recording shows.
 */
const { lines: LINES, reworded: REWORDED } = require("./data/lines.json");

const NAME = "[player name]";
/** Stands for the name, which the words are compared without. */
const NAMED = "\u0001";
/** Who is "talked to" in a CommOrb scene. */
const SCAN = "scan";
const plain = (text) => String(text).replace(/<br>/g, " ").replace(/\s+/g, " ").replace(/- /g, "-").trim();
const keyOf = (talk, speaker, words) => [talk, speaker, plain(words).replaceAll(NAME, NAMED)].join("|");
const RECORDED = new Map(Object.entries(LINES).flatMap(([talk, speakers]) => Object.entries(speakers).flatMap(([speaker, lines]) =>
  Object.entries(lines).map(([text, head]) => [keyOf(talk, speaker, text), { text, head }]))));

module.exports = function createLines(api) {
  const { formatPlayerText } = require("../../npcs/NpcDialogues.plugin.js");

  /** The chatbox and head of the transcript's `words`, or null when no recording has them said so. `speaker`: a name, or "player". */
  function recorded(player, talk, speaker, words) {
    const said = formatPlayerText((REWORDED[words] ?? words).replaceAll(NAME, NAMED), player);
    const line = RECORDED.get(keyOf(talk, speaker, said));
    if (!line) return null;
    if (typeof line.head === "number") return { text: line.text, head: line.head };
    const rows = api.core.ChatTextLayout.wrap(formatPlayerText(line.text, player)), head = line.head[rows.length];
    return head === undefined ? null : { text: rows.join("<br>"), head };
  }

  /** "npc-dialogue:line": the same for a talk of the quest's page. */
  function animate(event) {
    const { player, npcId, definition, playing, step } = event;
    if (playing?.page !== "Wanted!" || !step) return;
    const line = typeof step.player === "string" ? recorded(player, npcId, "player", step.player)
      : recorded(player, npcId, step.speaker ?? definition?.getName?.(), step.npc ?? step.text);
    if (!line) return;
    event.boxes = [line.text];
    event.expression = line.head;
  }

  return { SCAN, recorded, animate };
};
