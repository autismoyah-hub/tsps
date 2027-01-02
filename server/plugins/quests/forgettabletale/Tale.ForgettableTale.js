"use strict";

/**
 * The drunken dwarf's tale, told in three glimpses between fades, on the same ticks in rsprox.com
 * A 3038ef54154c46ea9989051591be23bb (from t5950), B f0da29f3acf84751a16bf9cf54d3e906 (from t14829) and
 * C 327b24a21c014aa1ae5d4efdccc117b8 (from t228).
 */
const SHOCKED = 571, HAPPY = 567; // chatshock1, chathap1
/** [the glimpse's first tick, its line's, his head, his words, the next fade's]. */
const GLIMPSES = [
  [4, 7, SHOCKED, "...and then I nearly fell into the Abyss! But I...", 14],
  [18, 21, HAPPY, "...so I had to run for my life, but then...", 26],
  [30, 33, SHOCKED, "...pink dragons...", 38],
];
const LAST_FADE_IN = 42;

/** `npcId`: the dwarf's; `finished(player)`: for the rest of his tale. */
module.exports = (npcId, finished) => ({
  name: "forgettable-tale-tale",
  ticks: 45,
  finished,
  write({ at, stage }) {
    at(0, () => stage.fadeOut());
    for (const [shown, spoken, head, words, over] of GLIMPSES) {
      at(shown, () => stage.fadeIn());
      at(spoken, () => stage.npcSays(npcId, "Drunken Dwarf", words, head));
      at(over, () => {
        stage.hush();
        stage.fadeOut();
      });
    }
    at(LAST_FADE_IN, () => stage.fadeIn());
  },
});
