/**
 * A Tail of Two Cats: Bob and Neite's holiday, the scene Bob tells of in his last talk, as rsprox.com
 * 91ccd60ef3f64047adcb3029131b470a (rev 243, normal world 557) plays it from tick 508 to 717. data/holiday.json has every
 * event by the ticks after the Continue that starts its part; the words are the dialogue dump's.
 *
 * Four parts, each in its own copy of the map behind a fade: the carpet ride by Sophanem (513), the King Black Dragon's
 * lair (548), the ride back (615) and the ship (680). On the carpet the lines are held chatheads with no Continue and no
 * copy in the chat history, said overhead by the two cats' one NPC; in the lair and on the ship each waits for its
 * Continue. The player is back outside Unferth's house at 712, and four ticks after the fade in (717) the controls, the
 * quest's next stage and "Phew!" come together.
 *
 * Ours, as no recording tries it: nothing the player clicks ends the scene. A death, a logout or being moved out of it
 * does, with the stage where it was, so Bob tells it again.
 */
const DATA = require("./data/holiday.json");
const { createQuestScenes, holdSceneClicks } = require("../QuestScenes");
const { gone, covered } = require("./Talk.TailOfTwoCats");

const PAGE = "A Tail of Two Cats", VARIANT = "back-to-bob";
/** The stage directions the scene starts from and ends at in the transcript. */
const FIRST_STEP = "qbg5Z1", LAST_STEP = "EmFpdJ";
const EXIT_ATTRIBUTE = "tail-of-two-cats:scene-exit";
const NPC = { LOVE_CATS: 2644, KING_BLACK_DRAGON: 2642, BOB: 2635, NEITE: 2638, RANGER: 2643, SHIP: 4229 };
const HEADS = { "Bob": NPC.BOB, "Neite": NPC.NEITE, "King Black Dragon": NPC.KING_BLACK_DRAGON };
const MUSIC = 484; // Bob's on Holiday
const BONES = 526, BONES_TICKS = 200;
const BUSY_VARBIT = 12393;
const SCENE_VARBITS = ["fov_clamp", "draw_distance_max_override"]; // 1 each (508)
const AREA_SOUND_VOLUME_VARP = 872; // option_areasounds
const CHAT_LEFT = 231, HEAD = 2, NAME = 4, CONTINUE = 5, TEXT = 6;
const SET_TEXT_ALIGN = 600, ONE_LINE_HEIGHT = 16; // if_settextalign; every held line is one row
/** Ticks between a held line's overhead parts (635-637, 653-655). */
const SAY_GAP = 2;
/** The ranger's shot (589, 592) and the dragon's breath (595), heights in the packet's quarters. */
const SHOT = { seq: 426, spotanim: 18, spotHeight: 96, sound: 2693, projectile: 9, start: 41, end: 95, angle: 15, progress: 11, from: 163 / 4, to: 163 / 4 };
const BREATH = { sound: 3557, projectile: 393, start: 51, end: 70, angle: 8, progress: 127, from: 172 / 4, to: 124 / 4 };
const DRAGON_HEAD = [2263, 4695, 0];
/** Hitsplats: a blocked hit, and the ranger's 40 with the bar at 1 of 30. */
const BLOCKED = { splat: 13, sound: 410 }, KILLED = { splat: 17, amount: 40, bar: { current: 1, max: 30 }, sounds: [513, 512] };

/** `words` counts per row (or overhead part), as text; they must cover the line. */
function split(text, counts) {
  const words = String(text).split(" ");
  if (counts.reduce((sum, count) => sum + count, 0) !== words.length) throw new Error(`${PAGE}: ${JSON.stringify(counts)} does not cover "${text}"`);
  let start = 0;
  return counts.map((count) => words.slice(start, start += count).join(" "));
}

