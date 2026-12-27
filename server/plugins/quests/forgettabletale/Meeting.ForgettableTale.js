"use strict";

/**
 * Past the last chasm: the Red Axe's meeting, their chaos dwarves and Grunsh's spell, as rsprox.com
 * C 327b24a21c014aa1ae5d4efdccc117b8 (from t1527) and B f0da29f3acf84751a16bf9cf54d3e906 (from t16283) have them. The quest
 * has moved on, and the closed tunnel is boarded up again, before the meeting is seen (C t1530, B t16286).
 */
const JINGLE = { id: 105, length: 102070 };
const HEAD = { HAPPY_2: 568, HAPPY_3: 569, SHOCKED: 571, QUESTION: 555, NEUTRAL_1: 588, NEUTRAL_2: 589, NEUTRAL_3: 590, ANGRY: 615 };
const DIRECTOR = 2410, GRIMSSON = 2415, EMISSARY = 2420, GUARDS = [2421, 2422], CHAOS_DWARF = 2423, GRUNSH = 2419;
const CRAWL_STILL = 2338, CRAWL = 844; // human_crawl_ready_for_forget, human_crawling
/** Ready, turn, walk, back, left, right, run. */
const CRAWLING = [CRAWL_STILL, CRAWL_STILL, CRAWL, CRAWL, -1, -1, -1];
const MARCH_SOUND = 1114, SPELL_SOUND = 1117;
/** From Grunsh to the player, in client cycles; heights in quarters. */
const SPELL_BOLT = { id: 174, start: 52, end: 96, startHeight: 36, endHeight: 31, angle: 16, progress: 64 };
const SPELL_SEQ = 359, SPELL_SPOTANIM = 173, SPELL_HEIGHT = 92;

/** 13 x 13 chunks from 1824,4888, the hall on plane 2. */
const COPY = { sourceChunk: [228, 611], size: 13, bounds: [[1856, 1900, 4928, 4956, 2]] };
const LEDGE = [1862, 4936, 2], LEDGE_EAST = [1884, 4935, 2];
/** The player's steps along the ledge, from tick 12. */
const TO_THE_CORNER = [[1, -1], ...Array(9).fill([1, 0])];
/** Five pairs march in, the first three together and the last two a tick apart: [their y as they come, the tick]. */
const PAIRS = [[4948, 103], [4949, 103], [4950, 103], [4950, 104], [4950, 105]];
const COLUMNS = [1889, 1890];
const MARCH_SOUTH = [104, 108], MARCH_WEST = [111, 116];

const STATION = [2917, 10163, 0];

