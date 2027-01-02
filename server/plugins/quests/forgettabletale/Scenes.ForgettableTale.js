"use strict";

/**
 * Plays Forgettable Tale...'s held scenes from their recorded timelines: the opening and the drunken dwarf's tale (rsprox.com
 * A 3038ef54154c46ea9989051591be23bb, B f0da29f3acf84751a16bf9cf54d3e906, C 327b24a21c014aa1ae5d4efdccc117b8). Each script
 * counts its ticks from the first fade.
 *
 * - No line of a scene has a "Click here to continue": each stays up until the next, or until an empty box takes its place, and
 *   the scene never waits for the player.
 * - The player is held, and a click, a tab or Escape does nothing.
 *
 * Ours: live plays the opening on the real map; here a scene with a camera plays in a private copy of it, as The Giant Dwarf's
 * does, so that nobody sees or meets the player where the camera needs them. A scene is over at once for a player who dies, logs out
 * or is moved out of it, and when another chat takes the place of its own, which stays; they are then where its script leaves them.
 * A window or a prompt that comes up over it does not end it.
 */
const { createQuestScenes, holdSceneClicks } = require("../QuestScenes");
const { taken } = require("../../world/Landing");

const HUD_UID = (161 << 16) | 8;
const TITLES = 152; // keldagrim_titles
/** The core's: no area song starts over the scene's jingle, nor over the line it ends on (D 138051431dec44398b88a3d836df84a0 t1482). */
const MUSIC_HOLD_ATTRIBUTE = "music:hold";
const RECOVERY_ATTRIBUTE = "quest.forgettable_tale.scene-exit";
/** Live's view and sound beside cutscene_status: the field of view, the draw distance, area sounds at 25%. */
const FOV_CLAMP_VARBIT = 4606;
const DRAW_DISTANCE_OVERRIDE_VARBIT = 18141;
const AREA_SOUNDS_VOLUME_VARP = 5589;
const AREA_SOUNDS_OVERRIDE_VARP = 5588;
const AREA_SOUNDS_VOLUME = 25;
const SET_DRAW_DISTANCE_SCRIPT = 6021;
const SILENCE = 147;
const NO_FADES = { fadeOutDelay: 0, fadeOutSpeed: 0, fadeInDelay: 0, fadeInSpeed: 0 };
/** An instant cut, as the recorded cameras have it. */
const CUT = [232, 232];

