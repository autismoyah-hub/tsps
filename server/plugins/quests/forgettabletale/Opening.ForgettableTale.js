"use strict";

/**
 * "Rise of the Red Axe, Part II, Forgettable Tale of a Drunken Dwarf": from Veldaban's last word past King Alvis' statue to the
 * drunken dwarf's door, alike to the tick in rsprox.com A 3038ef54154c46ea9989051591be23bb (from t1497) and
 * B f0da29f3acf84751a16bf9cf54d3e906 (from t10459).
 */
const JINGLE = { id: 106, length: 35572 };
/** The two cards of the titles. */
const RISE_OF_THE_RED_AXE = 13, TALE_OF_A_DRUNKEN_DWARF = 16;
const SLOW = [2, 2];

/** 13 x 13 chunks from 2864,10136: the statue, the way north and the dwarf's house. */
const COPY = { sourceChunk: [358, 1267], size: 13, bounds: [[2864, 2967, 10136, 10239, 0]] };
const BY_THE_STATUE = [2876, 10180, 0];
const BY_THE_PUB = [2910, 10204, 0];
const HOUSE = [2913, 10218, 0];

/** `finished(player)`: at the door, for his first words there. */
module.exports = (finished) => ({
  name: "forgettable-tale-opening",
  ticks: 68,
  exit: HOUSE,
  music: true,
  finished,
  write({ at, stage }) {
    at(0, () => stage.fadeOut());
    at(4, () => {
      stage.copy({ ...COPY, at: BY_THE_STATUE, exit: HOUSE });
      stage.cutscene();
    });
    at(6, () => stage.place(BY_THE_PUB));
    at(7, () => {
      stage.blank();
      stage.silence();
      stage.jingle(JINGLE.id, JINGLE.length);
      stage.fadeIn();
    });
    at(8, () => {
      stage.cameraTo([2888, 10176, 1200]);
      stage.lookAt([2880, 10178, 700]);
    });
    at(16, () => stage.cameraTo([2911, 10182, 1200], SLOW));
    at(25, () => stage.lookAt([2914, 10220, 700], SLOW));
    at(29, () => {
      stage.titles(true);
      stage.title(RISE_OF_THE_RED_AXE, true);
    });
    at(39, () => stage.title(RISE_OF_THE_RED_AXE, false));
    at(43, () => stage.title(TALE_OF_A_DRUNKEN_DWARF, true));
    at(49, () => stage.cameraTo([2909, 10214, 1200], SLOW));
    at(55, () => stage.title(TALE_OF_A_DRUNKEN_DWARF, false));
    at(60, () => {
      stage.titles(false);
      stage.fadeOut();
    });
    at(63, () => stage.leaveCopy(HOUSE));
    at(65, () => {
      stage.release();
      stage.hush();
      stage.fadeIn();
    });
  },
});
