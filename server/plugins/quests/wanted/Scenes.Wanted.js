/**
 * Wanted!'s CommOrb scenes, as live plays them (RSProx capture "Wanted!" of 2026-11-12, rev 242.1,
 * one natural run: Canifis, Draynor Market, Champions' Guild, Brimhaven pub, Dorgesh-Kaan mine,
 * Yanille pub, rune essence mine; ticks below are that recording's).
 *
 * A scan that finds Solus (ticks from the Scan click, S):
 * - S: the player plays seq 2721 with spotanim 454 (height 92) and area sound 1900 (range 5). Every
 *   scan of the hunt does this, found or not.
 * - S+2: the cutscene starts (cutscene_status, minimap off, npc/obj ops hidden, fov_clamp,
 *   draw_distance_max_override, areasounds 56/1, side tabs closed), Solus appears for the owner on
 *   his tile facing the player, the player faces him and the camera looks at him (height 100,
 *   rates 100/100); the first line shows.
 * - Every line until the scene's last is held: no "Click here to continue", the next one comes
 *   six or seven ticks later. The last line is the only one the player continues.
 * - Which scene plays is the chase position's, not the destination's: 1 Solus teleports away,
 *   2 he teleports the player to Camelot, 3 smoke, 4 Flames of Zamorak and a wake-up outside Falador
 *   Castle, 5 the "maiden", 6 a summoned Black Knight, 7 the essence mine instance.
 * - The QH mission varbits move, and the clue item is handed over, on the ticks each scene's table
 *   names (they differ per scene).
 *
 * The finale (ticks from Aubury's Curse, T, capture ticks 4144-4320): fade out at T+1; at T+4 a copy
 * of the mine (live's is turned a quarter; ours is not) with the player on 2910,4830 and Solus
 * (4930) on 2900,4821; Savant's lines and Solus's overhead taunts; fifteen White Rangers at T+69;
 * Ice Barrage kills them at T+81 (their bones stay, the player's own); the cutscene ends at T+87;
 * at T+116 Solus shouts "YOU DIE NOW!", turns into 4962 and attacks. His death hands over the hat,
 * and 15 ticks later the player is back where they cast from.
 *
 * Ours, as no public recording shows it: a stop's scene is over when its player dies, logs out, or is teleported or moved out of
 * it, or when anything else opens over it. Nothing more of it happens then, and a stop whose trail had not moved on is scanned
 * again. A death or a logout ends the mine's scene too; under a window, another box or a forced movement that one leaves its lines
 * out and goes on.
 *
 * Words are the transcript's (npc-dialogues.json "Wanted!"); heads' animations come from
 * data/chathead-animations.json, which holds this capture's lines.
 */
const PlayerHitSounds = require("../../combat/PlayerHitSounds.plugin");
const { createQuestScenes, holdSceneClicks } = require("../QuestScenes");
const HEAD_ANIMATIONS = require("../data/chathead-animations.json");

const SAVANT_HEAD = 4931; // wanted_savant
const SOLUS_GENERIC = 4930; // wanted_solus
const SOLUS_ATTACKABLE = 4962; // wanted_solus_attackable
const FAKE_WOMAN = 6264; // wanted_solus_fake_woman
const SOLUS_DORGESHUUN = 4941; // wanted_solus3, what the maiden turns into
const WHITE_RANGER = 4961; // wanted_white_ranger
const BLACK_KNIGHT = 4959; // wanted_summoned_black_knight
const BONES = 526;
/** wanted_solusN is 4938 + N for the hunt's mission N (captured: 1, 2, 6, 13, 18; 3 is the maiden's). */
const SOLUS_BASE = 4938;

const SCAN = { anim: 2721, gfx: 454, height: 92, sound: 1900, range: 5 };
const LOOK_RATES = { rate: 100, rate2: 100 };
const FINALE_RATES = { rate: 232, rate2: 100 };

/** Set with cutscene_status for the scene and cleared with it (capture ticks 2451, 2564). */
const SCENE_VARBITS = [["fov_clamp", 1], ["draw_distance_max_override", 1]];
const SCENE_VARPS = [["option_areasounds_override", 56], ["areasounds_override", 1]];

const PLAYER_GROUP = 217;
const OBJECTBOX = 193;
const OBJECTBOX_SET_BUTTONS = 2868;

/**
 * Where Solus has appeared from the scanning player, per mission: one of these each time, in no known order (player tile from the
 * scan sound, Solus's from his npc add). Seen in the private rev 242.1 capture, in public recordings 8f6aed1f ("B") and ded1bb52
 * ("D") and, for Canifis, in two older rsprox.net ones (229/02617, 231/00365). A stop no recording shows puts him a tile west (ours).
 */
