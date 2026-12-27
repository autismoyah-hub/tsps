"use strict";

/**
 * The end, in the Laughing Miner: the player among the drunken dwarf's friends and Colonel Grimsson outside, as rsprox.com
 * B f0da29f3acf84751a16bf9cf54d3e906 (from the beer, t16691) and C 327b24a21c014aa1ae5d4efdccc117b8 (from t1936, a tick shorter in the
 * dark) have them.
 */
const JINGLE = { id: 104, length: 95689 };
const HEAD = { HAPPY: 568, NEUTRAL: 589, DRUNK_2: 601, DRUNK_3: 602, DRUNK_4: 603, DRUNK_LAUGH: 605, HELMET: 606 };
const GUNSLIK = 2424, NOLAR = 2425, WORKER = 2426, LAUGHER = 2427, GAUSS = 2428, DWARF = 2429, PASSER_BY = 2430, SILENT = 2431;
const GRIMSSON = 2415, GRIMSSON_HELMET = 2416;
const SITTING = 2339;
/** Ready, turn, walk, back, left, right, run. */
const SEATED = [SITTING, SITTING, SITTING, SITTING, -1, -1, -1];
const FALL_SEQ = 2340, HELMET_SEQ = 2341, DELAY = 30;
const SOUND = { FALL: 1110, HELMET: 2234, DOOR_OPENS: 71, DOOR_CLOSES: 70 };

/** 13 x 13 chunks from 2864,10136. */
const COPY = { sourceChunk: [358, 1267], size: 13, bounds: [[2864, 2967, 10136, 10239, 0]] };
const SEAT = [2916, 10190, 0], BESIDE_THE_SEAT = [2916, 10191, 0];
/** The camera looks in through the south wall: live puts a loc without a model in the place of its pieces. */
const NO_WALL = 38848;
const WALL = [
  ...[2914, 2915, 2916, 2917, 2918].map((x) => ({ id: NO_WALL, x, y: 10186, type: 0, face: 1 })),
  { id: NO_WALL, x: 2919, y: 10187, type: 0, face: 1 },
  { id: NO_WALL, x: 2919, y: 10188, type: 0, face: 1 },
  { id: NO_WALL, x: 2918, y: 10187, type: 9, face: 0 },
];
const DOOR = { id: 6108, x: 2914, y: 10197, type: 0, face: 3 };
const OPEN_DOOR = { id: 6109, x: 2914, y: 10196, type: 0, face: 0 };
/** Everyone at the table: [name in the scene, NPC, tile, the tile they face]. */
const TABLE = [
  ["nolar", NOLAR, [2917, 10191, 0], [2916, 10190]],
  ["gauss", GAUSS, [2914, 10189, 0], [2916, 10190]],
  ["silent", SILENT, [2913, 10190, 0], [2914, 10190]],
  ["dwarf", DWARF, [2915, 10191, 0], [2916, 10190]],
  ["gunslik", GUNSLIK, [2914, 10192, 0], [2916, 10190]],
  ["worker", WORKER, [2916, 10192, 0], [2916, 10190]],
  ["laugher", LAUGHER, [2915, 10193, 0], [2916, 10190]],
];
const CREEPING = [1, 0];

