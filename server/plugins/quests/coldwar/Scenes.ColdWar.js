/**
 * Cold War's scenes and journeys, as the user's revision 243.1 capture (ColdWar.bin) plays them; ticks are that
 * recording's.
 *
 * - Larry's teleports (zoo to iceberg t272-283, Lumbridge to zoo): fade out, the move three ticks later with the fade in.
 * - The boats (21175 on the iceberg, 21177 and Larry at Rellekka and the zoo): fade out, two ticks later the ship journey (505)
 *   with its song, jingle and moving model, the landing at +9 outward or +10 back. Live has the player on a ship of their own meanwhile,
 *   which the journey hides; ours stays on the quay.
 * - The observation (t397-433, replayed at t448-473): a copy of the iceberg with the player on 2667,3989,1 and the two
 *   cutscene penguins (832) walking in to meet; the observer-eyes overlay (504) in the atmosphere slot. After Larry's lines
 *   the penguin plays the greeting's three emotes three ticks apart, the screen cuts to black six ticks later and the player
 *   is back on their tile.
 * - The bards (t3365-3410): a copy of their room with Ping (836) and Pong (838), swapped for their playing forms (835, 837) as
 *   the song starts; the guard (833) comes in, shouts three lines overhead and the player slips out; peng_multi_kgp = 2.
 * - Pescaling Pax (t3420-3479): "You are caught." as the player reaches the war room, and a copy of it. The suit is taken and
 *   the player lands in the Icelords' pen.
 * - The war plans (t3614-3636): after Larry's last line, a copy of the war room with the camera sweeping round it a step a
 *   tick; the quest completes and the player is back where they stood.
 *
 * The scenes' ticks are also in rsprox.com recordings of normal worlds (A 300c2e36841f43ea9c1ae44288bc0a0e, B
 * 93016b8ba75f4a3390e0351f3ffc9e04, C 6ea42b7da4a64bd783eba09f208e19a3), cited where they are followed. For the bards, Pax, plans and breach we
 * count a map load as one tick. This is our approximation. Both breach reports arrive at +1 but the falls differ by a tick.
 */
const { createQuestScenes } = require("../QuestScenes");
const { taken } = require("../../world/Landing");

const EXIT_ATTRIBUTE = "cold-war:scene-exit";
const FADE_TICKS = 3;
const SEA = { SONG: 147, JINGLE: 171, JINGLE_MS: 4200, OUTWARD: "peng_map_interface_outward", RETURN: "peng_map_interface_return" };
const MAIN_MODAL_UID = (161 << 16) | 16;
const ATMOSPHERE_UID = (161 << 16) | 1;

const ICEBERG = [2660, 3989, 1];
const RELLEKKA = [2706, 3735, 0];
const ZOO = [2595, 3266, 0]; // t1717

