"use strict";

/**
 * Plays Forgettable Tale...'s held scenes from their recorded timelines: the opening, the drunken dwarf's tale, the Red Axe's
 * meeting and the end in the pub (rsprox.com A 3038ef54154c46ea9989051591be23bb, B f0da29f3acf84751a16bf9cf54d3e906,
 * C 327b24a21c014aa1ae5d4efdccc117b8). Each script counts its ticks from the first fade.
 *
 * - No line of a scene has a "Click here to continue": each stays up until the next, or until an empty box takes its place, and
 *   the scene never waits for the player. A speaker's words also come over their head, in the recorded pieces, three ticks apart.
 * - The player is held, and a click, a tab or Escape does nothing.
 *
 * Ours: live plays the opening on the real map; here every scene with a camera plays in a private copy of it, as live's other two
 * do, so that nobody sees or meets the player where the camera needs them. A scene is over at once for a player who dies, logs out
 * or is moved out of it, and when something else takes their screen or chatbox; they are then where its script leaves them, and
 * what took its place stays.
 */
const { createQuestScenes, holdSceneClicks } = require("../QuestScenes");
const { taken } = require("../../world/Landing");

const TOPLEVEL = 161 << 16;
const ATMOSPHERE_UID = TOPLEVEL | 1;
const HUD_UID = TOPLEVEL | 8;
const MODAL_UID = TOPLEVEL | 16;
const TITLES = 152; // keldagrim_titles
const SHOUT_TICKS = 3;
/** The core's: no area song starts over the scene's jingle, and either of Keldagrim's does as it is let go (395 in A and C, 396 in B). */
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