/** `finished(player)`: the quest is over. A scene cut short is there again for the next beer or kebab (ours). */
module.exports = (finished) => ({
  name: "forgettable-tale-pub",
  ticks: 168,
  exit: BESIDE_THE_SEAT,
  music: true,
  finished,
  write({ at, shout, stage }) {
    const { player } = stage;
    const cast = {};
    const line = (pieces) => pieces.join(" ").replaceAll("[player name]", () => player.getDisplayName());
    const speaks = (tick, head, ...pieces) => {
      at(tick, () => stage.say(line(pieces), head));
      shout(tick, () => player, pieces);
    };
    const says = (tick, who, name, head, ...pieces) => {
      at(tick, () => stage.npcSays(cast[who].getNpcTransformationId() > 0 ? cast[who].getNpcTransformationId() : cast[who].getId(), name, line(pieces), head));
      shout(tick, () => cast[who], pieces);
    };
    const laughs = (tick, who, words) => shout(tick, () => cast[who], [words]);

    at(0, () => stage.fadeOut());
    at(4, () => stage.blank());
    at(5, () => {
      stage.copy({ ...COPY, at: SEAT, exit: BESIDE_THE_SEAT });
      stage.cutscene();
    });
    at(7, () => {
      stage.cameraTo([2919, 10185, 330]);
      stage.lookAt([2915, 10189, 230]);
      stage.sound(SOUND.DOOR_CLOSES);
    });
    at(8, () => {
      for (const piece of WALL) stage.loc({ ...piece, z: 0 });
      cast.door = stage.loc({ ...DOOR, z: 0 });
    });
    at(9, () => {
      stage.stance(SEATED);
      stage.face(player, [2915, 10191]);
      for (const [who, npcId, tile, facing] of TABLE) cast[who] = stage.actor(npcId, tile, facing);
    });
    at(10, () => {
      stage.fadeIn();
      stage.silence();
      stage.jingle(JINGLE.id, JINGLE.length);
    });
    at(12, () => stage.cameraTo([2914, 10185, 330], CREEPING));
    speaks(12, HEAD.DRUNK_3, "I knew it were you matey!", "'Ere, have some of the", "good stuff!");
    says(27, "dwarf", "Drunken Dwarf", HEAD.DRUNK_2, "Very kind of you,", "[player name]!");
    says(39, "nolar", "Nolar", HEAD.HAPPY, "Tell us another tale,", "[player name]!");
    says(49, "worker", "Factory Worker", HEAD.HAPPY, "Tell us more about your", "kebabs!");
    says(59, "gauss", "Gauss", HEAD.DRUNK_LAUGH, "Haha, kebabs!");
    speaks(67, HEAD.DRUNK_4, "Right, these kebabsh, right?", "*hic* A whole g-g-group of", "kebabs came marching in!", "I'm telling you! Marching", "in line!");
    laughs(86, "gunslik", "Hahaha!");
    laughs(89, "worker", "Tee hee hee!");
    at(91, () => stage.blank());
    speaks(92, HEAD.DRUNK_2, "And then, I'll tell you...", "Then! Ehm...");
    speaks(101, HEAD.DRUNK_2, "Then I'll have another", "drink!");
    at(110, () => {
      stage.animate(player, FALL_SEQ, DELAY);
      stage.sound(SOUND.FALL, { delay: DELAY });
    });
    at(112, () => stage.blank());
    at(113, () => { cast.passerBy = stage.actor(PASSER_BY, [2918, 10198, 0], [2918, 10197]); });
    at(114, () => {
      stage.walk(cast.passerBy, [2901, 10198, 0]);
      stage.cameraTo([2913, 10201, 300]);
      stage.lookAt([2915, 10192, 175]);
    });
    laughs(114, "gunslik", "Hahahaha!");
    at(115, () => stage.cameraTo([2913, 10204, 450], CREEPING));
    laughs(115, "nolar", "Teeheehee!");
    laughs(116, "worker", "Haha, idiot!!");
    laughs(118, "laugher", "Heh heh heh!");
    at(120, () => {
      cast.grimsson = stage.actor(GRIMSSON, [2915, 10195, 0], [2915, 10194]);
      stage.removeLoc(cast.door);
      cast.door = stage.loc({ ...OPEN_DOOR, z: 0 });
      stage.sound(SOUND.DOOR_OPENS);
    });
    at(122, () => stage.walk(cast.grimsson, [2914, 10195, 0]));
    at(124, () => stage.walk(cast.grimsson, [2914, 10198, 0]));
    says(127, "grimsson", "Colonel Grimsson", HEAD.NEUTRAL, "Ha, the spell has worked its", "magic again.");
    at(127, () => stage.animate(cast.grimsson, HELMET_SEQ, DELAY));
    at(136, () => stage.blank());
    at(137, () => {
      cast.grimsson.setNpcTransformationId(GRIMSSON_HELMET);
      stage.sound(SOUND.HELMET);
    });
    at(139, () => stage.cameraTo([2913, 10207, 450], CREEPING));
    at(141, () => stage.walk(cast.grimsson, [2914, 10205, 0]));
    says(141, "grimsson", "Colonel Grimsson", HEAD.HELMET, "No one will believe that", "drunken fool now!");
    at(151, () => stage.blank());
    at(156, () => {
      stage.removeLoc(cast.door);
      stage.loc({ ...DOOR, z: 0 });
      stage.sound(SOUND.DOOR_CLOSES);
    });
    at(157, () => stage.fadeOut());
    at(161, () => stage.stand());
    at(162, () => stage.leaveCopy(BESIDE_THE_SEAT));
    at(164, () => {
      stage.release();
      stage.hush();
      stage.fadeIn();
    });
  },
});