/** `witnessed(player)`: the quest's step; `finished(player)`: once the player has come to, at the station. */
module.exports = (witnessed, finished) => ({
  name: "forgettable-tale-meeting",
  ticks: 191,
  exit: STATION,
  music: true,
  finished,
  broken: finished,
  write({ at, shout, stage }) {
    const { player } = stage;
    const cast = {};
    const says = (tick, who, name, head, ...pieces) => {
      at(tick, () => stage.npcSays(cast[who].getId(), name, pieces.join(" "), head));
      shout(tick, () => cast[who], pieces);
    };
    const exclaims = (tick, words) => {
      at(tick, () => stage.say(words, HEAD.SHOCKED));
      shout(tick, () => player, [words]);
    };

    at(0, () => stage.fadeOut());
    at(3, () => witnessed(player));
    at(6, () => {
      stage.silence();
      stage.jingle(JINGLE.id, JINGLE.length);
    });
    at(7, () => stage.blank());
    at(8, () => {
      stage.copy({ ...COPY, at: LEDGE, exit: STATION });
      stage.cutscene();
    });
    at(9, () => {
      stage.actor(GUARDS[0], [1871, 4948, 2], [1872, 4948]);
      stage.actor(GUARDS[1], [1871, 4950, 2], [1872, 4950]);
      cast.emissary = stage.actor(EMISSARY, [1872, 4949, 2], [1873, 4949]);
      cast.director = stage.actor(DIRECTOR, [1878, 4945, 2], [1867, 4936]);
      cast.grimsson = stage.actor(GRIMSSON, [1878, 4947, 2], [1878, 4948]);
    });
    at(10, () => {
      stage.cameraTo([1883, 4945, 1000]);
      stage.lookAt([1867, 4934, 500]);
      stage.fadeIn();
    });
    TO_THE_CORNER.forEach(([dx, dy], index) => at(12 + index, () => stage.step(dx, dy)));
    at(14, () => stage.say("There's the Red Axe director again!", HEAD.NEUTRAL_1));
    at(16, () => stage.stance(CRAWLING));
    at(18, () => {
      stage.face(cast.director, [1878, 4947]);
      stage.cameraTo([1885, 4945, 450], [3, 3]);
      stage.lookAt([1867, 4950, 300], [3, 3]);
    });
    at(20, () => stage.blank());
    says(26, "director", "Red Axe Director", HEAD.QUESTION, "How did the experiment", "go?");
    says(36, "grimsson", "Colonel Grimsson", HEAD.HAPPY_3, "The test subjects are still", "alive, director. They will", "suffice as soldiers.");
    says(49, "director", "Red Axe Director", HEAD.HAPPY_2, "Excellent! We are", "improving. Laneel!");
    at(58, () => stage.walk(cast.emissary, [1877, 4949, 2]));
    at(59, () => stage.blank());
    says(63, "director", "Red Axe Director", HEAD.NEUTRAL_3, "Return to Arposandra and", "tell your superiors we've", "had a partial success.");
    at(72, () => stage.face(cast.emissary, [1878, 4945]));
    says(76, "emissary", "Gnome emissary", HEAD.NEUTRAL_3, "I will tell them, but I'd like", "to see some of your test", "subjects first, if I may.");
    says(89, "grimsson", "Colonel Grimsson", HEAD.NEUTRAL_2, "Look, here comes the first", "group!");
    at(95, () => stage.face(cast.grimsson, [1879, 4947]));
    at(98, () => {
      stage.place(LEDGE_EAST);
      stage.face(player, [1878, 4945]);
      stage.cameraTo([1881, 4938, 800], [5, 5]);
      stage.lookAt([1884, 4941, 675], [5, 5]);
    });
    at(102, () => stage.blank());
    at(103, () => stage.sound(MARCH_SOUND, { loops: 10 }));
    at(104, () => {
      stage.walk(cast.director, [1881, 4945, 2]);
      stage.walk(cast.grimsson, [1880, 4947, 2]);
      stage.walk(cast.emissary, [1880, 4949, 2]);
    });
    const marchers = [];
    const march = (tick, dx, dy) => at(tick, () => marchers.forEach((dwarf) => stage.nudge(dwarf, dx, dy)));
    for (let tick = MARCH_SOUTH[0]; tick <= MARCH_SOUTH[1]; tick++) march(tick, 0, -1);
    // After the march's own step: a pair sets off the tick after it comes.
    for (const [y, tick] of PAIRS) at(tick, () => marchers.push(...COLUMNS.map((x) => stage.actor(CHAOS_DWARF, [x, y, 2], [x, y - 1]))));
    at(110, () => stage.sound(MARCH_SOUND, { loops: 7, delay: 10 }));
    for (let tick = MARCH_WEST[0]; tick <= MARCH_WEST[1]; tick++) march(tick, -1, 0);
    at(112, () => stage.lookAt([1882, 4941, 675], [1, 1]));
    says(119, "director", "Red Axe Director", HEAD.ANGRY, "Behold the power of", "Zamorak!");
    at(132, () => stage.blank());
    at(133, () => {
      stage.cameraTo([1887, 4946, 1000]);
      stage.lookAt([1887, 4935, 500]);
    });
    exclaims(133, "Chaos dwarves!!!");
    exclaims(141, "I must tell Veldaban!!!");
    at(141, () => { cast.grunsh = stage.actor(GRUNSH, [1896, 4935, 2]); });
    at(142, () => stage.walk(cast.grunsh, [1889, 4934, 2]));
    at(151, () => stage.face(cast.grunsh, [1884, 4935]));
    says(151, "grunsh", "Grunsh", HEAD.HAPPY_2, "Lookings likes we's finding", "da spying creatures'ies!");
    at(161, () => {
      stage.stand();
      stage.face(player, [1889, 4934]);
      stage.cast(cast.grunsh, SPELL_SEQ, SPELL_SPOTANIM, SPELL_HEIGHT);
      stage.bolt(cast.grunsh, SPELL_BOLT);
      stage.sound(SPELL_SOUND);
    });
    exclaims(161, "Nooooooo!");
    at(164, () => stage.fadeOut());
    at(168, () => stage.blank());
    at(174, () => stage.leaveCopy(STATION));
    at(175, () => {
      stage.release();
      stage.fadeIn();
    });
    at(179, () => stage.say("Er, what? Where am I? Errrrr... I must tell Veldaban... something. Yes... ehm. I don't remember what though. Errr...", HEAD.NEUTRAL_3));
  },
});