const OBSERVATION = {
  instance: { sourceChunk: [2640 >> 3, 3968 >> 3], size: 5 },
  bounds: [[2640, 2679, 3968, 4007, 1]],
  at: [2667, 3989, 1],
  penguins: [{ from: [2672, 3996, 1], to: [2667, 3996, 1] }, { from: [2660, 3996, 1], to: [2665, 3996, 1] }],
  camera: [[2666, 3992, 275], [2666, 4007, 225], { rate: 90, rate2: 90 }],
};
const BARDS = {
  instance: { sourceChunk: [2656 >> 3, 10384 >> 3], size: 4 },
  bounds: [[2656, 2687, 10384, 10415, 0]],
  at: [2666, 10397, 0],
  exit: [2662, 10396, 0],
  ping: [2668, 10397, 0],
  pong: [2668, 10395, 0],
  guard: [2665, 10395, 0],
  guardStands: [2667, 10396, 0],
  /** Where the player's walk out of the room goes; the cut comes on the way. */
  door: [2663, 10396, 0],
  camera: [[2663, 10396, 300], [2666, 10396, 300], { rate: 90, rate2: 90 }],
  guardLines: ["All right, that's enough racket.", "Shut those instruments up or I'm throwing you in solitary!", "I don't care if your vibes are harmonious!"],
};
const PAX = {
  instance: { sourceChunk: [2664 >> 3, 10408 >> 3], size: 3 },
  bounds: [[2664, 2687, 10408, 10431, 0]],
  at: [2674, 10417, 0],
  pen: [2645, 10424, 0],
  pax: [2679, 10419, 0],
  /** Where he looks at first, then the way he comes over. */
  map: [2675, 10411],
  comesFrom: [2679, 10420, 0],
  comesTo: [2676, 10419, 0],
  nearest: [2675, 10419, 0],
  guards: [[2674, 10416, 0], [2675, 10418, 0]],
  camera: [[2676, 10414, 300], [2672, 10423, 300], { rate: 1, rate2: 90 }, { rate: 50, rate2: 50 }],
  atHisMap: [[2680, 10415, 225], [2675, 10423, 150], { rate: 5, rate2: 5 }],
  overview: [[2676, 10414, 300], [2672, 10423, 300], { rate: 3, rate2: 3 }, { rate: 5, rate2: 5 }],
};
const WAR_PLANS = {
  instance: { sourceChunk: [2672 >> 3, 10400 >> 3], size: 3 },
  bounds: [[2672, 2695, 10400, 10423, 0]],
  at: [2680, 10416, 0],
  first: [[2678, 10404, 300], [2678, 10412, 300], { rate: 1, rate2: 90 }, { rate: 90, rate2: 90 }],
  /** t3621-3627, one a tick. */
  sweep: [
    [[2680, 10404, 325], [2678, 10412, 300]], [[2681, 10405, 325], [2676, 10412, 300]],
    [[2682, 10406, 325], [2672, 10410, 300]], [[2682, 10407, 375], [2672, 10410, 300]],
    [[2682, 10409, 375], [2673, 10405, 300]], [[2681, 10410, 400], [2673, 10401, 300]],
    [[2680, 10409, 425], [2676, 10401, 300]],
  ],
};