/** `drop` and `windowUp`: Talk.ForgettableTale's. The first leaves a make menu up. */
module.exports = function createDirector(api, { drop, windowUp }) {
  const { ActionDialogue, DialogueChainBuilder, Location, NpcDialogue, StatementDialogue, Task, TaskManager } = api.core;
  const Scenes = createQuestScenes(api, { onEnd: copyEnded, recoveryAttribute: RECOVERY_ATTRIBUTE });
  /** Player -> their scene: { script, tick, held, boxed, fade, titles, serial }. */
  const runs = new Map();
  /** Players who still read the line their scene ended on. */
  const reading = new WeakSet();

  const isPlaying = (player) => runs.has(player);

  // ------------------------------------------------------------------ the chat

  /** Shuts the open chatbox. The dialogue manager's chain goes with it, so the next chain starts after. */
  function closeChat(player) {
    const sender = player.getPacketSender(), open = sender.getChatboxGroupId();
    if (open >= 0) sender.closeInterface(open);
  }

  /** `present`, or no chatbox at all, as the scene's chat, with nothing to continue. */
  function holdChat(run, present = null) {
    const { player } = run, manager = player.getDialogueManager();
    if (!present) closeChat(player);
    run.boxed = !!present;
    const box = { execute: () => present && player.getPacketSender().withChatboxOwner(run.owner, present) };
    manager.startDialogues(new DialogueChainBuilder().add(new ActionDialogue(0, box, true)), run.owner);
    run.held = manager.getCurrent();
  }

  function holdsChat(run) {
    const manager = run.player.getDialogueManager(), sender = run.player.getPacketSender();
    if (!manager.isActive() || manager.getOwner() !== run.owner || manager.getCurrent() !== run.held) return false;
    if (run.player.getCreationMenu?.() != null) return false; // it takes the chatbox too
    return run.boxed
      ? sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() === run.owner
      : sender.getChatboxGroupId() < 0;
  }

  /** Drops the scene's own chat; another feature's stays. */
  function dropChat({ player, owner }) {
    drop(player, owner, () => {
      player.getPacketSender().closeChatboxFor(owner);
      if (player.getDialogueManager().getOwner() === owner) player.getDialogueManager().reset();
    });
  }

  // ------------------------------------------------------------------ the screen

  function closeMounts(run) {
    for (const name of ["fade", "titles"]) {
      if (run[name]) run.player.getPacketSender().closeSubInterfaceMount(run[name]);
      run[name] = null;
    }
  }

  function view(player, on) {
    player.getPacketSender().sendVarbit(FOV_CLAMP_VARBIT, on ? 1 : 0)
      .sendConfig(AREA_SOUNDS_VOLUME_VARP, on ? AREA_SOUNDS_VOLUME : 0).sendConfig(AREA_SOUNDS_OVERRIDE_VARP, on ? 1 : 0)
      .sendVarbit(DRAW_DISTANCE_OVERRIDE_VARBIT, on ? 1 : 0).sendInterfaceScript(SET_DRAW_DISTANCE_SCRIPT);
  }

  /** Movement, controls, tabs, camera and view back. */
  function release(run) {
    const { player } = run;
    if (run.cutscene) {
      Scenes.controls(player, false);
      view(player, false);
      player.getPacketSender().sendCameraReset();
    }
    run.cutscene = false;
    player.getMovementQueue().setBlockMovement(false);
  }

  // ------------------------------------------------------------------ what a script's steps use

  function stageFor(run) {
    const { player } = run, sender = player.getPacketSender();
    const aim = (send, [x, y, height], [rate, rate2]) => {
      const at = Scenes.tileFor(Scenes.get(player), [x, y, 0]);
      sender[send](at.getX(), at.getY(), height, { rate, rate2 });
    };
    return {
      fadeOut() { run.fade = Scenes.fade(player, true); },
      fadeIn() { run.fade = Scenes.fade(player, false); },
      /** cutscene_status, no minimap, tabs or menus, and the cutscenes' view. */
      cutscene() {
        run.cutscene = true;
        Scenes.controls(player, true, true);
        view(player, true);
      },
      /** The scene's own copy of the map, the player at `at` in it. */
      copy({ sourceChunk, size, bounds, at }) {
        run.moving = true;
        Scenes.open(player, run.script.name, bounds, { barsFollowers: true, allowSummonPet: false },
          { instance: { sourceChunk, size }, at, exit: run.script.exit });
        run.moving = false;
        run.serial = player.getTeleportSerial();
        run.copied = true;
        player.setPositionToFace(null);
      },
      place(at) {
        Scenes.place(player, at);
        run.serial = player.getTeleportSerial();
      },
      /** Out of the copy to the scene's way out on the real map; the screen is still dark and the player still held. */
      leaveCopy() {
        run.moving = true;
        Scenes.end(player, false, { release: false });
        player.moveTo(new Location(...run.script.exit));
        run.moving = false;
        run.copied = false;
        run.serial = player.getTeleportSerial();
        player.setPositionToFace(null);
      },
      release() {
        release(run);
        player.getMovementQueue().setBlockMovement(true); // until the scene is over
      },
      hush() { holdChat(run); },
      /** Live's empty box. */
      blank() { holdChat(run, () => StatementDialogue.send(player, " ", false)); },
      npcSays(npcId, name, text, head) { holdChat(run, () => new NpcDialogue(0, npcId, text, name, head).sendHeld(player)); },
      silence() { sender.sendSong(SILENCE, NO_FADES); },
      jingle(id, length) { sender.sendJingle(id, length); },
      cameraTo(tile, rates = CUT) { aim("sendCameraMoveTo", tile, rates); },
      lookAt(tile, rates = CUT) { aim("sendCameraLookAt", tile, rates); },
      titles(open) {
        if (open) run.titles = sender.mountSubInterface(HUD_UID, TITLES, 1);
        else if (run.titles) {
          sender.closeSubInterfaceMount(run.titles);
          run.titles = null;
        }
      },
      title(layer, shown) { sender.sendInterfaceDisplayState((TITLES << 16) | layer, !shown); },
    };
  }

  /** A script's steps by tick. */
  function schedule(script, stage) {
    const steps = new Map();
    script.write({ at: (tick, step) => steps.set(tick, [...(steps.get(tick) ?? []), step]), stage });
    return steps;
  }

  // ------------------------------------------------------------------ playing

  /** Whether the player is still where the scene has them, with its chat as it left it. */
  function goesOn(run) {
    const { player } = run;
    return player.isRegistered?.() !== false && !taken(player) && player.getForceMovement?.() == null
      && player.getTeleportSerial() === run.serial && (!run.copied || !!Scenes.get(player)) && holdsChat(run);
  }

  function step(run) {
    for (const act of run.steps.get(run.tick) ?? []) {
      if (runs.get(run.player) !== run) return;
      if (!goesOn(run)) return stop(run);
      act();
    }
    if (runs.get(run.player) === run && run.tick >= run.script.ticks) finish(run);
  }

  /**
   * Plays `script` from its first tick: { name, ticks, exit, music, write({ at, stage }), finished(player) }.
   * False, and nothing done, for a player something else has.
   */
  function play(player, script) {
    if (isPlaying(player) || player.getPrivateArea?.() || taken(player)) return false;
    const run = { player, script, tick: 0, owner: Object.freeze({}), fade: null, titles: null, serial: player.getTeleportSerial(), cutscene: false };
    // One the talk went on beside, such as All Settings: it could not be closed in the scene.
    if ((player.getInterfaceId?.() ?? -1) > 0) player.getPacketSender().sendInterfaceRemoval();
    runs.set(player, run);
    player.getMovementQueue().reset().setBlockMovement(true);
    if (script.music) player.setAttribute(MUSIC_HOLD_ATTRIBUTE, true);
    holdChat(run);
    run.steps = schedule(script, stageFor(run));
    step(run);
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, run, false); }
      execute() {
        if (runs.get(player) !== run) return this.stop();
        if (!goesOn(run)) stop(run);
        else {
          run.tick++;
          step(run);
        }
        if (runs.get(player) !== run) this.stop();
      }
    })());
    return true;
  }

  /** Lets go of everything the scene still holds, but its silence. */
  function letGo(run) {
    runs.delete(run.player);
    dropChat(run);
    closeMounts(run);
    release(run);
  }

  const sing = (player) => player.setAttribute(MUSIC_HOLD_ATTRIBUTE, false);

  function finish(run) {
    const { player, script } = run;
    letGo(run);
    if (script.music) reading.add(player);
    // The quest's talks end under a window or a prompt, so none begins under one.
    if (!windowUp(player)) script.finished(player);
    lineClosed({ player });
  }

  /** The area's song comes as the line the scene ended on closes, whatever closes it. */
  function lineClosed({ player }) {
    if (reading.has(player) && player.getPacketSender().getChatboxGroupId() < 0 && reading.delete(player)) sing(player);
  }

  const dead = (player) => (player.getHitpoints?.() ?? 1) <= 0 || player.isDyingReturn?.() === true;

  /** Cut short: the player is put where the script leaves them, the dead too, unless a teleport has them. */
  function stop(run, logout = false) {
    const { player } = run;
    if (runs.get(player) !== run) return;
    const inCopy = run.copied && !!Scenes.get(player);
    letGo(run);
    if (run.script.music) sing(player);
    if (!inCopy) return;
    player.setForceMovement(null); // one begun in the copy would land on the copy's coordinates
    Scenes.end(player, logout);
    if (!logout && (dead(player) || !taken(player))) player.moveTo(new Location(...run.script.exit));
  }

  /** The copy has lost its player (a teleport, a move by something else, a logout). */
  function copyEnded(player, scene, logout) {
    const run = runs.get(player);
    if (!run || run.moving) return;
    run.copied = false;
    stop(run, logout);
  }

  function died(player) {
    const run = runs.get(player);
    if (run) stop(run);
  }

  function loggedOut({ player }) {
    const run = runs.get(player);
    if (run) stop(run, true);
  }

  holdSceneClicks(api, isPlaying, died);
  api.onCustomEvent("interface:closed", lineClosed);
  api.onPlayerLogout(loggedOut);

  return { play, isPlaying };
};