const SOLUS_OFFSETS = {
  1: [[0, -4], [1, -2], [0, -3], [0, 4], [1, 2], [1, 3]], // 3489,3482 -> 3489,3478; B 3484,3478; D 3485,3479; the older ones
  2: [[3, -1], [-1, -2], [1, 0]], // from 3191,3362 each time: 3194,3361; B 3190,3360; D 3192,3362
  3: [[-1, 1], [0, -1], [-1, -1]], // the maiden: 3317,9611 -> 3316,9612; B 3317,9612 -> 3317,9611; D 3313,9613 -> 3312,9612
  5: [[-3, 0]], // D 2916,3160 -> 2913,3160
  6: [[-1, 1]], // 3083,3248 -> 3082,3249
  13: [[0, -1], [-4, 0]], // 2797,3163 -> 2797,3162; B 2795,3162 -> 2791,3162
  14: [[1, 0]], // B 2442,3090 -> 2443,3090
  16: [[2, -2]], // B 2662,3500 -> 2664,3498
  17: [[0, -1]], // D 3429,3535 -> 3429,3534
  18: [[-1, 0]], // 2551,3082 -> 2550,3082
  19: [[-1, -2]], // D 3221,9552 -> 3220,9550
};
const DEFAULT_SOLUS_OFFSET = [-1, 0];
/** The summoned Black Knight's from the player, any of them at any stop (ours; each stop has one sample): Yanille 2551,3082 -> 2553,3081; Castle Wars (B) 2442,3090 -> 2443,3089; the Slayer Tower (D) 3429,3535 -> 3428,3536. */
const KNIGHT_OFFSETS = [[2, -1], [1, -1], [-1, 1]];

const CAMELOT = [2756, 3479, 0];
const FLAMES_LEAVE = 10;
const FALADOR_CASTLE = [2971, 3338, 0];
/**
 * At the maiden stop Solus walks off from +48, away from the player: each recorded way, a step a tick, from the tile he appeared on,
 * by where that was from the player. In B, with a wall behind him, he only stepped aside and back. From any other tile he stands still (ours).
 */
const DORGESHUUN_ESCAPES = {
  "-1,1": [[-1, 1], [-8, 1], [-9, 2], [-10, 2], [-10, 4], [-11, 4], [-11, 5], [-12, 6], [-14, 6]],
  "-1,-1": [[-3, 0], [-4, -1], [-5, -1], [-5, -2], [-7, -4], [-8, -4], [-8, -5], [-9, -6], [-11, -6], [-12, -7], [-14, -7]],
  "0,-1": [[-1, 0]],
};

/**
 * One table per chase position. `lines` are the ticks (from the Scan click) of the scene's chat
 * lines and item box, in transcript order; `off` ends the cutscene; `advance` moves the mission
 * varbits; `events` are everything else.
 */
const POSITION_SCENES = {
  1: {
    variant: "approaching-canifis-scanning-in-canifis",
    lines: [2, 9, 15, 29, 35, 41, 47, 53, 59, 65, 71, 77, 83, 87, 94, 101, 108, 115],
    off: 115, advance: 29, look: true,
    events: [
      { t: 22, solusAnim: 714, hold: true },
      { t: 29, removeSolus: true, camReset: true },
    ],
  },
  2: {
    variant: "scanning-the-second-location",
    lines: [2, 9, 15, 22, 29, 36, 43, 59, 66, 73, 80, 86, 93, 97, 101, 108, 115, 121],
    off: 121, advance: 121, look: true,
    events: [
      { t: 36, solusGfx: [345, 0, 0] },
      { t: 43, camReset: true },
      { t: 50, solusGfx: [343, 0, 0], solusAnim: 1818, areaSound: [199, 5] },
      { t: 51, playerAnim: 1816, playerGfx: [342, 0, 92], areaSound: [200, 5] },
      { t: 54, teleport: CAMELOT, playerAnim: -1, removeSolus: true },
    ],
  },
  3: {
    variant: "scanning-at-champion-s-guild",
    lines: [2, 9, 18, 25, 32, 39, 46, 53, 60, 64, 71, 78, 85],
    off: 85, advance: 39, look: true,
    events: [
      { t: 16, solusAnim: 1979, smoke: true, solusSound: [183, 10], hold: true, camReset: true },
      { t: 17, removeSolus: true },
    ],
  },
  4: {
    variant: "scanning-the-fourth-location",
    lines: [2, 9, 15, 21, 28, 35, 42, 51, 58, 65, 72, 79, 86, 93, 100, 107, 114, 121, 128, 135, 145, 149, 156,
      163, 170, 177, 184, 191, 198],
    off: 198, advance: 145, look: true,
    events: [
      { t: 49, playerGfx: [78, 20, 0], solusAnim: 811, sound: [1655, 20], hold: true },
      { t: 50, playerAnim: 2724, flames: true },
      { t: 55, teleport: FALADOR_CASTLE, removeSolus: true, camReset: true, hold: true },
      { t: 57, playerAnim: -1 },
      { t: 142, hold: true },
    ],
  },
  5: {
    variant: "scanning-in-dorgeshuun-mines",
    actor: FAKE_WOMAN,
    lines: [2, 9, 16, 23, 30, 40, 47, 54, 61, 65, 72, 79, 86, 93, 100, 107, 114, 121, 128, 135, 142, 149, 156,
      160, 167, 174, 181],
    off: 156, advance: 156, look: false,
    events: [
      { t: 38, playerAnim: 1156, playerGfx: [245, 0, 124], sound: [2727, 0], solusAnim: -1 },
      { t: 40, transform: SOLUS_DORGESHUUN },
      { t: 48, escape: true },
      { t: 56, escapeBack: true },
      { t: 65, removeSolus: true },
    ],
  },
  6: {
    variant: "scanning-the-sixth-location",
    /** The knight's "Solus commands you die now!" is his overhead when he appears. */
    overhead: ["Black Knight"],
    lines: [2, 9, 16, 25],
    off: 25, look: true,
    events: [
      { t: 23, solusAnim: 2720 },
      { t: 25, removeSolus: true, camReset: true },
    ],
  },
};