module.exports = function createColdWarScenes(api, ids, talks) {
  const { Animation, Graphic, Location } = api.core;
  const { NPC, SEQ, GFX, IF, SYNTH } = ids;
  const Scenes = createQuestScenes(api, { ownHold: true, onEnd: sceneEnded, recoveryAttribute: EXIT_ATTRIBUTE });

  // The scenes' own tracks (live plays them as the copy goes up, unlocking them the first time): Penguin Plots for
  // the observation and Pax (t403, t3453), The Penguin Bards for the song (t3368). The area's track comes back after.
  const TRACK = { PENGUIN_PLOTS: 219, PENGUIN_BARDS: 218 };
  const SONG_FADES = { fadeOutDelay: 0, fadeOutSpeed: 60, fadeInDelay: 60, fadeInSpeed: 0 };

  function playSceneSong(player, trackId) {
    api.emitCustomEvent("music:unlock-track", { player, trackId });
    player.getPacketSender().sendSong?.(trackId, SONG_FADES);
  }

  function restoreAreaSong(player) {
    const track = player.getSession?.()?.getCurrentMusicTrack?.();
    if (Number.isInteger(track) && track >= 0) player.getPacketSender().sendSong?.(track, SONG_FADES);
  }
  /** Players who say "Urrrrrgh!" on their next step after a breach. */
  const groggy = new WeakSet();
  /** player -> ending(logout): what a scene commits as it ends, whichever way (its last line, a logout). */
  const endings = new WeakMap();

  // Fades and the observation eyes share this slot with other scenes, even with the same group.
  const overlays = new WeakSet();
  function fade(player, out, cycles) {
    const sender = player.getPacketSender();
    const current = sender.getSubInterfaceAt(ATMOSPHERE_UID);
    if (!out && current && !overlays.has(current)) return;
    const mount = Scenes.fade(player, out, cycles);
    if (mount) overlays.add(mount);
  }

  function sceneEnded(player, scene, logout) {
    const sender = player.getPacketSender();
    const current = sender.getSubInterfaceAt(ATMOSPHERE_UID);
    if (overlays.has(current)) sender.closeSubInterfaceMount(current);
    const ending = endings.get(player);
    endings.delete(player);
    ending?.(logout);
  }

  const toLocation = ([x, y, z = 0]) => new Location(x, y, z);

  /** Player -> the timed steps they are held for, with the move serial and initial hold generation. */
  const sequences = new WeakMap();
  const isHeld = (player) => sequences.has(player) || Scenes.get(player) != null;

  // Movement ownership is checked by QuestScenes. Its controls also reset targeting.
  const generation = (player) => player.getMovementQueue().getBlockMovementGeneration();
  function release(player) {
    const job = sequences.get(player);
    const preserve = job && job.hold !== generation(player) && player.isUntargetable();
    fade(player, false);
    Scenes.controls(player, false);
    if (preserve) player.setUntargetable(true);
  }

  function interrupted(player, job, fastForward = false) {
    return (player.isRegistered() === false && !(fastForward && player.isLoggingOut?.()))
      || taken(player) || player.getForceMovement() != null || player.getTeleportSerial() !== job.serial;
  }

  /**
   * Runs `steps` ([ticks from now, action], in order) for a held player. One who dies, leaves or is moved by anything but the
   * steps is let go on the next tick, with no later step; `cut` then runs. False for a player already held.
   */
  function sequence(player, steps, cut = null) {
    if (isHeld(player) || taken(player)) return false;
    const job = { tick: 0, serial: player.getTeleportSerial(), steps: [...steps] };
    sequences.set(player, job);
    const advance = () => {
      if (sequences.get(player) !== job) return;
      if (interrupted(player, job)) {
        release(player);
        sequences.delete(player);
        cut?.();
        return;
      }
      while (job.steps[0]?.[0] === job.tick) {
        const [, action] = job.steps.shift();
        if (!job.steps.length) sequences.delete(player);
        action();
        job.hold ??= generation(player);
        job.serial = player.getTeleportSerial();
      }
      if (sequences.get(player) !== job) return;
      job.tick += 1;
      Scenes.later(player, 1, advance);
    };
    advance();
    return true;
  }

  function fadeOut(player) {
    Scenes.controls(player, true);
    fade(player, true);
  }

  /** Fades out, runs `move` after three ticks and fades back in with it. */
  function fadeMove(player, move) {
    return sequence(player, [[0, () => fadeOut(player)], [FADE_TICKS, () => {
      move();
      release(player);
    }]]);
  }

  /** Larry's teleport (t272-283; rsprox.com 300c2e36 t1556-1559). */
  function teleport(player, tile) {
    fadeMove(player, () => player.moveTo(toLocation(tile)));
  }

  // Logout removes the interface and deregisters the player before saving. Keep the voyage itself until release.
  const voyages = new Map();
  function settleVoyage({ player }) {
    voyages.get(player)?.();
  }

  function settleVoyages() {
    for (const settle of voyages.values()) settle();
  }

  /** A boat (A t1492-1503, C t3729-3740 and t4776-4786). */
  function sail(player, toIceberg) {
    const { CacheDefinitions } = api.core, sender = player.getPacketSender();
    const landing = toIceberg ? 9 : 10;
    const opens = sender.getInterruptibleInterfaceOpens();
    const windows = player.getInterfaceOpens();
    const departure = player.getLocation().clone();
    let ship, landed = false;
    const land = () => {
      if (landed) return;
      landed = true;
      player.moveTo(toLocation(toIceberg ? ICEBERG : RELLEKKA));
    };
    const ashore = () => {
      voyages.delete(player);
      restoreAreaSong(player);
      if (!ship) return;
      const current = sender.getSubInterfaceAt(MAIN_MODAL_UID);
      if (player.getInterfaceId() === IF.SHIP_JOURNEY && (current === ship || current?.groupId !== IF.SHIP_JOURNEY)) {
        player.setInterfaceId(-1);
      }
      sender.closeSubInterfaceMount(ship);
    };
    const started = sequence(player, [[0, () => fadeOut(player)], [2, () => {
      // A bank, prompt or other modal opened during the fade keeps its window.
      if (player.getInterfaceOpens() !== windows || player.getInterfaceId() >= 0
        || sender.getInterruptibleInterfaceOpens() !== opens || sender.getSubInterfaceAt(MAIN_MODAL_UID)) return;
      sender.sendSong(SEA.SONG);
      sender.sendJingle(SEA.JINGLE, SEA.JINGLE_MS);
      player.setInterfaceId(IF.SHIP_JOURNEY);
      ship = sender.mountSubInterface(MAIN_MODAL_UID, IF.SHIP_JOURNEY, 0);
      sender.sendInterfaceAnimation(CacheDefinitions.getComponentId("peng_ship_journey:misc_shipmodel"),
        CacheDefinitions.getSeqId(toIceberg ? SEA.OUTWARD : SEA.RETURN));
    }], [landing, land], [landing + 1, () => { // Our map-load allowance. Recorded closes range from +1 to +3 after landing.
      ashore();
      release(player);
    }]], ashore);
    if (!started) return;
    const job = sequences.get(player);
    voyages.set(player, () => {
      if (!interrupted(player, job, true) && departure.equals(player.getLocation())) land();
      ashore();
      release(player);
      sequences.delete(player);
    });
  }

  function cinematic(scene, player, [move, look, rates, lookRates]) {
    Scenes.controls(player, true, true);
    scene.hold = generation(player);
    Scenes.camera(player, move, look, rates, lookRates ?? rates);
  }

  /** Into a scene's copy: the talk goes on there. */
  function open(player, name, scene, exit) {
    const opened = Scenes.open(player, name, scene.bounds, {}, { instance: scene.instance, at: scene.at, exit });
    talks.moved(player);
    return opened;
  }

  /** Back on the real map, on `tile`. */
  function leave(player, tile) {
    Scenes.end(player, false);
    player.moveTo(tile);
    talks.moved(player);
    restoreAreaSong(player);
    fade(player, false);
  }

  /** A scene's talk is over before the scene is (another box or window in its place): nothing would end the scene. */
  function talkOver(player) {
    const scene = Scenes.get(player);
    if (!scene?.talking) return;
    scene.talking = false;
    if (taken(player) || !scene.area.contains(player.getLocation())) Scenes.end(player, false);
    else leave(player, scene.returnTo ?? toLocation(scene.exit));
  }

  /**
   * The observation (rsprox.com 6ea42b7d t3634-3666): the copy three ticks after the fade, the camera the tick after, and
   * two ticks on the eyes in the fade's place, with the song and Larry's "Look, here come two penguins now." (`resume`).
   */
  function startObservation(player, resume) {
    const back = player.getLocation().clone();
    sequence(player, [[0, () => fadeOut(player)], [FADE_TICKS, () => {
      if (!talks.going(player)) return release(player);
      const scene = open(player, "cold-war:observation", OBSERVATION, [back.getX(), back.getY(), back.getZ()]);
      scene.returnTo = back;
      scene.talking = true;
      scene.penguins = OBSERVATION.penguins.map(({ from, to }) => {
        const npc = Scenes.actor(scene, NPC.CUTSCENE_PENGUIN, from);
        Scenes.walk(npc, to);
        return npc;
      });
      Scenes.controls(player, true, true);
      Scenes.later(scene, 1, () => cinematic(scene, player, OBSERVATION.camera));
      Scenes.later(scene, 3, () => {
        const eyes = player.getPacketSender().mountSubInterface(ATMOSPHERE_UID, IF.OBSERVER_EYES, 1);
        if (eyes) overlays.add(eyes);
        playSceneSong(player, TRACK.PENGUIN_PLOTS);
        resume();
      });
    }]]);
  }

  /** The greeting (t420-426), the cut to black (t432) and the way back (t433). `done` runs on the real map. */
  function endObservation(player, moves, done) {
    const scene = Scenes.get(player);
    if (!scene || scene.name !== "cold-war:observation") {
      done?.();
      return;
    }
    scene.talking = false;
    const [first, second] = scene.penguins;
    first?.setPositionToFace?.(second.getLocation());
    second?.setPositionToFace?.(first.getLocation());
    moves.forEach((move, index) => {
      Scenes.later(scene, index * 3, () => first?.performAnimation(new Animation(ids.EMOTES[move].seq)));
    });
    // t432: a cut to black, then the real map and the fade-in (t433).
    Scenes.later(scene, 12, () => fade(player, true, 1));
    Scenes.later(scene, 13, () => {
      leave(player, scene.returnTo);
      done?.();
    });
  }

  /**
   * The bards' room (t3365-3373; rsprox.com 93016b8b t3588-3596): the camera and the fade in the tick after the copy, the
   * song's first line four ticks on (`resume`). `ended` runs as the scene ends.
   */
  function startBards(player, resume, ended) {
    const lost = () => {
      release(player);
      ended?.();
    };
    sequence(player, [[0, () => fadeOut(player)], [FADE_TICKS, () => {
      if (!talks.going(player)) return lost();
      const scene = open(player, "cold-war:bards", BARDS, BARDS.exit);
      if (ended) endings.set(player, ended);
      scene.talking = true;
      scene.ping = Scenes.actor(scene, NPC.PING_INSTRUMENT, BARDS.ping, [BARDS.at[0], BARDS.at[1]]);
      scene.pong = Scenes.actor(scene, NPC.PONG_INSTRUMENT, BARDS.pong, [BARDS.at[0], BARDS.at[1]]);
      Scenes.controls(player, true, true);
      playSceneSong(player, TRACK.PENGUIN_BARDS);
      Scenes.later(scene, 1, () => {
        cinematic(scene, player, BARDS.camera);
        fade(player, false);
      });
      Scenes.later(scene, 5, () => resume());
    }]], ended);
  }

  const bardsScene = (player) => (Scenes.get(player)?.name === "cold-war:bards" ? Scenes.get(player) : null);

  /** The player turns to the bard who speaks. */
  function faceBard(player, who) {
    if (bardsScene(player)) Scenes.face(player, [BARDS[who][0], BARDS[who][1]]);
  }

  /**
   * Wait for Continue on the count-in. Ping speaks three ticks after both bards get ready.
   * We choose ready at +1 (300c2e36 3880/3881/3884, 93016b8b 3599/3600/3603).
   * In e11421ff t3251-3261 they get ready on Continue itself (3256/3256/3259).
   */
  function bardsReady(player, resume) {
    const scene = bardsScene(player);
    if (!scene) return resume();
    Scenes.later(scene, 1, () => {
      scene.ping?.performAnimation(new Animation(SEQ.COWBELL_READY));
      scene.pong?.performAnimation(new Animation(SEQ.BONGO_READY));
    });
    Scenes.later(scene, 4, () => resume());
  }

  /** The song starts (t3382): the playing forms. */
  function bardsPlay(player) {
    const scene = bardsScene(player);
    if (!scene) return;
    Scenes.removeActor(scene, scene.ping);
    Scenes.removeActor(scene, scene.pong);
    scene.ping = Scenes.actor(scene, NPC.PING_PLAYING, BARDS.ping, [BARDS.at[0], BARDS.at[1]]);
    scene.pong = Scenes.actor(scene, NPC.PONG_PLAYING, BARDS.pong, [BARDS.at[0], BARDS.at[1]]);
  }

  /** The guard comes in (300c2e36 t3926-3933) and shouts twice; the player's thought comes with the second (`resume`). */
  function bardsGuard(player, resume) {
    const scene = bardsScene(player);
    if (!scene) return resume();
    const guard = scene.guard = Scenes.actor(scene, NPC.KGP_CUTSCENE, BARDS.guard);
    Scenes.walk(guard, BARDS.guardStands);
    Scenes.later(scene, 5, () => {
      Scenes.face(guard, [BARDS.ping[0], BARDS.ping[1]]);
      guard.forceChat(BARDS.guardLines[0]);
    });
    Scenes.later(scene, 7, () => {
      guard.forceChat(BARDS.guardLines[1]);
      resume();
    });
  }

  /** The guard's last shout as the player slips out of the door, and the cut back (300c2e36 t3937-3940). */
  function endBards(player, done) {
    const scene = bardsScene(player);
    if (!scene) return done?.();
    scene.talking = false;
    scene.guard?.forceChat(BARDS.guardLines[2]);
    fade(player, true);
    if (scene.hold === generation(player)) {
      player.getMovementQueue().setBlockMovement(false);
      Scenes.walk(player, BARDS.door);
    }
    Scenes.later(scene, FADE_TICKS, () => {
      leave(player, toLocation(BARDS.exit));
      done?.();
    });
  }

  /**
   * Pax's scene (rsprox.com 93016b8b t3702-3709): the camera and the fade in the tick after the copy, then three ticks on the
   * closer shot, Pax at his map and his first line (`resume`). `ended` runs as the scene ends.
   */
  function startCaught(player, resume, ended) {
    sequence(player, [[0, () => fadeOut(player)], [FADE_TICKS, () => {
      const scene = open(player, "cold-war:caught", PAX, PAX.pen);
      if (ended) endings.set(player, ended);
      Scenes.controls(player, true, true);
      playSceneSong(player, TRACK.PENGUIN_PLOTS);
      Scenes.later(scene, 1, () => {
        cinematic(scene, player, PAX.camera);
        fade(player, false);
      });
      Scenes.later(scene, 4, () => {
        cinematic(scene, player, PAX.atHisMap);
        scene.pax = Scenes.actor(scene, NPC.PAX_CUTSCENE, PAX.pax, PAX.map);
        Scenes.face(player, [PAX.pax[0], PAX.pax[1]]);
        scene.talking = true;
        resume();
      });
    }]]);
  }

  const paxScene = (player) => (Scenes.get(player)?.name === "cold-war:caught" ? Scenes.get(player) : null);

  /** "It appears we have a visitor!" (93016b8b t3713). */
  function paxClaps(player) {
    paxScene(player)?.pax?.performAnimation(new Animation(SEQ.CLAP));
  }

  /** The anti-magic (93016b8b t3716-3719): two guards beside the player, the first shot again, and Pax comes over. */
  function paxComes(player) {
    const scene = paxScene(player);
    if (!scene) return;
    Scenes.removeActor(scene, scene.pax);
    PAX.guards.forEach((tile) => Scenes.actor(scene, NPC.KGP_CUTSCENE, tile, [PAX.at[0], PAX.at[1]]));
    scene.pax = Scenes.actor(scene, NPC.PAX_CUTSCENE, PAX.comesFrom, [PAX.at[0], PAX.at[1]]);
    Scenes.walk(scene.pax, PAX.comesTo);
    cinematic(scene, player, PAX.overview);
  }

  /** The suit in his flippers, a step nearer (93016b8b t3720-3721). */
  function paxNears(player) {
    const scene = paxScene(player);
    if (scene) Scenes.later(scene, 1, () => Scenes.walk(scene.pax, PAX.nearest));
  }

  function paxWaves(player) {
    paxScene(player)?.pax?.performAnimation(new Animation(SEQ.WAVE));
  }

  /** Into the pen (t3479; 93016b8b t3730-3733). */
  function endCaught(player, done) {
    const scene = paxScene(player);
    if (!scene) return done?.();
    scene.talking = false;
    fade(player, true);
    Scenes.later(scene, FADE_TICKS, () => {
      leave(player, toLocation(PAX.pen));
      done?.();
    });
  }

  /** The KGP breach (t3065-3080; rsprox.com 93016b8b t3209-3224). */
  function breach(player) {
    let guard = null;
    const removeGuard = () => { if (guard?.isRegistered?.()) api.removeNpc(guard); };
    sequence(player, [[0, () => {
      Scenes.controls(player, true);
      player.sendMessage("The KGP thinks you are a threat.");
      const at = player.getLocation(), sender = player.getPacketSender();
      guard = api.spawnNpc({ id: NPC.KGP_AGENT, x: at.getX(), y: at.getY() - 1, z: at.getZ(), owner: player, ownerOnly: true });
      if (!guard) return;
      guard.__skipDefaultRespawn = true;
      const tile = guard.getLocation().clone();
      sender.sendGlobalGraphic(Graphic.atHeight(GFX.SMOKEPUFF, 124), tile);
      sender.sendAreaSound(SYNTH.SMOKEPUFF, tile.getX(), tile.getY(), tile.getZ(), 1, 0, 5);
      guard.setPositionToFace(at);
      guard.forceChat("There's been a breach! Red alert!");
    }], [3, () => {
      guard?.performAnimation(new Animation(SEQ.FLAP));
      player.getPacketSender().sendSoundEffect(SYNTH.PENGUIN_CALL, 1, 0);
    }], [4, () => {
      player.performAnimation(new Animation(SEQ.HUMAN_DEATH));
      fade(player, true);
    }], [8, () => {
      removeGuard();
      player.moveTo(toLocation(ICEBERG));
    }], [9, () => player.performAnimation(new Animation(SEQ.HUMAN_DEATH))], [12, () => {
      player.performGraphic(Graphic.atHeight(GFX.STUNNED, 124));
      player.getPacketSender().sendSoundEffect(SYNTH.STUNNED, 1, 0);
      fade(player, false);
    }], [15, () => {
      player.performAnimation(Animation.DEFAULT_RESET_ANIMATION);
      Scenes.controls(player, false);
      groggy.add(player);
    }]], () => {
      removeGuard();
      player.performAnimation(Animation.DEFAULT_RESET_ANIMATION);
    });
  }

  /** "Urrrrrgh!" on the first step after a breach (the transcript's 0BlU-b). */
  function moved(player) {
    if (!groggy.has(player)) return;
    groggy.delete(player);
    player.forceChat("Urrrrrgh!");
  }

  /**
   * The war plans (t3614-3636; rsprox.com 93016b8b t3899-3919); `complete` runs on the last sweep (t3630), and the screen comes
   * back the tick after the iceberg does.
   */
  function warPlans(player, complete) {
    const back = player.getLocation().clone();
    sequence(player, [[0, () => fadeOut(player)], [FADE_TICKS, () => {
      const scene = open(player, "cold-war:war-plans", WAR_PLANS, [back.getX(), back.getY(), back.getZ()]);
      endings.set(player, (logout) => {
        if (logout) complete();
      });
      Scenes.controls(player, true, true);
      playSceneSong(player, TRACK.PENGUIN_PLOTS);
      Scenes.later(scene, 1, () => {
        cinematic(scene, player, WAR_PLANS.first);
        fade(player, false);
      });
      WAR_PLANS.sweep.forEach(([move, look], index) => {
        Scenes.later(scene, 4 + index, () => Scenes.camera(player, move, look, { rate: 5, rate2: 5 }));
      });
      Scenes.later(scene, 13, () => {
        endings.delete(player);
        complete();
        fade(player, true);
        Scenes.later(scene, FADE_TICKS, () => {
          Scenes.end(player, false);
          player.moveTo(back);
          restoreAreaSong(player);
          Scenes.later(player, 1, () => fade(player, false));
        });
      });
    }]]);
  }

  return {
    Scenes, teleport, sail, settleVoyage, settleVoyages, startObservation, endObservation, startBards, bardsReady, bardsPlay, bardsGuard, endBards,
    startCaught, paxClaps, paxComes, paxNears, paxWaves, endCaught, talkOver, faceBard, isHeld, sequence, fadeOut, fadeMove, release, breach, moved, warPlans, ICEBERG, RELLEKKA, ZOO,
    inScene: (player) => Scenes.get(player) != null,
    inPen: (player) => player.getLocation().equals(toLocation(PAX.pen)),
  };
};
