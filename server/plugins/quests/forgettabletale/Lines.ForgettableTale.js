"use strict";

/**
 * How live words the lines of Forgettable Tale...'s page where the transcript has them otherwise, from rsprox.com
 * 3038ef54154c46ea9989051591be23bb (A), f0da29f3acf84751a16bf9cf54d3e906 (B) and 327b24a21c014aa1ae5d4efdccc117b8 (C).
 */
const WORDS = new Map([
  // A t1648, B t10600
  ["You silly human! Silly shilly silly *hic* hman. You need FOUR seeds, and grow them into hops.",
    "You silly human! Silly shilly silly *hic* human. You need FOUR seeds, and grow them into hops."],
  // A t1753, B t10678
  ["I might... oh yeah, I jusht might have a sheed like that.", "I might... oh yesh, I jusht might have a sheed like that."],
  // A t2572, B t11420
  ["That was fun! Here, I've got one Kelda seed left. A sociable chap like you is more than welcome to it.",
    "That was fun! Here, I've got one Kelda seed left. A sociable human like you is more than welcome to it."],
  // C t429 (Blue Opal), A t6167 (Yellow Fortune)
  ["Hello [player name]! Have you seen the statue? It looks beautiful! It's a pity it's been overshadowed by the departure of the Red Axe.",
    "Hello again, [player name], come in!"],
  // C t821, t871, t898
  ["No, not yet. He may still prove useful to us.", "No, not yet... He may still prove useful to us."],
  ["Yes, things would have been so much easier with the statue.", "Yes... things would have been so much easier with the statue."],
  ["Pesky human, huh? Well, I think I have enough info now. I'd better explore the rest of these mines.",
    "Pesky human huh? Well, I think I have enough info now. I'd better explore the rest of these mines."],
]);

const REQUEST = "[item]", COMPANY = "[company name]";
/** The player's answer to the rowdy dwarf: the transcript's for most items, and live's for one that is easily had. */
const HARD_TO_GET = "What?? Where am I going to get that!";
const EASY_TO_GET = "Sure, let me just get that from the bank!";

module.exports = function createLines({ ItemDefinition, ItemIdentifiers: I }) {
  /** The one item live asked for with that answer (A t1764-1768); a white apron got the transcript's (B t10689-10693). */
  const EASY = new Set([I.BROKEN_GLASS_2]);
  /** Asked for as "some ..."; the broken glass is recorded (A t1764), the others are ours by it. */
  const SOME = new Set([I.BROKEN_GLASS_2, I.ASHES, I.BAT_BONES, I.STUDDED_CHAPS, I.SWAMP_TAR, I.VAMPYRE_DUST]);

  /** The rowdy dwarf's item as he says it: "a white apron" (B t10689), "some broken glass" (A t1764). */
  function requestPhrase(itemId) {
    const name = (ItemDefinition.forId(itemId)?.getName?.() ?? "item").toLowerCase();
    if (SOME.has(itemId)) return `some ${name}`;
    return `${/^[aeiou]/.test(name) ? "an" : "a"} ${name}`;
  }

  /**
   * Gives an "npc-dialogue:line" of the quest's page live's words. `request()`: the item the rowdy dwarf wants now;
   * `company`: the player's.
   */
  function dress(event, { request, company }) {
    const raw = event.step.text ?? event.step.player ?? event.step.npc;
    if (raw.includes(REQUEST)) event.text = raw.replace(REQUEST, () => requestPhrase(request()));
    else if (raw === HARD_TO_GET) event.text = EASY.has(request()) ? EASY_TO_GET : raw;
    else if (raw.includes(COMPANY)) event.text = raw.replace(COMPANY, () => company);
    else if (WORDS.has(raw)) event.text = WORDS.get(raw);
  }

  return { dress, requestPhrase };
};