/** `drop`: Talk.ForgettableTale's, which leaves a make menu up. */
module.exports = function createDirector(api, { drop }) {
  const { ActionDialogue, Animation, DialogueChainBuilder, Flag, Graphic, Location, NpcDialogue, PlayerDialogue, Projectile, StatementDialogue, Task, TaskManager } = api.core;
  const Scenes = createQuestScenes(api, { onEnd: copyEnded, recoveryAttribute: RECOVERY_ATTRIBUTE });
  /** Player -> their scene: { script, tick, chat, fade, titles, serial, stance }. */
  const runs = new Map();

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

  function ownsScreen(run) {
    const sender = run.player.getPacketSender();
    return !sender.hasInputPrompt?.() && run.player.getCreationMenu?.() == null && [ATMOSPHERE_UID, HUD_UID, MODAL_UID].every((uid) => {
      const mount = sender.getSubInterfaceAt(uid);
      return !mount || mount === run.fade || mount === run.titles;
    });
  }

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
    player.getMovementQueue().clearHeldStep().setBlockMovement(false);
  }

  function stand(run) {
    const { player } = run;
    if (run.stance === undefined) return;
    if (player.getRenderAnimations() === run.stance) player.setRenderAnimations(run.before);
    run.stance = undefined;
    player.performAnimation(Animation.DEFAULT_RESET_ANIMATION);
    player.getUpdateFlag().flag(Flag.APPEARANCE);
  }

  // ------------------------------------------------------------------ what a script's steps use

  function stageFor(run) {
    const { player } = run, sender = player.getPacketSender();
    const scene = () => Scenes.get(player);
    const stage = {
      player,
      fadeOut() { run.fade = Scenes.fade(player, true); },
      fadeIn() { run.fade = Scenes.fade(player, false); },
      /** cutscene_status, no minimap, tabs or menus, and the cutscenes' view. */
      cutscene() {
        run.cutscene = true;
        Scenes.controls(player, true, true);
        view(player, true);
      },
      /** The scene's own copy of the map, the player at `at` in it. */
      copy({ sourceChunk, size, bounds, at, exit }) {
        run.moving = true;
        Scenes.open(player, run.script.name, bounds, { barsFollowers: true, allowSummonPet: false }, { instance: { sourceChunk, size }, at, exit });
        run.moving = false;
        run.serial = player.getTeleportSerial();
        run.copied = true;
        player.setPositionToFace(null);
      },
      place(at) {
        Scenes.place(player, at);
        run.serial = player.getTeleportSerial();
      },
      /** Out of the copy, onto the real map; the screen is still dark and the player still held. */
      leaveCopy(at) {
        run.moving = true;
        Scenes.end(player, false, { release: false });
        player.moveTo(new Location(...at));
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
      /** Live's empty box between two lines. */
      blank() { holdChat(run, () => StatementDialogue.send(player, " ", false)); },
      say(text, head) { holdChat(run, () => new PlayerDialogue(0, text, head).sendHeld(player)); },
      npcSays(npcId, name, text, head) { holdChat(run, () => new NpcDialogue(0, npcId, text, name, head).sendHeld(player)); },
      silence() { sender.sendSong(SILENCE, NO_FADES); },
      jingle(id, length) { sender.sendJingle(id, length); },
      sound(id, { loops = 1, delay = 0 } = {}) { sender.sendSoundEffect(id, loops, delay, 1); },
      cameraTo([x, y, height], [rate, rate2] = CUT) {
        const at = Scenes.tileFor(scene(), [x, y, 0]);
        sender.sendCameraMoveTo(at.getX(), at.getY(), height, { rate, rate2 });
      },
      lookAt([x, y, height], [rate, rate2] = CUT) {
        const at = Scenes.tileFor(scene(), [x, y, 0]);
        sender.sendCameraLookAt(at.getX(), at.getY(), height, { rate, rate2 });
      },
      titles(open) {
        if (open) run.titles = sender.mountSubInterface(HUD_UID, TITLES, 1);
        else if (run.titles) {
          sender.closeSubInterfaceMount(run.titles);
          run.titles = null;
        }
      },
      title(layer, shown) { sender.sendInterfaceDisplayState((TITLES << 16) | layer, !shown); },
      actor(id, at, facing) { return Scenes.actor(scene(), id, at, facing); },
      loc(object) { return Scenes.loc(scene(), object); },
      removeLoc(object) { api.core.ObjectManager.deregister(object, true); },
      face(mobile, at) { Scenes.face(mobile, at); },
      walk(mobile, at) {
        mobile.setPositionToFace(null);
        Scenes.walk(mobile, at);
      },
      /** One tile on from where they stand. */
      nudge(mobile, dx, dy) {
        const at = mobile.getLocation();
        mobile.setPositionToFace(null);
        Scenes.walk(mobile, new Location(at.getX() + dx, at.getY() + dy, at.getZ()));
      },
      step(dx, dy) {
        player.setPositionToFace(null);
        player.getMovementQueue().stepWhileHeld(dx, dy);
      },
      animate(mobile, seq, delay = 0) { mobile.performAnimation(new Animation(seq, delay)); },
      cast(mobile, seq, spotanim, height) {
        mobile.performAnimation(new Animation(seq));
        mobile.performGraphic(Graphic.atHeight(spotanim, height));
      },
      bolt(from, { id, start, end, startHeight, endHeight, angle, progress }) {
        Projectile.createProjectile(from, player, id, start, end, startHeight, endHeight).withAngle(angle).withProgress(progress).sendProjectile();
      },
      /** How the player stands, by the seven stance animations. */
      stance(animations) {
        if (run.stance === undefined) run.before = player.getRenderAnimations();
        run.stance = animations;
        player.setRenderAnimations(animations);
        player.getUpdateFlag().flag(Flag.APPEARANCE);
      },
      stand() { stand(run); },
    };
    return stage;
  }

  /** A script's steps by tick, with the pieces of what is said over a speaker's head on theirs. */
  function schedule(script, stage) {
    const steps = new Map();
    const at = (tick, step) => steps.set(tick, [...(steps.get(tick) ?? []), step]);
    /** `pieces`: the words as they come over the speaker's head; `speaker()`: who. */
    const shout = (tick, speaker, pieces) => pieces.forEach((piece, index) =>
      at(tick + index * SHOUT_TICKS, () => speaker()?.forceChat(piece.replaceAll("[player name]", () => stage.player.getDisplayName()))));
    script.write({ at, shout, stage });
    return steps;
  }

  // ------------------------------------------------------------------ playing

  /** Whether the player is still where the scene has them, with its chat and its screen as it left them. */
  function goesOn(run) {
    const { player } = run;
    return player.isRegistered?.() !== false && !taken(player) && player.getForceMovement?.() == null
      && player.getTeleportSerial() === run.serial && (!run.copied || !!Scenes.get(player)) && holdsChat(run) && ownsScreen(run);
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
   * Plays `script` from its first tick: { name, ticks, exit, write({ at, shout, stage }), finished(player), broken?(player) }.
   * False, and nothing done, for a player something else has.
   */
  function play(player, script) {
    if (isPlaying(player) || player.getPrivateArea?.() || taken(player)) return false;
    const run = { player, script, tick: 0, owner: Object.freeze({}), fade: null, titles: null, serial: player.getTeleportSerial(), cutscene: false };
    if (!ownsScreen(run)) return false;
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

  /** Lets go of everything the scene still holds. */
  function letGo(run) {
    runs.delete(run.player);
    dropChat(run);
    closeMounts(run);
    stand(run);
    release(run);
    if (run.script.music) run.player.setAttribute(MUSIC_HOLD_ATTRIBUTE, false);
  }

  function finish(run) {
    letGo(run);
    run.script.finished(run.player);
  }

  const dead = (player) => (player.getHitpoints?.() ?? 1) <= 0 || player.isDyingReturn?.() === true;

  /** Cut short: the player is put where the script leaves them, the dead too, unless a teleport has them. */
  function stop(run, logout = false) {
    const { player } = run;
    if (runs.get(player) !== run) return;
    const inCopy = run.copied && !!Scenes.get(player);
    letGo(run);
    if (inCopy) {
      player.setForceMovement(null); // one begun in the copy would land on the copy's coordinates
      Scenes.end(player, logout);
      if (!logout && (dead(player) || !taken(player))) player.moveTo(new Location(...run.script.exit));
    }
    if (logout) return;
    run.script.broken?.(player);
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

  return { play, isPlaying, loggedOut };
};