/** `back(player)`: the scene is over and the player has the controls back: the stage and the talk's last line. */
function createHoliday(api, talks, { back }) {
  const { ActionDialogue, Animation, CacheDefinitions, DialogueChainBuilder, Direction, Graphic, Item, ItemOnGroundManager, Location, NpcDialogue,
    Projectile, StatementDialogue, Task, TaskManager } = api.core;
  /** Player -> the scene they are in: from Bob's last line before it to "Phew!". */
  const playing = new Map();
  const Scenes = createQuestScenes(api, { onEnd: ended, recoveryAttribute: EXIT_ATTRIBUTE });
  const EXIT = new Location(...DATA.exit);

  function transcriptLines() {
    const { loadTranscripts } = require("../QuestRuntime");
    const steps = loadTranscripts(api)?.[PAGE]?.variants?.[VARIANT] ?? [];
    const at = (id) => steps.findIndex((step) => step.id === id);
    if (at(FIRST_STEP) < 0 || at(LAST_STEP) < 0) throw new Error(`${PAGE}: "${VARIANT}" has no holiday scene`);
    return steps.slice(at(FIRST_STEP), at(LAST_STEP)).filter((step) => step.type === "line");
  }

  function sceneVars(player, on) {
    const sender = player.getPacketSender();
    for (const name of SCENE_VARBITS) sender.sendVarbit(CacheDefinitions.getVarbitId(name), on ? 1 : 0);
    // The player's own volume is held for the scene.
    sender.sendConfig(CacheDefinitions.getVarpId("option_areasounds_override"), on ? sender.getVarp(AREA_SOUND_VOLUME_VARP) : 0);
    sender.sendConfig(CacheDefinitions.getVarpId("areasounds_override"), on ? 1 : 0);
  }

  /** Shows `send` as the chatbox's only entry, with nothing to continue. */
  function holdChat(player, state, send) {
    state.line = null;
    // An action's own box has no owner unless it is named.
    const show = () => player.getPacketSender().withChatboxOwner(state.owner, send);
    const chain = new DialogueChainBuilder().add(new ActionDialogue(0, { execute: show }, true));
    player.getDialogueManager().startDialogues(chain, state.owner);
  }

  const blank = (player, state) => holdChat(player, state, () => StatementDialogue.send(player, " ", false));

  /** A held chathead line, which has no copy in the chat history, with the cats saying it overhead. */
  function say(player, state, step, expression, counts) {
    const parts = split(step.text, counts), uid = (child) => (CHAT_LEFT << 16) | child;
    holdChat(player, state, () => player.getPacketSender().sendChatboxInterface(CHAT_LEFT)
      .sendNpcHeadOnInterface(HEADS[step.speaker], uid(HEAD))
      .sendInterfaceAnimation(uid(HEAD), expression)
      .sendString(step.speaker, uid(NAME))
      .sendString(step.text, uid(TEXT))
      .sendClientScript(SET_TEXT_ALIGN, 1, 1, ONE_LINE_HEIGHT, uid(TEXT))
      .sendString("", uid(CONTINUE))
      .sendInterfaceFlagsRange(uid(CONTINUE), -1, -1, 0));
    parts.forEach((part, index) => {
      if (index === 0) state.cast.cats?.forceChat(part);
      else Scenes.later(state.scene, index * SAY_GAP, () => state.cast.cats?.forceChat(part));
    });
  }

  /** A line that waits for its Continue, which starts the scene's next part. */
  function line(player, state, text, speaker, expression) {
    const show = () => {
      const chain = new DialogueChainBuilder().add(new NpcDialogue(0, HEADS[speaker], text, speaker, expression));
      chain.add(new ActionDialogue(1, { execute: () => {
        if (playing.get(player) !== state) return;
        if (away(player, state)) return lost(player, state);
        state.line = null;
        run(player, state, state.segment + 1);
      } }, true));
      player.getDialogueManager().startDialogues(chain, state.owner);
      state.line = show;
    };
    show();
  }

  function part(player, state, name) {
    const { instance, bounds, at } = DATA.parts[name];
    state.cast = {};
    if (state.scene) {
      Scenes.swap(state.scene, instance, at, [bounds]);
    } else {
      state.scene = Scenes.open(player, "bob-and-neites-holiday", [bounds],
        { musicTrack: MUSIC, barsFollowers: true, allowSummonPet: false, canAttack: () => false }, { instance, at, exit: DATA.exit });
      player.getSession()?.setCurrentMusicTrack?.(MUSIC); // it plays since the fade out (509)
    }
    state.serial = player.getTeleportSerial();
  }

  function add(state, key, name, x, y, direction, faces) {
    const z = state.scene.owner.getLocation().getZ();
    state.cast[key] = Scenes.actor(state.scene, NPC[name], [x, y, z], faces, { direction: Direction[direction].getId() });
  }

  function shoot(player, state, from, to, { projectile, start, end, angle, progress, from: startHeight, to: endHeight }, target = null) {
    new Projectile(Scenes.tileFor(player, from), Scenes.tileFor(player, to), target, projectile, start, end, startHeight, endHeight, player.getPrivateArea())
      .withAngle(angle).withProgress(progress).sendProjectile();
  }

  function apply(player, state, [, kind, ...args]) {
    const sender = player.getPacketSender();
    const who = args[0] === "player" ? player : state.cast[args[0]];
    switch (kind) {
      case "begin":
        Scenes.controls(player, true, true);
        return sceneVars(player, true);
      case "hold": return blank(player, state);
      case "music":
        api.emitCustomEvent("music:unlock-track", { player, trackId: MUSIC });
        return sender.sendSong(MUSIC);
      case "fadeOut": return Scenes.fade(player, true);
      case "fadeIn": return Scenes.fade(player, false);
      case "part": return part(player, state, args[0]);
      case "add": return add(state, ...args);
      case "remove": return Scenes.removeActor(state.scene, who);
      case "camera": return Scenes.camera(player, args[0], args[1], { rate: args[2][0], rate2: args[2][1] });
      case "pan": {
        const [[x, y, height], [rate, rate2]] = args, to = Scenes.tileFor(player, [x, y, 0]);
        return sender.sendCameraMoveTo(to.getX(), to.getY(), height, { rate, rate2 });
      }
      case "move": return who?.teleportInView(Scenes.tileFor(player, [args[1], args[2], player.getLocation().getZ()]));
      case "face": return who && Scenes.face(who, [args[1], args[2]]);
      case "anim": return who?.performAnimation(new Animation(args[1]));
      case "say": return say(player, state, state.lines.shift(), args[0], args[1]);
      case "line": {
        const step = state.lines.shift();
        return line(player, state, args[1] ? split(step.text, args[1]).join("<br>") : step.text, step.speaker, args[0]);
      }
      case "shout": return who?.forceChat(state.lines.shift().text);
      case "shoot": {
        who?.performAnimation(new Animation(SHOT.seq));
        who?.performGraphic(Graphic.atHeight(SHOT.spotanim, SHOT.spotHeight));
        sender.sendSound(SHOT.sound, 1, 0);
        return who && shoot(player, state, who.getLocation(), DRAGON_HEAD, SHOT);
      }
      case "breathe":
        sender.sendSound(BREATH.sound, 1, 0);
        return state.cast.ranger && shoot(player, state, DRAGON_HEAD, state.cast.ranger.getLocation(), BREATH, state.cast.ranger);
      case "block":
        who?.showHitsplat(0, { mine: BLOCKED.splat, others: BLOCKED.splat });
        return sender.sendSound(BLOCKED.sound, 1, 0);
      case "kill":
        who?.showHitsplat(KILLED.amount, { mine: KILLED.splat, others: KILLED.splat }, KILLED.bar);
        return KILLED.sounds.forEach((sound) => sender.sendSound(sound, 1, 0));
      case "bones":
        return Scenes.prop(ItemOnGroundManager.registerLocation(player, new Item(BONES, 1), Scenes.tileFor(player, [args[0], args[1], 0]),
          state.scene.area, { goesGlobal: false, despawnDelay: BONES_TICKS }));
      case "leave": return leave(player, state);
      case "finish": return finish(player, state);
      default: throw new Error(`${PAGE}: unknown scene event ${kind}`);
    }
  }

  /** Runs part `index` on the scene's clock (the player's own before the first copy and after the last). */
  function run(player, state, index) {
    state.segment = index;
    const byTick = Map.groupBy(DATA.segments[index], ([tick]) => tick);
    for (const [tick, events] of byTick) {
      const act = () => {
        if (playing.get(player) !== state) return;
        if (away(player, state)) return lost(player, state);
        for (const event of events) if (playing.get(player) === state) apply(player, state, event);
      };
      if (tick === 0) act();
      else Scenes.later(player, tick, act);
    }
  }

  /** Killed, teleporting or gone, moved by anything but the scene, or with a window over it. */
  const away = (player, state) => gone(player) || player.getTeleportSerial() !== state.serial || covered(player);

  /**
   * Each tick: a player taken out of the scene has lost it, and a line that some click closed comes back, once no other
   * box is in its place, so that nobody is left held without a Continue.
   */
  function watch(player, state) {
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, state, false); }
      execute() {
        if (playing.get(player) !== state) return this.stop();
        if (away(player, state)) {
          this.stop();
          return lost(player, state);
        }
        if (state.line && player.getDialogueManager().getOwner() !== state.owner && player.getPacketSender().getChatboxGroupId() < 0) state.line();
      }
    })());
  }

  /** The controls, menus, tabs, sounds and camera back (717). */
  function release(player, state) {
    playing.delete(player);
    Scenes.cancel(player);
    talks.end(player, { owner: state.owner }); // its own chatbox alone
    Scenes.controls(player, false);
    sceneVars(player, false);
    const sender = player.getPacketSender();
    sender.sendCameraReset();
    // A window that took the scene's place has a busy bit of its own.
    if (!sender.isBusyModal() && !covered(player) && !player.isTeleportingReturn()) sender.sendVarbit(BUSY_VARBIT, 0);
  }

  /** Whether the player stands on the real map where one of the scene's copies was made. */
  const onSceneMap = (at) => Object.values(DATA.parts).some(({ bounds: [x1, x2, y1, y2, z] }) =>
    at.getZ() === z && at.getX() >= x1 && at.getX() <= x2 && at.getY() >= y1 && at.getY() <= y2);

  /** Out of the last copy, still behind the fade: outside Unferth's house, held until the controls come back. */
  function leave(player, state) {
    state.over = true;
    Scenes.end(player, false, { release: false });
    state.scene = null;
    player.moveTo(EXIT.clone());
    state.serial = player.getTeleportSerial();
  }

  function finish(player, state) {
    release(player, state);
    back(player);
  }

  /** The scene has lost its player: nothing more of it runs. In a copy, leaving that does the rest (ended). */
  function lost(player, state) {
    if (state.scene) {
      if (player.getForceMovement()) player.setForceMovement(null); // it would still land in the copy
      return Scenes.end(player, false);
    }
    release(player, state);
    Scenes.closeFade(player);
  }

  /** The copy has gone some other way than `leave`. The player its end puts on the desert or in the lair goes to the exit. */
  function ended(player, scene, logout) {
    const state = playing.get(player);
    if (!state || state.over) return;
    if (logout) {
      playing.delete(player);
      Scenes.cancel(player);
      return;
    }
    release(player, state);
    Scenes.closeFade(player);
    if (onSceneMap(player.getLocation())) player.moveTo(EXIT.clone());
  }

  /** From Bob's "We 'borrowed' a magic carpet...". */
  function play(player) {
    if (playing.has(player) || gone(player) || covered(player)) return false;
    const state = { owner: Object.freeze({}), lines: transcriptLines(), cast: {}, scene: null, segment: 0, line: null, over: false,
      serial: player.getTeleportSerial() };
    talks.own(state.owner);
    talks.release(player);
    playing.set(player, state);
    player.getPacketSender().sendVarbit(BUSY_VARBIT, 1);
    watch(player, state);
    run(player, state, 0);
    return true;
  }

  /** Before the first copy and after the last; inside one the copy's own end handles it. */
  function loggedOut({ player }) {
    const state = playing.get(player);
    if (!state || state.scene) return;
    playing.delete(player);
    Scenes.cancel(player);
    player.getMovementQueue().setBlockMovement(false);
  }

  function register() {
    holdSceneClicks(api, (player) => playing.has(player), (player) => {
      const state = playing.get(player);
      if (state) lost(player, state);
    });
    api.onPlayerLogout(loggedOut);
  }

  return { play, register, isPlaying: (player) => playing.has(player) };
}

module.exports = { createHoliday, FIRST_STEP, LAST_STEP };