/** After the summoned knight dies (capture tick 4012 = D): item box at D, lines 4-7 ticks apart. */
const KNIGHT_DEAD = { variant: "scanning-the-sixth-location-after-the-black-knight-is-defeated", lines: [0, 4, 11, 18, 25, 32, 39] };

const FINALE = {
  variant: "rune-essence-mine-ending-the-hunt",
  /** A copy of the mine (2880-2943, 4800-4863); live's turns it a quarter (rebuild_region rotation 1). */
  sourceChunk: [360, 600], size: 8,
  bounds: [[2880, 2943, 4800, 4863, 0]],
  at: [2910, 4830, 0],
  solus: [2900, 4821, 0],
  music: 57, // "rune essence"
  /** Chat lines (Savant and the player), ticks from the Curse. */
  lines: [8, 15, 22, 47, 50, 65, 102, 109],
  /** Solus's overheads: live breaks two transcript lines into parts, by word count. */
  says: [[27, 32], [37, 42], [57], [60], [73], [76], [87, 92, 97], [116]],
  /** Words in each part (capture: "Argh! I am so sick of your" / "interference!", ticks 4171-4176). */
  sayWords: { 0: [7, 1], 1: [7, 5], 6: [1, 2, 3] },
  rangers: [
    [2901, 4821], [2900, 4822], [2901, 4822], [2901, 4820], [2900, 4820], [2899, 4820], [2899, 4821], [2898, 4821],
    [2898, 4820], [2902, 4820], [2902, 4822], [2900, 4823], [2899, 4819], [2899, 4822], [2901, 4819],
  ],
  /** The player's moves (capture ticks 4191-4195): two steps, a placement, two steps. */
  playerWalk: { 47: [[2911, 4830], [2911, 4831]], 50: [[2898, 4818]] },
  playerPlace: { 49: [2896, 4816] },
};
const FINALE_DONE = { variant: "rune-essence-mine-ending-the-hunt-after-defeating-solus", lines: [2, 9, 13, 23] };

