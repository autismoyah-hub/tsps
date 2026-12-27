/**
 * The spirit tree Incomitatus: the nightmare while Hazelmere looks for what ails it, and its healing with the crystal chime. The ticks
 * below are rsprox.net 1694's; rsprox.com 2325d95e (5496 to 5512, 5655 to 5689) has the same steps the same ticks apart.
 */
const NIGHTMARE_OVERLAY = [850, 4];
const SILENCE = 147, WASTE_MUSIC = 771, HEALING_MUSIC = 767;

const GROVE = { name: "incomitatus", zone: [292, 388], bounds: [[2315, 2365, 3085, 3135, 0]], at: [2339, 3108, 0], music: HEALING_MUSIC, seen: true };
const CAMERA = { move: [2339, 3101, 620], look: [2339, 3114, 260] };
/** The tree dying, changing and healed; it changes as a bigger loc, a tile to the south-west. */
const TREE = { DYING: 49593, CHANGING: 49597, HEALED: 49596 };
const TREE_TILE = [2338, 3110, 0], CHANGING_TILE = [2337, 3109, 0];
const CHIME = { animation: 10433, sound: 7524 };

/** `woken(player)` as the nightmare lifts, `healed(player)` as the healing goes dark; `after...` once the player is free again. */
function createTree(api, stage, { woken, afterNightmare, healed, afterHealing }) {
  const { Location } = api.core;
  const { Scenes, me } = stage;

  function* nightmare(run) {
    const { player } = run;
    stage.holdBox(run); // 3813
    Scenes.fade(player, true);
    yield 2;
    stage.curtain(run); // 3815
    stage.song(player, SILENCE);
    yield 1;
    stage.overlay(player, NIGHTMARE_OVERLAY[0]); // 3816
    yield 1;
    stage.fadeOverlay(player, NIGHTMARE_OVERLAY, false); // 3817
    yield 5;
    yield me("What's going on?", 575); // 3822
    yield me("Hazelmere?", 575);
    yield me("Help me!", 596);
    woken(player); // 3828
    stage.closeChat(player);
    stage.overlay(player, null);
    stage.song(player, WASTE_MUSIC);
    stage.lift(run);
  }

  function* healing(run) {
    const { player } = run;
    yield* stage.arrive(run, GROVE); // 3862, 3864
    stage.turn(player, [0, 10]);
    const dying = stage.setLoc(run, TREE_TILE, TREE.DYING);
    yield 1;
    Scenes.camera(player, CAMERA.move, CAMERA.look); // 3865
    yield 1;
    Scenes.fade(player, false); // 3866
    yield 3;
    stage.animate(player, CHIME.animation); // 3869
    stage.sound(player, CHIME.sound);
    yield 5;
    stage.clearLoc(dying); // 3874
    const changing = stage.setLoc(run, CHANGING_TILE, TREE.CHANGING);
    yield 11;
    stage.clearLoc(changing); // 3885
    stage.setLoc(run, TREE_TILE, TREE.HEALED);
    yield 5;
    healed(player); // 3890
    Scenes.fade(player, true);
    run.at = new Location(...GROVE.at);
    yield* stage.depart(run, HEALING_MUSIC); // 3892, 3894
    yield 2; // 3896
  }

  const cut = (player) => stage.overlay(player, null);
  return {
    nightmare: (player) => stage.play(player, nightmare, { done: afterNightmare, cut }),
    heal: (player) => stage.play(player, healing, { done: afterHealing }),
  };
}

module.exports = { createTree };