module.exports = function createWantedScenes(api, talks, lines, hooks) {
  const {
    ActionDialogue, Animation, DialogueChainBuilder, Graphic, HitDamage, HitMask, Item, ItemOnGroundManager, Location,
    NpcDialogue, PlayerDialogue, RegionManager, StatementDialogue, Task, TaskManager,
  } = api.core;
  const { loadTranscripts } = require("../QuestRuntime");
  const { formatPlayerText } = require("../../npcs/NpcDialogues.plugin.js");
  const Scenes = createQuestScenes(api, { onEnd: finaleEnded, recoveryAttribute: "wanted:scene-exit" });
  /** player -> the scene playing. */
  const playing = new Map();
  // The scene's next step follows from its open line, which these would close.
  holdSceneClicks(api, (player) => playing.get(player)?.held === true);

  /** What a scene knows of its player as it starts. Its boxes carry the `owner`. */
  const begun = (player) => ({ owner: {}, serial: talks.serial(player), prompts: talks.promptsOf(player), key: {}, advanced: false, clued: false });
  const lost = (player, state) => talks.leaving(player) || talks.serial(player) !== state.serial;
  const displaced = (player, state) => talks.foreign(player, state.owner, state.prompts);

  /** Before each tick's own steps: a scene that has lost its player is over. */
  function watch(player, state) {
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, state.key, false); }
      execute() {
        if (playing.get(player) !== state) this.stop();
        else if (lost(player, state) || displaced(player, state)) drop(player, state);
      }
    })());
  }

  function variantSteps(variant) {
    const steps = loadTranscripts(api)?.["Wanted!"]?.variants?.[variant];
    if (!Array.isArray(steps)) throw new Error(`Wanted!: no "${variant}" transcript`);
    return steps;
  }

  /**
   * The scene's chat lines in order: lines and item boxes, with the clue condition for `clue`
   * (a QH mission id) taken in place, and a "see Scanning in Canifis" reference replaced by that
   * clue's branch there. Overheads (`overhead` speakers) are left out.
   */
  function sceneLines(variant, clueStep, overhead = []) {
    const out = [];
    const take = (steps) => {
      for (const step of steps) {
        if (step.type === "condition") {
          if (clueStep && step.id === clueStep) take(step.steps ?? []);
          continue;
        }
        if (step.type === "reference") {
          if (clueStep) take(clueBranch(clueStep));
          continue;
        }
        if (step.type === "message") {
          out.push({ box: true, text: step.text });
          continue;
        }
        if (typeof step.player === "string") {
          out.push({ player: true, text: step.player });
          continue;
        }
        if (step.type === "line" && typeof step.text === "string" && !overhead.includes(step.speaker)) {
          out.push({ speaker: step.speaker, text: step.text });
        }
      }
    };
    take(variantSteps(variant));
    return out;
  }

  /** The Canifis scan's clue condition for a mission, by condition id. */
  function clueBranch(conditionId) {
    const condition = variantSteps(POSITION_SCENES[1].variant).find((step) => step.id === conditionId);
    return condition?.steps ?? [];
  }

  function overheads(variant, speakers) {
    return variantSteps(variant).filter((step) => step.type === "line" && speakers.includes(step.speaker)).map((step) => step.text);
  }

  function expression(speaker, text) {
    const normal = String(text).replace(/\s+/g, " ").trim();
    return HEAD_ANIMATIONS[speaker]?.[normal];
  }

  function sendSceneVars(player, on) {
    const sender = player.getPacketSender();
    const cache = api.core.CacheDefinitions;
    for (const [name, value] of SCENE_VARBITS) sender.sendVarbit(cache.getVarbitId(name), on ? value : 0);
    for (const [name, value] of SCENE_VARPS) sender.sendConfig(cache.getVarpId(name), on ? value : 0);
  }

  function cutscene(player, on) {
    Scenes.controls(player, on, true);
    sendSceneVars(player, on);
    const state = playing.get(player);
    if (state) state.held = on;
    if (on) Scenes.hideTabs(player);
    else Scenes.restoreTabs(player);
  }

  /** A chathead line; `last` is continued by the player and runs `done`, the others are held. */
  function showLine(player, state, line, last, done) {
    const live = line.box ? null : lines.recorded(player, lines.SCAN, line.player ? "player" : line.speaker, line.text);
    const text = live?.text ?? formatPlayerText(line.text, player);
    const anim = live?.head ?? expression(line.player ? "player" : line.speaker, line.text);
    const chain = new DialogueChainBuilder();
    // Closing the last line any other way than its continue ends it (`adopt`).
    const continued = last && { execute() {
      const alive = state.open();
      talks.closeOwn(player, state.owner);
      if (alive) done?.();
    } };
    const start = () => {
      player.getDialogueManager().startDialogues(chain, state.owner);
      if (last) state.open = talks.adopt(player, state.owner);
    };
    if (line.box) {
      const itemId = state.boxItem ?? -1;
      if (last) {
        const { ItemStatementDialogue } = api.core;
        chain.add(new ItemStatementDialogue(0, itemId, text));
        chain.add(new ActionDialogue(1, continued));
      } else {
        chain.add(held(player, state, () => {
          player.getPacketSender()
            .sendChatboxInterface(OBJECTBOX)
            .sendClientScript(OBJECTBOX_SET_BUTTONS, "")
            .sendItemOnInterfaces((OBJECTBOX << 16) | 1, itemId, 400)
            .sendString(text, (OBJECTBOX << 16) | 2);
        }));
      }
      start();
      return;
    }
    const entry = line.player
      ? new PlayerDialogue(0, text, anim)
      : new NpcDialogue(0, headFor(state, line.speaker), text, line.speaker, anim);
    if (last) {
      chain.add(entry);
      chain.add(new ActionDialogue(1, continued));
    } else {
      chain.add(held(player, state, () => {
        if (line.player) {
          entry.send(player);
          const continueUid = (PLAYER_GROUP << 16) | 5;
          player.getPacketSender().sendString("", continueUid).sendInterfaceFlagsRange(continueUid, -1, -1, 0);
        } else {
          entry.sendHeld(player);
        }
      }));
    }
    start();
  }

  /** A box of the scene's own that nothing continues. */
  function held(player, state, present) {
    return new ActionDialogue(0, { execute: () => player.getPacketSender().withChatboxOwner(state.owner, present) }, true);
  }

  function headFor(state, speaker) {
    if (speaker === "Savant") return SAVANT_HEAD;
    if (speaker === "Solus" || state.finale) return SOLUS_GENERIC;
    return state.solus?.getNpcTransformationId?.() > 0 ? state.solus.getNpcTransformationId() : state.headId ?? SOLUS_GENERIC;
  }

  function hold(player, state) {
    player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(held(player, state, () => StatementDialogue.send(player, "", false))), state.owner);
  }

  function at(tile) {
    return new Location(tile[0], tile[1], tile[2] ?? 0);
  }

  function near(a, b, reach) {
    return a.getZ() === b.getZ() && Math.abs(a.getX() - b.getX()) <= reach && Math.abs(a.getY() - b.getY()) <= reach;
  }

  function spawn(player, id, tile) {
    const npc = api.spawnNpc({ id, x: tile.getX(), y: tile.getY(), z: tile.getZ(), owner: player, ownerOnly: true, wanderRadius: 0 });
    if (npc) npc.__skipDefaultRespawn = true;
    return npc;
  }

  function removeNpc(npc) {
    if (npc?.isRegistered?.()) api.removeNpc(npc);
  }

  /**
   * A tile at one of `offsets` from the player, picked at random; when it is blocked the next of them, then the tile west of the
   * player, then the player's own. The pick and both fallbacks are ours.
   */
  function besidePlayer(player, offsets) {
    const here = player.getLocation(), first = Math.floor(Math.random() * offsets.length);
    for (const [dx, dy] of [...offsets.slice(first), ...offsets.slice(0, first), DEFAULT_SOLUS_OFFSET]) {
      const tile = new Location(here.getX() + dx, here.getY() + dy, here.getZ());
      if (!RegionManager.blocked(tile, player.getPrivateArea?.() ?? null)) return tile;
    }
    return here.clone?.() ?? new Location(here.getX(), here.getY(), here.getZ());
  }

  function solusTile(player, mission) {
    return besidePlayer(player, SOLUS_OFFSETS[mission] ?? [DEFAULT_SOLUS_OFFSET]);
  }

  function playScanEffect(player) {
    const location = player.getLocation();
    player.performAnimation(new Animation(SCAN.anim));
    player.performGraphic(new Graphic(SCAN.gfx, 0, SCAN.height));
    player.getPacketSender().sendAreaSound(SCAN.sound, location.getX(), location.getY(), location.getZ(), 1, 0, SCAN.range);
  }

  function active(player) {
    return playing.has(player);
  }

  /**
   * Plays position `position`'s scene for the destination `mission`. `clueStep` is the Canifis
   * scan's condition id for the clue to hand over (positions 1, 3, 5); `boxItem` the item box's item; `there` tells whether the
   * player is still at the stop.
   */
  function playScan(player, position, { mission, next, clueStep, boxItem, there = () => true }) {
    const table = POSITION_SCENES[position];
    if (!table || playing.has(player)) return false;
    const lines = sceneLines(table.variant, clueStep, table.overhead);
    if (lines.length !== table.lines.length) {
      throw new Error(`Wanted!: position ${position} has ${lines.length} lines, the timeline ${table.lines.length}`);
    }
    const state = { ...begun(player), position, mission, next, lines, table, boxItem, there, solus: null, headId: null };
    playing.set(player, state);
    watch(player, state);
    Scenes.later(state.key, 2, () => openScene(player, state));
    // Before the lines: the last of them ends the scene, and Solus goes on its tick at the sixth stop (capture tick 3956).
    for (const event of table.events) Scenes.later(state.key, event.t, () => playing.get(player) === state && run(player, state, event));
    for (const [index, tick] of table.lines.entries()) {
      Scenes.later(state.key, tick, () => {
        if (playing.get(player) !== state) return;
        const line = lines[index];
        if (line.box) clue(player, state);
        if (tick === table.advance) advance(player, state);
        if (tick === table.off) cutscene(player, false);
        const last = index === lines.length - 1;
        // Once the last line is up the scene is over, continued or not: a dialogue that replaces
        // it must not leave the CommOrb thinking a scene still plays. Only the continue summons
        // stop 6's knight; without it a rescan replays the scene.
        if (last) finish(player, state);
        showLine(player, state, line, last, () => sceneDone(player, state));
      });
    }
    if (table.advance !== undefined && !table.lines.includes(table.advance)) {
      Scenes.later(state.key, table.advance, () => playing.get(player) === state && advance(player, state));
    }
    return true;
  }

  function openScene(player, state) {
    if (playing.get(player) !== state) return;
    if (!state.there()) { // walked on out of the stop: nothing is found
      drop(player, state);
      return hooks.missed(player);
    }
    const { table, mission } = state;
    cutscene(player, true);
    const tile = solusTile(player, mission);
    const id = table.actor ?? SOLUS_BASE + mission;
    state.headId = id;
    state.solus = spawn(player, id, tile);
    state.solus?.setPositionToFace(player.getLocation());
    player.setPositionToFace(tile);
    if (table.look) player.getPacketSender().sendCameraLookAt(tile.getX(), tile.getY(), 100, LOOK_RATES);
  }

  function advance(player, state) {
    if (state.advanced) return;
    state.advanced = true;
    hooks.advance(player, state.position, state.next);
  }

  function clue(player, state) {
    if (state.clued) return;
    state.clued = true;
    hooks.clue(player, state.position, state.next);
  }

  function walkNpc(npc, steps) {
    npc.getMovementQueue().reset();
    for (const step of steps) npc.getMovementQueue().addSteps(step);
    if (steps.length) npc.setSpawnPosition?.(steps.at(-1));
  }

  function run(player, state, event) {
    const npc = state.solus;
    const sender = player.getPacketSender();
    const here = player.getLocation();
    if (event.hold) hold(player, state);
    if (event.solusAnim !== undefined && npc) npc.performAnimation(new Animation(event.solusAnim));
    // [id, delay, height]: delayed() reads them as given (the constructor read [78, 20, 0]'s 0 as a Priority).
    if (event.solusGfx && npc) npc.performGraphic(Graphic.delayed(...event.solusGfx));
    if (event.playerAnim !== undefined) player.performAnimation(new Animation(event.playerAnim));
    if (event.playerGfx) player.performGraphic(Graphic.delayed(...event.playerGfx));
    if (event.sound) sender.sendSound(event.sound[0], 1, event.sound[1]);
    if (event.areaSound) sender.sendAreaSound(event.areaSound[0], here.getX(), here.getY(), here.getZ(), 1, 0, event.areaSound[1]);
    if (event.solusSound && npc) {
      const from = npc.getLocation();
      sender.sendAreaSound(event.solusSound[0], from.getX(), from.getY(), from.getZ(), 1, 0, event.solusSound[1]);
    }
    // Smoke barrage travel (390): starts 51 cycles in, heights 172/124, as captured (tick 2917).
    if (event.smoke && npc) sender.sendProjectile(npc.getLocation(), here, 0, 46, 390, 43, 31, player, 51, 16, 64);
    if (event.flames) flames(player);
    if (event.transform && npc) {
      npc.setNpcTransformationId(event.transform);
      npc.setPositionToFace(here);
    }
    if (event.escape && npc) {
      const from = npc.getLocation();
      const steps = (DORGESHUUN_ESCAPES[[from.getX() - here.getX(), from.getY() - here.getY()].join()] ?? [])
        .map(([x, y]) => new Location(from.getX() + x, from.getY() + y, from.getZ()));
      state.escapedFrom = steps.length === 1 ? from.clone() : null;
      walkNpc(npc, steps);
    }
    if (event.escapeBack && npc && state.escapedFrom) walkNpc(npc, [state.escapedFrom]);
    if (event.camReset) sender.sendCameraReset();
    if (event.teleport) {
      player.moveTo(at(event.teleport));
      state.serial = talks.serial(player);
    }
    if (event.removeSolus) {
      removeNpc(npc);
      state.solus = null;
    }
  }

  /**
   * Flames of Zamorak at the fourth stop: every recorded hit left 10 Hitpoints: 59 from 69 (capture tick 3290), 64 from 74
   * (recording 8f6aed1f, tick 807) and 63 (recording ded1bb52, tick 1141), each with the player's hurt voice (518, 521). That it
   * leaves 10 from any other number is inferred; the Wiki's quick guide calls it a percentage and never fatal. No recording has a
   * player with 10 or fewer; ours: they are not hit at all, not even for 0.
   */
  function flames(player) {
    const damage = player.getHitpoints() - FLAMES_LEAVE;
    if (damage <= 0) return;
    player.addTickHit(player.decrementHealth(new HitDamage(damage, HitMask.RED)));
    PlayerHitSounds.playOwnHurtSound(player);
  }

  function finish(player, state) {
    if (playing.get(player) === state) playing.delete(player);
    state.finished = true;
  }

  function sceneDone(player, state) {
    if (!state.finished || state.done || playing.has(player)) return;
    state.done = true;
    TaskManager.cancelTasks(state.key);
    if (state.position === 6) {
      // The knight comes on the continue's next tick (capture ticks 3978-3979).
      playing.set(player, state); // no scan in between
      Scenes.later(player, 1, () => {
        if (playing.get(player) !== state) return;
        playing.delete(player);
        if (!lost(player, state)) summonKnight(player, state);
      });
      return;
    }
    hooks.ended?.(player, state.position);
  }

  function summonKnight(player, state) {
    const here = player.getLocation();
    const tile = besidePlayer(player, KNIGHT_OFFSETS);
    const knight = spawn(player, BLACK_KNIGHT, tile);
    if (!knight) return;
    const [say] = overheads(POSITION_SCENES[6].variant, ["Black Knight"]);
    if (say) knight.forceChat(formatPlayerText(say, player));
    knight.setPositionToFace(here);
    player.setPositionToFace(tile);
    player.getPacketSender()
      .sendGraphic(new Graphic(86, 0, 0), tile)
      .sendAreaSound(1930, tile.getX(), tile.getY(), tile.getZ(), 1, 0, 10)
      .sendEntityHint(knight);
    Scenes.later(knight, 1, () => knight.isRegistered?.() && knight.getCombat().attack(player));
    watchKnight(player, knight);
    hooks.knight?.(player, knight);
  }

  /**
   * The Wiki: "It is not necessary to kill the Black Knight; you can simply run away." What live
   * does then is uncaptured; ours: the knight goes once its owner is gone or more than 16 tiles away, and
   * a rescan at the stop summons a new one.
   */
  function watchKnight(player, knight) {
    Scenes.later(knight, 5, () => {
      if (!knight.isRegistered?.()) return;
      if (knight.getHitpoints() <= 0) return; // falling: his death still counts
      if (player.isRegistered?.() === false || !near(player.getLocation(), knight.getLocation(), 16)) {
        removeNpc(knight);
        return;
      }
      watchKnight(player, knight);
    });
  }

  /**
   * The summoned knight's death: the clue box, the mission varbits and Savant's results. It counts for a player who is casting a
   * teleport or has something open, but not for one who died with him.
   */
  function knightDefeated(player, boxItem, next) {
    if (player.getHitpoints?.() <= 0) return;
    if (playing.has(player)) drop(player, playing.get(player)); // no scene keeps the kill from counting
    player.getPacketSender().sendEntityHintRemoval?.(false);
    const lines = sceneLines(KNIGHT_DEAD.variant);
    const state = { ...begun(player), position: 6, next, lines, boxItem };
    clue(player, state);
    advance(player, state);
    if (lost(player, state) || displaced(player, state)) return;
    playing.set(player, state);
    watch(player, state);
    for (const [index, tick] of KNIGHT_DEAD.lines.entries()) {
      const show = () => {
        if (playing.get(player) !== state) return;
        const last = index === lines.length - 1;
        if (last) finish(player, state);
        showLine(player, state, lines[index], last, () => hooks.ended?.(player, 6));
      };
      if (tick === 0) show();
      else Scenes.later(state.key, tick, show);
    }
  }

  // ==========================================================================
  // The finale
  // ==========================================================================

  /** Aubury's (or any mine wizard's) teleport takes the player into the finale instead. */
  function claimEssenceTeleport(event, exit) {
    const { player } = event;
    if (playing.has(player)) return false;
    event.steps = { ...(event.steps ?? {}), 1: () => Scenes.fade(player, true) };
    event.land = () => openFinale(player, exit);
    return true;
  }

  function openFinale(player, exit) {
    const steps = variantSteps(FINALE.variant);
    const lines = sceneLines(FINALE.variant, null, ["Solus Dellagar", "Solus"]);
    const says = overheads(FINALE.variant, ["Solus Dellagar", "Solus"]);
    if (lines.length !== FINALE.lines.length || says.length !== FINALE.says.length || !steps.length) {
      throw new Error("Wanted!: the essence mine transcript no longer fits its timeline");
    }
    const state = { ...begun(player), position: 7, finale: true, lines, solus: null, rangers: [], exit };
    const scene = Scenes.open(player, "wanted-finale", FINALE.bounds, { musicTrack: FINALE.music, canTeleport: () => false }, {
      instance: { sourceChunk: FINALE.sourceChunk, size: FINALE.size }, at: FINALE.at, exit,
    });
    state.scene = scene;
    state.key = scene;
    playing.set(player, state);
    cutscene(player, true);
    state.solus = Scenes.actor(scene, SOLUS_GENERIC, FINALE.solus, [FINALE.solus[0], FINALE.solus[1] - 1]);
    // Ticks from the Curse; the instance is T+4.
    const later = (tick, callback) => Scenes.later(scene, tick - 4, () => playing.get(player) === state && callback());
    later(6, () => {
      Scenes.face(player, [FINALE.solus[0], FINALE.solus[1]]);
      state.solus?.setPositionToFace(player.getLocation());
      Scenes.camera(player, [2908, 4828, 450], [2900, 4821, 10], FINALE_RATES);
    });
    later(7, () => Scenes.fade(player, false));
    later(8, () => {
      const move = Scenes.tileFor(player, [2897, 4817, 0]);
      player.getPacketSender().sendCameraMoveTo(move.getX(), move.getY(), 300, { rate: 3, rate2: 3 });
    });
    later(47, () => {
      const move = Scenes.tileFor(player, [2911, 4831, 0]);
      player.getPacketSender().sendCameraMoveTo(move.getX(), move.getY(), 500, { rate: 10, rate2: 10 });
    });
    for (const [tick, tile] of Object.entries(FINALE.playerPlace)) later(Number(tick), () => Scenes.place(player, [...tile, 0]));
    for (const [tick, steps] of Object.entries(FINALE.playerWalk)) {
      later(Number(tick), () => {
        player.getMovementQueue().setBlockMovement(false);
        for (const step of steps) Scenes.walk(player, [...step, 0]);
      });
    }
    later(53, () => player.getMovementQueue().setBlockMovement(true));
    for (const [index, tick] of FINALE.lines.entries()) later(tick, () => finaleLine(player, state, lines[index]));
    for (const [index, ticks] of FINALE.says.entries()) {
      const parts = sayParts(says[index], FINALE.sayWords[index]);
      ticks.forEach((tick, part) => later(tick, () => state.solus?.forceChat(formatPlayerText(parts[part], player))));
    }
    later(37, () => {
      state.solus?.performGraphic(new Graphic(247, 0, 0));
      state.solus?.performAnimation(new Animation(811));
      solusAreaSound(player, state, 1651, 10);
    });
    later(69, () => {
      player.getPacketSender().sendSound(1930, 1, 0).sendSound(1930, 1, 0);
      for (const [x, y] of FINALE.rangers) state.rangers.push(Scenes.actor(scene, WHITE_RANGER, [x, y, 0], FINALE.solus));
    });
    later(81, () => {
      state.solus?.performAnimation(new Animation(1979));
      solusAreaSound(player, state, 171, 10);
      for (const [x, y] of FINALE.rangers) {
        const tile = Scenes.tileFor(player, [x, y, 0]);
        player.getPacketSender().sendGraphic(new Graphic(369, 0, 0), tile)
          .sendAreaSound(168, tile.getX(), tile.getY(), 0, 1, 0, 10);
      }
    });
    later(82, () => {
      for (const ranger of state.rangers) ranger?.showHitsplat?.(70, { mine: 17, others: 17 }, { current: 0, max: 70 });
    });
    later(83, () => { for (const ranger of state.rangers) ranger?.performAnimation(new Animation(836)); });
    // Live sends the bones with the barrage, revealed 100 client cycles later (tick 4225).
    later(84, () => {
      for (const [x, y] of FINALE.rangers) {
        Scenes.prop(ItemOnGroundManager.registerLocation(player, new Item(BONES, 1), Scenes.tileFor(player, [x, y, 0]), scene.area, { goesGlobal: false }));
      }
    });
    later(85, () => {
      for (const ranger of state.rangers.splice(0)) if (ranger) Scenes.removeActor(scene, ranger);
    });
    later(87, () => {
      talks.closeOwn(player, state.owner);
      cutscene(player, false);
      player.getPacketSender().sendCameraUnlock(false).sendCameraReset();
      Scenes.camera(player, [2898, 4818, 300], [2900, 4821, 30], FINALE_RATES);
    });
    // He says each in the chatbox too, whole, with its first part (recording 8f6aed1f, ticks 1483-1543); all but "YOU DIE NOW!".
    for (const [index, [tick]] of FINALE.says.slice(0, -1).entries()) {
      later(tick, () => finaleLine(player, state, { speaker: "Solus Dellagar", text: says[index] }));
    }
    later(116, () => {
      talks.closeOwn(player, state.owner);
      player.getPacketSender().sendCameraReset();
      const solus = state.solus;
      if (!solus) return;
      solus.setNpcTransformationId(SOLUS_ATTACKABLE);
      const definition = solus.getCurrentDefinition?.();
      if (definition?.getHitpoints?.()) solus.setHitpoints(definition.getHitpoints());
      hooks.fight?.(player, solus);
      Scenes.later(scene, 1, () => solus.isRegistered?.() && solus.getCombat().attack(player));
    });
  }

  /** One of the finale's held lines, unless something else is open. The scene goes on without it. */
  function finaleLine(player, state, line) {
    if (!talks.leaving(player) && !displaced(player, state)) showLine(player, state, line, false);
  }

  function sayParts(text, words) {
    if (!words) return [text];
    const all = String(text).split(" ");
    const parts = [];
    let start = 0;
    for (const count of words) {
      parts.push(all.slice(start, start + count).join(" "));
      start += count;
    }
    return parts;
  }

  function solusAreaSound(player, state, sound, range) {
    const from = state.solus?.getLocation();
    if (from) player.getPacketSender().sendAreaSound(sound, from.getX(), from.getY(), from.getZ(), 1, 0, range);
  }

  /** Solus died (capture tick 4297 = K): the hat and Savant's farewell, then home. */
  function finaleWon(player) {
    const state = playing.get(player);
    if (!state?.finale || state.won) return;
    state.won = true;
    state.solus = null;
    const lines = sceneLines(FINALE_DONE.variant);
    const scene = state.scene;
    const later = (tick, callback) => Scenes.later(scene, tick, () => playing.get(player) === state && callback());
    later(2, () => {
      advance(player, state);
    });
    for (const [index, tick] of FINALE_DONE.lines.entries()) {
      if (index === lines.length - 1) continue;
      later(tick, () => finaleLine(player, state, lines[index]));
    }
    later(13, () => Scenes.fade(player, true));
    /** Home. A forced movement or a teleport under way lands first, still in the mine; a death's respawn is its own way out (finaleEnded). */
    const goHome = () => {
      if (talks.leaving(player)) return Scenes.later(scene, 1, () => playing.get(player) === state && goHome());
      state.leaving = true;
      const exit = state.exit;
      Scenes.end(player, false);
      player.moveTo(at(exit));
      state.serial = talks.serial(player);
      Scenes.later(player, 5, () => Scenes.fade(player, false));
      Scenes.later(player, 6, () => {
        playing.delete(player);
        if (lost(player, state) || displaced(player, state)) return;
        showLine(player, state, lines[lines.length - 1], true, () => hooks.ended?.(player, 7));
      });
    };
    later(17, goHome);
  }

  function finaleEnded(player, scene, logout) {
    const state = playing.get(player);
    if (!state?.finale || state.leaving) return;
    // Left early (a death, a logout): the hunt stays on the mine; the next teleport plays it again,
    // unless Solus was already beaten, which hands over what is left.
    playing.delete(player);
    if (state.won) advance(player, state);
    if (!logout) {
      Scenes.closeFade(player);
      talks.closeOwn(player, state.owner);
    }
  }

  /** Ends a scene that has lost its player, with nothing more of it. */
  function drop(player, state) {
    if (playing.get(player) !== state) return;
    playing.delete(player);
    TaskManager.cancelTasks(state.key);
    if (state.solus) removeNpc(state.solus);
    if (state.held && player.isRegistered?.() !== false) {
      cutscene(player, false);
      player.getPacketSender().sendCameraReset();
    }
    talks.closeOwn(player, state.owner);
  }

  /** A logout or death mid-scene. The finale's instance ends itself (finaleEnded). */
  function abort(player) {
    const state = playing.get(player);
    if (state && !state.finale) drop(player, state);
  }

  return {
    playScan, playScanEffect, knightDefeated, claimEssenceTeleport, finaleWon, active, abort,
    isFinale: (player) => playing.get(player)?.finale === true,
  };
};

module.exports.POSITION_SCENES = POSITION_SCENES;
module.exports.FINALE = FINALE;
module.exports.KNIGHT_DEAD = KNIGHT_DEAD;
module.exports.FINALE_DONE = FINALE_DONE;
