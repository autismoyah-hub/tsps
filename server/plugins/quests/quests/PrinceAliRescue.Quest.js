/** Prince Ali Rescue. Capture evidence: docs/f2p-coastal-parity.md. */
module.exports = function registerPrinceAliRescueQuest(api) {
  const { ItemIdentifiers, NpcIdentifiers, ObjectIdentifiers, Location, GameObject, Animation, Skill, Task, TaskManager, ActionDialogue, DialogueChainBuilder, StatementDialogue, Item } = api.core;
  const { registerQuest, startTranscript, questStartMessage } = require("../QuestRuntime");
  const { createQuestScenes } = require("../QuestScenes");
  const PassThroughLoc = require("../../objects/PassThroughLoc");
  const { crossingFor } = require("../../objects/WallDoor.Doors");
  const Scenes = createQuestScenes(api);

  const VARP_PRINCE_ALI_RESCUE = 273;
  const STAGE_STARTED = 10;
  const STAGE_SPOKEN_TO_OSMAN = 20;
  const STAGE_KEY_MADE = 21;
  const STAGE_KEY_CLAIMED = 22;
  const STAGE_PREPARATION_COMPLETE = 30;
  const STAGE_FIRST_BEER = 31;
  const STAGE_GUARD_DRUNK = 40;
  const PRISON_GATE_ID = ObjectIdentifiers.PRISON_GATE_5;
  const CELL_TILE = new Location(3123, 3243, 0);
  /** The cell gate stands open for two ticks as these: the frame on its own tile, the leaf on the tile north of it. */
  const CELL_GATE_FRAME_OPEN_ID = 38848;
  const CELL_GATE_LEAF_OPEN_ID = 1548;
  const CELL_GATE_LEAF_TILE = new Location(3123, 3244, 0);
  const CELL_GATE_OPEN_TICKS = 2;
  const STAGE_KELI_TIED = 50;
  const STAGE_PRINCE_SAVED = 100;
  const STAGE_COMPLETE = 110;
  /** Set once Leela's first-visit conversation has played, so later stage-20 visits take her return lines. */
  const LEELA_MET_ATTRIBUTE = "prince-ali-rescue:leela-met";

  const HASSAN_NPC_ID = NpcIdentifiers.CHANCELLOR_HASSAN;
  /**
   * Ids the plugin has always recognised that are absent from the generated
   * NpcIdentifiers enum (older cache variants).
   */
  const OSMAN_LEGACY_NPC_ID = 6165;
  const AGGIE_LEGACY_NPC_ID = 4284;
  const JOE_LEGACY_NPC_ID = 4275;
  const LADY_KELI_LEGACY_NPC_ID = 4281;
  const PRINCE_ALI_LEGACY_NPC_ID = 4282;

  const OSMAN_NPC_IDS = new Set([NpcIdentifiers.OSMAN_9, OSMAN_LEGACY_NPC_ID]);
  const LEELA_NPC_ID = NpcIdentifiers.LEELA;
  const NED_NPC_ID = NpcIdentifiers.NED;
  const AGGIE_NPC_IDS = new Set([NpcIdentifiers.AGGIE, NpcIdentifiers.AGGIE_2, AGGIE_LEGACY_NPC_ID]);
  const JOE_NPC_IDS = new Set([NpcIdentifiers.JOE_5, JOE_LEGACY_NPC_ID]);
  const LADY_KELI_NPC_IDS = new Set([NpcIdentifiers.LADY_KELI, LADY_KELI_LEGACY_NPC_ID]);
  const PRINCE_ALI_NPC_IDS = new Set([
    NpcIdentifiers.PRINCE_ALI,
    NpcIdentifiers.PRINCE_ALI_2,
    PRINCE_ALI_LEGACY_NPC_ID,
  ]);

  const QUEST_NPC_IDS = new Set([
    HASSAN_NPC_ID,
    ...OSMAN_NPC_IDS,
    LEELA_NPC_ID,
    NED_NPC_ID,
    ...AGGIE_NPC_IDS,
    ...LADY_KELI_NPC_IDS,
    ...JOE_NPC_IDS,
    ...PRINCE_ALI_NPC_IDS,
  ]);

  const COINS_ITEM_ID = ItemIdentifiers.COINS;
  const JUG_OF_WATER_ITEM_ID = ItemIdentifiers.JUG_OF_WATER;
  const BUCKET_OF_WATER_ITEM_ID = ItemIdentifiers.BUCKET_OF_WATER;
  const POT_OF_FLOUR_ITEM_ID = ItemIdentifiers.POT_OF_FLOUR;
  const ASHES_ITEM_ID = ItemIdentifiers.ASHES;
  const REDBERRIES_ITEM_ID = ItemIdentifiers.REDBERRIES;
  const YELLOW_DYE_ITEM_ID = ItemIdentifiers.YELLOW_DYE;
  const BALL_OF_WOOL_ITEM_ID = ItemIdentifiers.BALL_OF_WOOL;
  const SOFT_CLAY_ITEM_ID = ItemIdentifiers.SOFT_CLAY;
  const BRONZE_BAR_ITEM_ID = ItemIdentifiers.BRONZE_BAR;
  const BEER_ITEM_ID = ItemIdentifiers.BEER;
  const ROPE_ITEM_ID = ItemIdentifiers.ROPE;
  const PINK_SKIRT_ITEM_ID = ItemIdentifiers.PINK_SKIRT;
  const BRONZE_KEY_ITEM_ID = ItemIdentifiers.BRONZE_KEY;
  // Cache names both wigs "Wig"; keep the readable quest aliases.
  const BLONDE_WIG_ITEM_ID = ItemIdentifiers.WIG;
  const GREY_WIG_ITEM_ID = ItemIdentifiers.WIG_2;
  const KEY_PRINT_ITEM_ID = ItemIdentifiers.KEY_PRINT;
  const SKIN_PASTE_ITEM_ID = ItemIdentifiers.PASTE;

  const KEY_REPLACEMENT_COST = 15;
  /** human_furnace: played as Smelt makes the key (rev 242 capture). */
  const FURNACE_ANIMATION_ID = 899;
  /** Live synths: the furnace, Joe drinking, the bronze key turning and the cell gate opening. */
  const FURNACE_SOUND = 2725;
  const DRINK_SOUND = 2401;
  const UNLOCK_SOUND = 2419;
  const GATE_OPEN_SOUND = 71;

  /**
   * Tying Keli and the Prince's escape (011907e1 t1229-1233 and t1262-1266, 02f343d4 t1399-1403 and
   * t1427-1431): the box without its continue and the fade-out, the change three ticks later, then the
   * fade-in and the continue a tick after that.
   */
  const RESCUE_CHANGE_TICKS = 3;
  const RESCUE_FADE_TICKS = 4;

  /** Quest transcript step ids whose action we execute. */
  const LEELA_GIVES_KEY = "NVdPNU";
  const LEELA_GIVES_REPLACEMENT_KEY = "QWXeY9";
  const OSMAN_TAKES_IMPRINT = "3VGxE9";
  // The wig hand-over is found by its own box text: Prince Ali Rescue's Ned page, his post-quest page and the
  // Dragon Slayer I pages that offer the request are copies of one conversation, and each copy's step id changes
  // whenever the data is regenerated.
  const NED_GIVES_WIG_TEXT = "Ned gives you a pretty good wig.";
  const AGGIE_TAKES_INGREDIENTS = "NxwQUL";
  const AGGIE_GIVES_PASTE = "pJjbEz";
  const KELI_SHOWS_KEY = "y-zvZE";
  const KELI_TAKES_IMPRINT = "yhHGpM";
  const KELI_TIED_UP = "aw4xu7";
  const JOE_TAKES_ONE_BEER = "TDhBVe";
  const JOE_TAKES_TWO_BEERS = "KxLvNg";
  const PRINCE_ESCAPES = "WQdAq1";
  const HASSAN_COMPLETES = "ctDkjC";

  const PAR = (variant) => ({ page: "Prince Ali Rescue", variant });
  const PAR_HIST = (variant) => ({ page: "Prince Ali Rescue/Historical", variant });

  let quest;
  const accepted = new WeakSet();
  const pastePending = new WeakSet();
  const tying = new WeakSet();
  const escaping = new WeakSet();

  const held = (player, itemId, amount = 1) => player.getInventory().getAmount(itemId) >= amount;
  const waterItem = (player) =>
    held(player, BUCKET_OF_WATER_ITEM_ID)
      ? BUCKET_OF_WATER_ITEM_ID
      : held(player, JUG_OF_WATER_ITEM_ID)
        ? JUG_OF_WATER_ITEM_ID
        : undefined;
  const hasPasteIngredients = (player) =>
    waterItem(player) !== undefined &&
    held(player, ASHES_ITEM_ID) &&
    held(player, POT_OF_FLOUR_ITEM_ID) &&
    held(player, REDBERRIES_ITEM_ID);
  const hasDisguise = (player) =>
    held(player, BLONDE_WIG_ITEM_ID) &&
    held(player, PINK_SKIRT_ITEM_ID) &&
    held(player, SKIN_PASTE_ITEM_ID);
  const readyForRescue = (player) => hasDisguise(player) && held(player, BRONZE_KEY_ITEM_ID) && held(player, ROPE_ITEM_ID);

  /** Live's journal markup, as the colours it stands for. */
  const journalColours = (line) => line.replaceAll("@qj_normal@", "<col=000080>").replaceAll("@qj_highlight@", "<col=800000>");
  const JOURNAL_HASSAN = [
    "<str>I spoke to Hassan, the Chancellor to the Emir of Al Kharid, in",
    "<str>the Al Kharid Palace. He asked for my help with an urgent",
    "<str>matter, and directed me to speak to Osman, Al Kharid's",
    "<str>Spymaster.",
  ];
  /** Before Leela has been met (02f343d4 t951, 011907e1 t817). */
  const JOURNAL_FIND_LEELA = [
    ...JOURNAL_HASSAN,
    "@qj_normal@I spoke to @qj_highlight@Osman@qj_normal@ outside the @qj_highlight@Al Kharid Palace@qj_normal@. He informed me",
    "@qj_normal@that @qj_highlight@Prince Ali@qj_normal@, the @qj_highlight@Emir's@qj_normal@ heir, was captured by a group of",
    "@qj_normal@@qj_highlight@Bandits@qj_normal@ and taken to an @qj_highlight@Abandoned Jail@qj_normal@ east of @qj_highlight@Draynor",
    "@qj_normal@@qj_highlight@Village@qj_normal@. @qj_highlight@Osman@qj_normal@ asked for my help in rescuing @qj_highlight@Prince Ali@qj_normal@, and",
    "@qj_normal@suggested I speak with @qj_highlight@Leela@qj_normal@, who I can find spying on the",
    "@qj_normal@@qj_highlight@Jail@qj_normal@.",
  ].map(journalColours);
  /** After Leela's plan, carrying the whole disguise and still without the key (02f343d4 t1027, 011907e1 t883). */
  const JOURNAL_DISGUISE_READY = [
    ...JOURNAL_HASSAN,
    "<str>I spoke to Osman outside the Al Kharid Palace. He informed me",
    "<str>that Prince Ali, the Emir's heir, was captured by a group of",
    "<str>Bandits and taken to an Abandoned Jail east of Draynor",
    "<str>Village. Osman asked for my help in rescuing Prince Ali, and",
    "<str>suggested I speak with Leela in Draynor Village.",
    "@qj_normal@To free @qj_highlight@Prince Ali@qj_normal@, I need to create him a disguise to make him",
    "@qj_normal@look like @qj_highlight@Lady Keli@qj_normal@, the leader of the @qj_highlight@Bandits@qj_normal@. I also need to",
    "@qj_normal@make a copy of the key to his cell.",
    "",
    "@qj_normal@I need a @qj_highlight@Blonde Wig@qj_normal@, a @qj_highlight@Pink Skirt@qj_normal@ and some @qj_highlight@Skin Paste@qj_normal@ for the",
    "@qj_normal@disguise. I have all of these with me.",
    "",
    "@qj_normal@According to @qj_highlight@Leela@qj_normal@, @qj_highlight@Lady Keli@qj_normal@ has the only @qj_highlight@Cell Key@qj_normal@. However, if",
    "@qj_normal@I can convince her to show it to me, I might be able to use",
    "@qj_normal@some @qj_highlight@Soft Clay@qj_normal@ to make an @qj_highlight@Imprint@qj_normal@ of it. If I then take this",
    "@qj_normal@@qj_highlight@Imprint@qj_normal@ and a @qj_highlight@Bronze Bar@qj_normal@ to @qj_highlight@Osman@qj_normal@ he will tell me what I need",
    "@qj_normal@to do with them.",
  ].map(journalColours);

  function buildJournal(player, questHandle) {
    const stage = questHandle.getStage(player);
    if (stage === 0) {
      return [
        "I can start this quest by speaking to <col=800000>Chancellor Hassan</col>",
        "in <col=800000>Al Kharid Palace</col>.",
      ];
    }
    if (stage === STAGE_STARTED) {
      return [
        "<str>I offered to help Chancellor Hassan.</str>",
        "He told me to report to <col=800000>Osman</col>, the spymaster.",
      ];
    }
    if (stage === STAGE_SPOKEN_TO_OSMAN) {
      if (!player.getAttribute(LEELA_MET_ATTRIBUTE)) return JOURNAL_FIND_LEELA.slice();
      if (hasDisguise(player) && !held(player, KEY_PRINT_ITEM_ID) && !held(player, BRONZE_KEY_ITEM_ID)) return JOURNAL_DISGUISE_READY.slice();
    }
    const summary = [
      "<str>Prince Ali was kidnapped and is held near Draynor Village.</str>",
      "<str>I must disguise him and tie up Lady Keli to free him.</str>",
    ];
    if (stage >= STAGE_SPOKEN_TO_OSMAN && stage < STAGE_PREPARATION_COMPLETE) {
      return [
        ...summary,
        "",
        "I should speak to <col=800000>Leela</col> near Draynor Village.",
        held(player, BRONZE_KEY_ITEM_ID)
          ? "<str>I have the duplicate bronze key.</str>"
          : stage < STAGE_KEY_MADE
            ? "I must give <col=800000>Osman</col> the key print and a bronze bar."
            : "I should collect the bronze key from <col=800000>Leela</col>.",
        held(player, ROPE_ITEM_ID) ? "<str>I have rope for Lady Keli.</str>" : "I need rope to tie Lady Keli up.",
        held(player, SKIN_PASTE_ITEM_ID)
          ? "<str>I have skin paste.</str>"
          : "I need something to lighten the Prince's skin.",
        held(player, PINK_SKIRT_ITEM_ID)
          ? "<str>I have a pink skirt.</str>"
          : "I need a pink skirt like Lady Keli's.",
        held(player, BLONDE_WIG_ITEM_ID) ? "<str>I have a blonde wig.</str>" : "I need a blonde wig.",
      ];
    }
    if (stage === STAGE_PREPARATION_COMPLETE) {
      return [
        ...summary,
        "",
        "Before freeing Prince Ali, I need to deal with the door guard.",
        "Leela suggested finding his weakness.",
      ];
    }
    if (stage === STAGE_GUARD_DRUNK) {
      return [
        ...summary,
        "<str>I got Joe drunk so he cannot interfere.</str>",
        "",
        "I should use my <col=800000>rope</col> on <col=800000>Lady Keli</col>.",
      ];
    }
    if (stage === STAGE_KELI_TIED) {
      return [
        ...summary,
        "<str>I got Joe drunk and tied Lady Keli in a cupboard.</str>",
        "",
        "I can now unlock the cell and give Prince Ali the full disguise.",
      ];
    }
    if (stage === STAGE_PRINCE_SAVED) {
      return [
        ...summary,
        "<str>I disguised Prince Ali and helped him escape.</str>",
        "",
        "I should return to <col=800000>Chancellor Hassan</col> for my reward.",
      ];
    }
    if (stage >= STAGE_COMPLETE) {
      return [
        ...summary,
        "<str>I got Joe drunk and tied Lady Keli up.</str>",
        "<str>I disguised Prince Ali and helped him escape.</str>",
        "<str>Chancellor Hassan rewarded me for the rescue.</str>",
        "",
        "<col=ff0000>QUEST COMPLETE!</col>",
      ];
    }
    return summary;
  }

  function hassanVariant(stage) {
    if (stage >= STAGE_COMPLETE) {
      return { page: "Chancellor Hassan", variant: "standard-dialogue-after-completing-prince-ali-rescue" };
    }
    if (stage >= STAGE_PRINCE_SAVED) return PAR("prince-ali-rescued-talking-to-chancellor-hassan");
    if (stage >= STAGE_SPOKEN_TO_OSMAN) return PAR("starting-out-talking-to-chancellor-hassan-talking-to-him-after-meeting-osman");
    if (stage >= STAGE_STARTED) return PAR("starting-out-talking-to-chancellor-hassan-talking-to-him-again-before-meeting-osman");
    return PAR("starting-out-talking-to-chancellor-hassan");
  }

  function osmanVariant(stage) {
    // "Prince Ali is safe once more. Chancellor Hassan has your payment." is the
    // pre-reward line. Once the reward is claimed the transcript's post-quest line
    // takes over, as Contact.Quest.js does for Osman after Contact!.
    if (stage >= STAGE_COMPLETE) return "standard-dialogue-after-prince-ali-rescue";
    if (stage >= STAGE_PRINCE_SAVED) return PAR("prince-ali-rescued-talking-to-osman");
    if (stage === STAGE_STARTED) return PAR("starting-out-talking-to-osman");
    if (stage >= STAGE_SPOKEN_TO_OSMAN && stage < STAGE_PREPARATION_COMPLETE) {
      return PAR("starting-out-talking-to-osman-talking-to-osman-again");
    }
    return null;
  }

  function leelaVariant(player, stage) {
    if (stage >= STAGE_PRINCE_SAVED) return PAR("prince-ali-rescued-talking-to-leela");
    // Wiki: the first visit explains the plan (handleLine cuts it short for a player who has everything);
    // coming back asks "Do you have everything needed yet?".
    if (stage === STAGE_SPOKEN_TO_OSMAN) {
      if (!player.getAttribute(LEELA_MET_ATTRIBUTE)) return PAR("starting-out-talking-to-leela");
      if (readyForRescue(player)) return PAR("preparations-for-rescue-talking-to-leela-after-having-all-the-required-items");
      return PAR("starting-out-talking-to-leela-talking-to-leela-again");
    }
    if (stage > STAGE_SPOKEN_TO_OSMAN && stage < STAGE_PREPARATION_COMPLETE && readyForRescue(player)) {
      return PAR("preparations-for-rescue-talking-to-leela-after-having-all-the-required-items");
    }
    if (stage >= STAGE_KEY_CLAIMED) {
      if (!held(player, BRONZE_KEY_ITEM_ID)) {
        return PAR(
          "preparations-for-rescue-talking-to-leela-after-having-all-the-required-items-talking-to-leela-again-if-the-player-lost-the-key"
        );
      }
      if (stage < STAGE_PREPARATION_COMPLETE && hasDisguise(player)) {
        return PAR("preparations-for-rescue-talking-to-leela-after-having-all-the-required-items");
      }
      if (stage === STAGE_PREPARATION_COMPLETE) {
        return PAR("executing-the-rescue-talking-to-leela-again-after-speaking-to-joe");
      }
      if (stage === STAGE_GUARD_DRUNK || stage === STAGE_KELI_TIED) {
        return PAR("executing-the-rescue-talking-to-leela-once-joe-is-drunk");
      }
      return PAR("starting-out-talking-to-leela-talking-to-leela-again");
    }
    if (stage === STAGE_KEY_MADE) {
      return PAR_HIST("preparations-for-rescue-talking-to-leela-after-having-all-the-required-items");
    }
    if (stage >= STAGE_SPOKEN_TO_OSMAN) return PAR("starting-out-talking-to-leela");
    return null;
  }

  function nedVariant(player, stage) {
    const active = stage >= STAGE_SPOKEN_TO_OSMAN && stage < STAGE_PRINCE_SAVED;
    if (active && !held(player, GREY_WIG_ITEM_ID) && !held(player, BLONDE_WIG_ITEM_ID)) {
      return PAR("preparations-for-rescue-talking-to-ned");
    }
    return null;
  }

  function aggieVariant(player, stage) {
    const active = stage >= STAGE_SPOKEN_TO_OSMAN && stage < STAGE_PRINCE_SAVED;
    if (active && !held(player, SKIN_PASTE_ITEM_ID)) return PAR("preparations-for-rescue-talking-to-aggie");
    return null;
  }

  function keliVariant(stage) {
    if (stage >= STAGE_PRINCE_SAVED) return null;
    if (stage >= STAGE_GUARD_DRUNK) return PAR("executing-the-rescue-dealing-with-lady-keli");
    if (stage >= STAGE_SPOKEN_TO_OSMAN) return PAR("preparations-for-rescue-talking-to-lady-keli");
    return null;
  }

  function joeVariant(stage) {
    if (stage >= STAGE_PRINCE_SAVED) return PAR("executing-the-rescue-talking-to-joe-after-prince-ali-s-escape");
    if (stage === STAGE_GUARD_DRUNK || stage === STAGE_KELI_TIED) {
      return PAR("executing-the-rescue-talking-to-joe-talking-to-joe-once-he-is-drunk");
    }
    if (stage === STAGE_PREPARATION_COMPLETE || stage === STAGE_FIRST_BEER) return PAR("executing-the-rescue-talking-to-joe");
    if (stage >= STAGE_SPOKEN_TO_OSMAN) return PAR("preparations-for-rescue-talking-to-joe");
    return null;
  }

  function princeVariant(stage) {
    if (stage >= STAGE_PRINCE_SAVED) return PAR("prince-ali-rescued-talking-to-prince-ali");
    return PAR("executing-the-rescue-talking-to-prince-ali");
  }

  function reward(player) {
    // Live: Hassan takes the bronze key in the same update as the payment, so a
    // full bag's freed slot takes the coins. Coins merge with an existing stack;
    // a full bag with no coin stack keeps the 700-coin reward as a ground drop.
    if (held(player, BRONZE_KEY_ITEM_ID)) player.getInventory().deleteNumber(BRONZE_KEY_ITEM_ID, 1);
    player.getInventory().forceAdd(player, new Item(COINS_ITEM_ID, 700));
  }

  function selectVariant({ npcId, player }) {
    const stage = quest.getStage(player);
    if (npcId === HASSAN_NPC_ID) return hassanVariant(stage);
    if (OSMAN_NPC_IDS.has(npcId)) return osmanVariant(stage);
    if (npcId === LEELA_NPC_ID) return leelaVariant(player, stage);
    if (npcId === NED_NPC_ID) return nedVariant(player, stage);
    if (AGGIE_NPC_IDS.has(npcId)) return aggieVariant(player, stage);
    if (LADY_KELI_NPC_IDS.has(npcId)) return keliVariant(stage);
    if (JOE_NPC_IDS.has(npcId)) return joeVariant(stage);
    if (PRINCE_ALI_NPC_IDS.has(npcId)) return princeVariant(stage);
    return null;
  }

  function answerCondition({ npcId, player, text }) {
    const value = String(text).toLowerCase();
    const stage = quest.getStage(player);

    // Ned's menus offer the wig request only while this quest still needs it (rsprox 900240).
    if (value.includes("needs a wig for prince ali rescue")) return npcId === NED_NPC_ID && nedVariant(player, stage) !== null;

    if (OSMAN_NPC_IDS.has(npcId)) {
      if (value.includes("has the key imprint but no bronze bar")) {
        return held(player, KEY_PRINT_ITEM_ID) && !held(player, BRONZE_BAR_ITEM_ID);
      }
      if (value.includes("has the key imprint and a bronze bar")) {
        return held(player, KEY_PRINT_ITEM_ID) && held(player, BRONZE_BAR_ITEM_ID);
      }
      if (value.includes("has not acquired the key imprint")) return !held(player, KEY_PRINT_ITEM_ID);
      return null;
    }

    if (npcId === LEELA_NPC_ID) {
      if (value.includes("hasn't obtained the key print yet")) return !held(player, KEY_PRINT_ITEM_ID);
      if (value.includes("has the key print in their inventory")) return held(player, KEY_PRINT_ITEM_ID);
      if (value.includes("does not have 15 coins")) return !held(player, COINS_ITEM_ID, KEY_REPLACEMENT_COST);
      if (value.includes("has 15 coins")) return held(player, COINS_ITEM_ID, KEY_REPLACEMENT_COST);
      if (value.includes("has the disguise, the key and a rope")) return readyForRescue(player);
      return null;
    }

    if (npcId === NED_NPC_ID) {
      if (value.includes("doesn't have 15 coins")) return !held(player, COINS_ITEM_ID, 15);
      if (value.includes("has 15 coins")) return held(player, COINS_ITEM_ID, 15);
      if (value.includes("does not have 4 balls of wool")) return !held(player, BALL_OF_WOOL_ITEM_ID, 4);
      if (value.includes("has 4 balls of wool")) return held(player, BALL_OF_WOOL_ITEM_ID, 4);
      if (value.includes("has not completed the the fremennik isles")) return true;
      if (value.includes("has completed the the fremennik isles")) return false;
      if (value.includes("does not have three balls of wool")) return !held(player, BALL_OF_WOOL_ITEM_ID, 3);
      if (value.includes("has three balls of wool")) return held(player, BALL_OF_WOOL_ITEM_ID, 3);
      return null;
    }

    if (AGGIE_NPC_IDS.has(npcId)) {
      if (value.includes("does not have all the required items")) return !hasPasteIngredients(player);
      if (value.includes("has all the required items")) return hasPasteIngredients(player);
      // Aggie's own dye dialogue is AggieDyes.plugin.js's.
      return null;
    }

    if (LADY_KELI_NPC_IDS.has(npcId)) {
      if (value.includes("doesn't have soft clay or already has the key print")) {
        return !held(player, SOFT_CLAY_ITEM_ID) || held(player, KEY_PRINT_ITEM_ID);
      }
      if (value.includes("if the player is not ready")) {
        return stage < STAGE_GUARD_DRUNK || (stage < STAGE_KELI_TIED && !held(player, ROPE_ITEM_ID));
      }
      if (value.includes("used rope on lady keli")) return stage >= STAGE_KELI_TIED;
      if (value.includes("is ready and talks to lady keli")) {
        return stage >= STAGE_GUARD_DRUNK && stage < STAGE_KELI_TIED && held(player, ROPE_ITEM_ID);
      }
      return null;
    }

    if (JOE_NPC_IDS.has(npcId)) {
      if (value.includes("has less than three beers")) return !held(player, BEER_ITEM_ID, 2);
      if (value.includes("has two more beers")) return held(player, BEER_ITEM_ID, 2);
      return null;
    }

    if (PRINCE_ALI_NPC_IDS.has(npcId)) {
      const ready = stage >= STAGE_KELI_TIED && stage < STAGE_PRINCE_SAVED && hasDisguise(player) && held(player, BRONZE_KEY_ITEM_ID);
      if (value.includes("does not have a complete disguise and key")) return !ready;
      if (value.includes("has a complete disguise and key")) return ready;
      return null;
    }

    return null;
  }

  // "Yes." on "Start the Prince Ali Rescue quest?" carries this slug.
  function handleStartHook({ player, hook }) {
    if (hook !== "quest:prince-ali-rescue:start") return;
    if (quest.getStage(player) >= STAGE_STARTED) return;
    accepted.add(player);
  }

  function handleLine(event) {
    const { player, npcId } = event;
    const line = String(event.text ?? "");
    const postQuestOsmanLine = OSMAN_NPC_IDS.has(npcId)
      && line.startsWith("Well done. A great rescue.")
      && quest.getStage(player) >= STAGE_COMPLETE;
    if (postQuestOsmanLine) {
      const status = { player, asked: false };
      api.emitCustomEvent("sorceress-s-garden:osman-help-status", status);
      if (!status.asked) {
        event.after = () => openOsmanGardenHelpMenu(player, npcId, event.npc);
      }
    }
    if (npcId === HASSAN_NPC_ID && line.startsWith("You'll find our Spymaster")) event.before = () => {
      if (!accepted.has(player) || quest.getStage(player) !== 0) return;
      accepted.delete(player);
      quest.setStage(player, STAGE_STARTED);
      player.sendMessage(questStartMessage(player, "Prince Ali Rescue"));
    };
    if (OSMAN_NPC_IDS.has(npcId) && line.startsWith("Sounds like I should head on over")) event.before = () => {
      if (quest.getStage(player) === STAGE_STARTED) quest.setStage(player, STAGE_SPOKEN_TO_OSMAN);
    };
    // Meeting Leela with everything already carried skips the plan and moves the quest on (f5089c30 t3475-3479).
    if (npcId === LEELA_NPC_ID && line.startsWith("I need to obtain a copy of the key to the Prince's cell")
      && quest.getStage(player) === STAGE_SPOKEN_TO_OSMAN && readyForRescue(player)) {
      event.text = "Yes. In fact, I already have everything we need.";
      event.after = () => startTranscript(api, player, npcId, "Prince Ali Rescue",
        "preparations-for-rescue-talking-to-leela-after-having-all-the-required-items",
        (steps) => steps.slice(steps.findIndex((step) => String(step.text ?? "").startsWith("Good work. Now, before breaking the Prince out"))), event.npc);
    }
    // The plan has been told once Leela confirms the summary. Line events fire while the chain is
    // built, so the marker waits for `before` (the line being reached); closing earlier replays it.
    if (npcId === LEELA_NPC_ID && line.startsWith("I'd say that's a good summary.")) event.before = () => {
      if (quest.getStage(player) >= STAGE_SPOKEN_TO_OSMAN) player.setAttribute(LEELA_MET_ATTRIBUTE, true);
    };
    if (npcId === LEELA_NPC_ID && line.startsWith("Good work. Now, before breaking the Prince out")) event.before = () => {
      const stage = quest.getStage(player);
      if (stage >= STAGE_SPOKEN_TO_OSMAN && stage < STAGE_PREPARATION_COMPLETE && readyForRescue(player)) quest.setStage(player, STAGE_PREPARATION_COMPLETE);
    };
  }

  function startOsmanGardenDialogue(steps) {
    const sqirkTopic = steps.find((step) => step.type === "choice")?.options?.find(
      (option) => option.text === "I'd like to talk about sq'irks."
    );
    return sqirkTopic?.steps ?? [];
  }

  function openOsmanGardenHelpMenu(player, npcId, npc) {
    const { OptionDialogue } = api.core;
    const menu = new OptionDialogue(0, {
      executeOption(option) {
        player.getPacketSender().sendInterfaceRemoval();
        if (Number(option) !== 1) return;
        api.emitCustomEvent("sorceress-s-garden:osman-helped", { player });
        startTranscript(
          api,
          player,
          npcId,
          "Osman",
          "sorceress-s-garden-related-dialogue",
          startOsmanGardenDialogue,
          npc
        );
      },
    }, "Is there anything I can help you with?");
    player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(menu));
  }

  function later(player, ticks, action) {
    const task = new Task(ticks, player, false);
    task.execute = () => { task.stop(); if (player.isRegistered?.() !== false) action(); };
    TaskManager.submit(task);
  }

  function handleAction(event) {
    if (!QUEST_NPC_IDS.has(event.npcId)) return;
    const { player, stepId, npcId } = event;

    // Prose "missing"/"unavailable" markers in the mixed transcript would
    // otherwise abort the branch; skip past them.
    const type = event.step?.type;
    if (type === "missing" || type === "unavailable") {
      event.handled = true;
      event.end = false;
      return;
    }

    if (stepId === LEELA_GIVES_KEY) {
      if (quest.getStage(player) !== STAGE_KEY_MADE) return;
      if (player.getInventory().isFull()) {
        player.sendMessage("You need a free inventory space for the key.");
        event.handled = true;
        event.end = false;
        return;
      }
      player.getInventory().adds(BRONZE_KEY_ITEM_ID, 1);
      quest.setStage(player, STAGE_KEY_CLAIMED);
      event.box = { statement: true };
      event.end = false;
      return;
    }

    if (stepId === LEELA_GIVES_REPLACEMENT_KEY) {
      if (held(player, COINS_ITEM_ID, KEY_REPLACEMENT_COST) && !held(player, BRONZE_KEY_ITEM_ID)) {
        player.getInventory().deleteNumber(COINS_ITEM_ID, KEY_REPLACEMENT_COST);
        player.getInventory().adds(BRONZE_KEY_ITEM_ID, 1);
      }
      event.box = { statement: true };
      event.end = false;
      return;
    }

    if (stepId === OSMAN_TAKES_IMPRINT) {
      if (!held(player, KEY_PRINT_ITEM_ID) || !held(player, BRONZE_BAR_ITEM_ID)) return;
      player.getInventory().deleteNumber(KEY_PRINT_ITEM_ID, 1);
      player.getInventory().deleteNumber(BRONZE_BAR_ITEM_ID, 1);
      quest.setStage(player, STAGE_KEY_MADE);
      event.box = { statement: true };
      event.end = false;
      return;
    }

    if (npcId === NED_NPC_ID && (stepId === "T0Ll6J" || stepId === "iAbPH4" || stepId === "pCcGIe")) {
      const currency = stepId === "pCcGIe" ? BALL_OF_WOOL_ITEM_ID : COINS_ITEM_ID;
      const amount = stepId === "pCcGIe" ? 4 : 15;
      const inventory = player.getInventory();
      if (!held(player, currency, amount) || (inventory.isFull() && currency === COINS_ITEM_ID && inventory.getAmount(currency) > amount)) {
        event.handled = true; event.end = true; return;
      }
      inventory.deleteNumber(currency, amount);
      inventory.adds(ROPE_ITEM_ID, 1);
      // Recorded (rsprox 1718 t8378/8379): the task lands once the wool-for-rope box is continued.
      if (currency === BALL_OF_WOOL_ITEM_ID) event.after = () => api.emitCustomEvent("league:complete-task", { player, id: "have-ned-make-you-some-rope" });
      event.box = { statement: true };
      return;
    }

    if (npcId === NED_NPC_ID && event.text === NED_GIVES_WIG_TEXT) {
      if (!held(player, BALL_OF_WOOL_ITEM_ID, 3)) return;
      player.getInventory().deleteNumber(BALL_OF_WOOL_ITEM_ID, 3);
      player.getInventory().adds(GREY_WIG_ITEM_ID, 1);
      event.box = { items: [GREY_WIG_ITEM_ID] };
      event.end = false;
      return;
    }

    if (stepId === AGGIE_TAKES_INGREDIENTS) {
      if (!hasPasteIngredients(player)) { event.handled = true; event.end = true; return; }
      pastePending.add(player);
      event.box = { items: [REDBERRIES_ITEM_ID, POT_OF_FLOUR_ITEM_ID] };
      return;
    }
    if (stepId === AGGIE_GIVES_PASTE) {
      if (!pastePending.has(player) || !hasPasteIngredients(player)) { event.handled = true; event.end = true; return; }
      pastePending.delete(player);
      for (const item of [waterItem(player), ASHES_ITEM_ID, POT_OF_FLOUR_ITEM_ID, REDBERRIES_ITEM_ID]) player.getInventory().deleteNumber(item, 1);
      player.getInventory().adds(SKIN_PASTE_ITEM_ID, 1);
      event.box = { items: [SKIN_PASTE_ITEM_ID] };
      return;
    }

    if (stepId === KELI_SHOWS_KEY) {
      event.box = { items: [BRONZE_KEY_ITEM_ID] };
      return;
    }

    if (stepId === KELI_TAKES_IMPRINT) {
      if (!held(player, SOFT_CLAY_ITEM_ID)) return;
      player.getInventory().deleteNumber(SOFT_CLAY_ITEM_ID, 1);
      player.getInventory().adds(KEY_PRINT_ITEM_ID, 1);
      event.box = { items: [KEY_PRINT_ITEM_ID] };
      event.end = false;
      return;
    }

    if (stepId === KELI_TIED_UP) {
      if (!tieKeli(player)) { event.handled = true; return; }
      event.box = { statement: true, holdTicks: RESCUE_FADE_TICKS };
      return;
    }

    if (stepId === JOE_TAKES_ONE_BEER) {
      if (!held(player, BEER_ITEM_ID)) {
        player.sendMessage("It seems you don't have any beer.");
        event.handled = true;
        event.end = false;
        return;
      }
      player.getInventory().deleteNumber(BEER_ITEM_ID, 1);
      if (quest.getStage(player) === STAGE_PREPARATION_COMPLETE) quest.setStage(player, STAGE_FIRST_BEER);
      player.getPacketSender().sendSoundEffect(DRINK_SOUND, 1, 0);
      event.box = { items: [BEER_ITEM_ID] };
      event.end = false;
      return;
    }

    if (stepId === JOE_TAKES_TWO_BEERS) {
      if (!held(player, BEER_ITEM_ID, 2)) return;
      player.getInventory().deleteNumber(BEER_ITEM_ID, 2);
      quest.setStage(player, STAGE_GUARD_DRUNK);
      player.getPacketSender().sendSoundEffect(DRINK_SOUND, 1, 0);
      event.box = { items: [BEER_ITEM_ID, BEER_ITEM_ID] };
      event.end = false;
      return;
    }

    if (stepId === PRINCE_ESCAPES) {
      if (quest.getStage(player) !== STAGE_KELI_TIED) return;
      if (!held(player, BRONZE_KEY_ITEM_ID) || !hasDisguise(player)) return;
      if (escaping.has(player)) { event.handled = true; return; }
      escaping.add(player);
      playRescueScene(player, () => {
        escaping.delete(player);
        if (quest.getStage(player) !== STAGE_KELI_TIED || !hasDisguise(player)) return;
        player.getInventory().deleteNumber(BLONDE_WIG_ITEM_ID, 1);
        player.getInventory().deleteNumber(PINK_SKIRT_ITEM_ID, 1);
        player.getInventory().deleteNumber(SKIN_PASTE_ITEM_ID, 1);
        quest.setStage(player, STAGE_PRINCE_SAVED);
      });
      event.box = { statement: true, holdTicks: RESCUE_FADE_TICKS };
      event.end = false;
      return;
    }

    if (stepId === HASSAN_COMPLETES) {
      if (quest.getStage(player) >= STAGE_PRINCE_SAVED && !quest.isComplete(player)) {
        quest.complete(player);
      }
      event.handled = true;
      event.end = true;
    }
  }

  // Grey wig + yellow dye -> blonde wig.
  function handleItemOnItem(event) {
    const { usedItemId, usedWithItemId } = event;
    const pairs =
      (usedItemId === YELLOW_DYE_ITEM_ID && usedWithItemId === GREY_WIG_ITEM_ID) ||
      (usedItemId === GREY_WIG_ITEM_ID && usedWithItemId === YELLOW_DYE_ITEM_ID);
    if (!pairs) return;
    const inventory = event.player.getInventory();
    if (!held(event.player, GREY_WIG_ITEM_ID) || !held(event.player, YELLOW_DYE_ITEM_ID)) return;
    inventory.deleteNumber(GREY_WIG_ITEM_ID, 1);
    inventory.deleteNumber(YELLOW_DYE_ITEM_ID, 1);
    inventory.adds(BLONDE_WIG_ITEM_ID, 1);
    event.player.sendMessage("You dye the wig blonde.");
    event.handled = true;
  }

  // Simple item-on-NPC shortcuts (mirror the reference registrations).
  function handleItemOnNpc(event) {
    const npcId = event.npcId ?? event.target?.getId?.();
    const stage = quest.getStage(event.player);
    const inventory = event.player.getInventory();

    if (OSMAN_NPC_IDS.has(npcId) && stage === STAGE_SPOKEN_TO_OSMAN) {
      const itemId = event.itemId;
      if (itemId !== KEY_PRINT_ITEM_ID && itemId !== BRONZE_BAR_ITEM_ID) return;
      if (held(event.player, KEY_PRINT_ITEM_ID) && held(event.player, BRONZE_BAR_ITEM_ID)) {
        inventory.deleteNumber(KEY_PRINT_ITEM_ID, 1);
        inventory.deleteNumber(BRONZE_BAR_ITEM_ID, 1);
        quest.setStage(event.player, STAGE_KEY_MADE);
        event.player.sendMessage("Osman takes the key imprint and the bronze bar.");
      } else {
        event.player.sendMessage("Osman needs both the key imprint and a bronze bar.");
      }
      event.handled = true;
      return;
    }

    if (AGGIE_NPC_IDS.has(npcId) && stage >= STAGE_SPOKEN_TO_OSMAN && stage < STAGE_PRINCE_SAVED) {
      if (![JUG_OF_WATER_ITEM_ID, BUCKET_OF_WATER_ITEM_ID, ASHES_ITEM_ID, POT_OF_FLOUR_ITEM_ID, REDBERRIES_ITEM_ID].includes(event.itemId)) return;
      if (!hasPasteIngredients(event.player)) {
        event.player.sendMessage("Aggie needs ash, flour, water and redberries to make skin paste.");
        event.handled = true;
        return;
      }
      inventory.deleteNumber(waterItem(event.player), 1);
      inventory.deleteNumber(ASHES_ITEM_ID, 1);
      inventory.deleteNumber(POT_OF_FLOUR_ITEM_ID, 1);
      inventory.deleteNumber(REDBERRIES_ITEM_ID, 1);
      inventory.adds(SKIN_PASTE_ITEM_ID, 1);
      event.player.sendMessage("Aggie mixes you some skin paste.");
      event.handled = true;
      return;
    }

    if (JOE_NPC_IDS.has(npcId) && event.itemId === BEER_ITEM_ID && (stage === STAGE_PREPARATION_COMPLETE || stage === STAGE_FIRST_BEER)) {
      event.handled = true;
      startTranscript(api, event.player, npcId, "Prince Ali Rescue", "executing-the-rescue-talking-to-joe");
    }
    if (LADY_KELI_NPC_IDS.has(npcId) && event.itemId === ROPE_ITEM_ID) {
      event.handled = true;
      if (stage !== STAGE_GUARD_DRUNK || !held(event.player, ROPE_ITEM_ID)) {
        StatementDialogue.send(event.player, "You cannot tie Keli up until you have all equipment and disabled the guard!");
        return;
      }
      if (tieKeli(event.player)) showRescueBox(event.player, "You overpower Keli, tie her up, and put her in a cupboard.");
    }
    if (PRINCE_ALI_NPC_IDS.has(npcId) && stage === STAGE_KELI_TIED && [BLONDE_WIG_ITEM_ID, PINK_SKIRT_ITEM_ID, SKIN_PASTE_ITEM_ID].includes(event.itemId)) {
      event.handled = true;
      startTranscript(api, event.player, npcId, "Prince Ali Rescue", "executing-the-rescue-talking-to-prince-ali");
    }
  }

  /** The scene's fades and its change; the player stands still until the screen is back. */
  function playRescueScene(player, change) {
    const movement = player.getMovementQueue();
    movement.reset().setBlockMovement(true);
    const hold = movement.getBlockMovementGeneration();
    Scenes.fade(player, true);
    later(player, RESCUE_CHANGE_TICKS, change);
    later(player, RESCUE_FADE_TICKS, () => {
      if (movement.getBlockMovementGeneration() === hold) movement.setBlockMovement(false);
      Scenes.fade(player, false);
    });
  }

  /** The scene's box outside a transcript: no continue until the fade-in, as `holdTicks` does in one. */
  function showRescueBox(player, text) {
    const manager = player.getDialogueManager();
    const held = new ActionDialogue(0, { execute: () => StatementDialogue.send(player, text, false) }, true);
    manager.startDialogues(new DialogueChainBuilder().add(held).add(new StatementDialogue(1, text)));
    later(player, RESCUE_FADE_TICKS, () => { if (manager.getCurrent?.() === held) manager.advance(); });
  }

  function tieKeli(player) {
    if (quest.getStage(player) !== STAGE_GUARD_DRUNK || !held(player, ROPE_ITEM_ID) || tying.has(player)) return false;
    tying.add(player);
    playRescueScene(player, () => {
      tying.delete(player);
      if (quest.getStage(player) !== STAGE_GUARD_DRUNK || !held(player, ROPE_ITEM_ID)) return;
      player.getInventory().deleteNumber(ROPE_ITEM_ID, 1);
      quest.setStage(player, STAGE_KELI_TIED);
    });
    return true;
  }

  const isFurnace = (definition) => String(definition?.getName?.() ?? "").toLowerCase().includes("furnace");

  /** Live: the furnace animation and sound, then the key and 2 Crafting XP a tick later; no message. */
  function createKey(player) {
    if (!held(player, KEY_PRINT_ITEM_ID) || !held(player, BRONZE_BAR_ITEM_ID)) return;
    player.performAnimation(new Animation(FURNACE_ANIMATION_ID));
    player.getPacketSender().sendSoundEffect(FURNACE_SOUND, 1, 0);
    later(player, 1, () => {
      if (!held(player, KEY_PRINT_ITEM_ID) || !held(player, BRONZE_BAR_ITEM_ID)) return;
      player.getInventory().deleteNumber(KEY_PRINT_ITEM_ID, 1);
      player.getInventory().deleteNumber(BRONZE_BAR_ITEM_ID, 1);
      player.getInventory().adds(BRONZE_KEY_ITEM_ID, 1);
      player.getSkillManager().addExperiences(Skill.CRAFTING, 2);
    });
  }

  /**
   * A key print used on a furnace asks first, then makes the key (02f343d4 t1232-1239, 011907e1 t1063-1070)
   * while it is still needed; Smelt below makes it without asking.
   */
  function makeKey(event) {
    if (event.itemId !== KEY_PRINT_ITEM_ID || !isFurnace(event.definition ?? event.object?.getDefinition?.())) return;
    const stage = quest.getStage(event.player);
    if (!held(event.player, KEY_PRINT_ITEM_ID) || stage < STAGE_SPOKEN_TO_OSMAN || stage >= STAGE_PRINCE_SAVED) return;
    event.handled = true;
    if (!held(event.player, BRONZE_BAR_ITEM_ID)) { event.player.sendMessage("You need a bronze bar to make the key."); return; }
    api.sendMultiChatboxPrompt(event.player, "Create a key using the key print?",
      "Yes", () => createKey(event.player), "No", () => {});
  }

  /**
   * "Smelt" with the key print and a bronze bar makes the key before the smelting menu, while the
   * key is still needed: once the prince is out, Smelt is the furnace's own menu again.
   */
  function makeKeyOnSmelt(event) {
    // The object packet lowercases the option ("smelt").
    if (String(event.option ?? "").toLowerCase() !== "smelt" || !isFurnace(event.definition)) return;
    const { player } = event;
    const stage = quest.getStage(player);
    if (stage < STAGE_SPOKEN_TO_OSMAN || stage >= STAGE_PRINCE_SAVED) return;
    if (!held(player, KEY_PRINT_ITEM_ID) || !held(player, BRONZE_BAR_ITEM_ID)) return;
    event.handled = true;
    createKey(player);
  }

  /**
   * The player walks through the cell gate: the step off its own side brings the open locs and the
   * gate's sound, with the key's first when it was used on the gate, and it shuts two ticks later
   * (011907e1 t1243-1247 with the key, t1279-1283 by Open; 02f343d4 t1405-1410).
   */
  function crossCellGate(event, unlocked) {
    if (event.objectId !== PRISON_GATE_ID) return;
    event.handled = true;
    const player = event.player, at = player.getLocation();
    if (at.getZ() !== 0 || !at.isWithinDistance(CELL_TILE, 2)) return;
    if (quest.getStage(player) < STAGE_KELI_TIED || !held(player, BRONZE_KEY_ITEM_ID)) { player.sendMessage("The gate is locked."); return; }
    const packet = player.getPacketSender();
    const area = player.getPrivateArea();
    const closed = new GameObject(PRISON_GATE_ID, CELL_TILE, 0, 1, area);
    const frame = new GameObject(CELL_GATE_FRAME_OPEN_ID, CELL_TILE, 0, 1, area);
    const leaf = new GameObject(CELL_GATE_LEAF_OPEN_ID, CELL_GATE_LEAF_TILE, 0, 2, area);
    const { approach, destination } = crossingFor(closed, at);
    const path = at.getX() === approach.x && at.getY() === approach.y ? [] : [[approach.x, approach.y]];
    PassThroughLoc.walk(api, player, [...path, [destination.x, destination.y]], {
      onStep: (now) => {
        if (now.getX() !== destination.x || now.getY() !== destination.y) return;
        packet.sendObject(frame).sendObject(leaf);
        if (unlocked) packet.sendSoundEffect(UNLOCK_SOUND, 1, 0);
        packet.sendSoundEffect(GATE_OPEN_SOUND, 1, 0);
        later(player, CELL_GATE_OPEN_TICKS, () => packet.sendObjectRemoval(leaf).sendObject(closed));
      },
    });
  }

  function openCell(event) {
    crossCellGate(event, false);
  }

  function useKeyOnCell(event) {
    if (event.itemId === BRONZE_KEY_ITEM_ID) crossCellGate(event, true);
  }

  /** A crossing's borrowed clipping must not survive the logout save. */
  function handleLogout({ player }) {
    PassThroughLoc.endWalk(player);
  }

  function menuWarning(event) {
    if (event.npcId === HASSAN_NPC_ID && quest.getStage(event.player) === 0 && String(event.prompt).includes("Start") && event.player.getSkillManager().getCombatLevel() < 10) {
      event.warning = "Before starting this quest, be aware that your combat level is lower than the recommended level of 10.";
    }
  }

  // The 3 November 2026 update's quest XP (Wiki: Update:Quest Month Kick Off, TFA Tweaks & More),
  // paid on completion; held back for a completion not played through (experience: false).
  const COMPLETION_XP = [[api.core.Skill.SMITHING, 500, "Smithing"], [api.core.Skill.CRAFTING, 500, "Crafting"]];
  function grantCompletionXp(player, _quest, options = {}) {
    if (options.experience === false) return;
    for (const [skill, amount] of COMPLETION_XP) player.getSkillManager().addExperiences(skill, amount);
  }

  function rewardOnCompletion(player, completed, options) {
    reward(player, completed, options);
    grantCompletionXp(player, completed, options);
  }

  quest = registerQuest(api, {
    key: "prince_ali_rescue",
    name: "Prince Ali Rescue",
    varpId: VARP_PRINCE_ALI_RESCUE,
    varpValue: (stage) => stage === STAGE_KEY_MADE || stage === STAGE_KEY_CLAIMED ? STAGE_SPOKEN_TO_OSMAN : stage,
    startedValue: STAGE_STARTED,
    completionValue: STAGE_COMPLETE,
    questPoints: 3,
    xpRewards: COMPLETION_XP.map(([skill, amount, label]) => ({ skillId: skill.getIndex(), amount, label })),
    // The scroll and its jingle as recorded (011907e1 t1419, 02f343d4 t1606).
    scrollItemId: SKIN_PASTE_ITEM_ID,
    scrollItemZoom: 400,
    scrollItemPosition: [75, 128],
    completionJingleId: 153,
    rewardItemLabel: "700 Coins",
    otherRewards: ["Free use of the", "Al Kharid Toll Gate"],
    buildJournal,
    onReward: rewardOnCompletion,
  });

  /** A quest reset (::quest, stage 0) forgets Leela's first visit, so a restart hears the plan again. */
  function handleStageChanged(event) {
    if (event?.key !== "prince_ali_rescue" || !event.player) return;
    if ((event.stage | 0) === 0) event.player.setAttribute(LEELA_MET_ATTRIBUTE, false);
  }

  api.persistAttribute(LEELA_MET_ATTRIBUTE, false);
  api.onCustomEvent("quest:stage-changed", handleStageChanged);
  api.onNpcDialogueVariant(selectVariant);
  api.onNpcDialogueCondition(answerCondition);
  api.onCustomEvent("npc-dialogue:menu", menuWarning);
  api.onCustomEvent("npc-dialogue:hook", handleStartHook);
  api.onCustomEvent("npc-dialogue:line", handleLine);
  api.onCustomEvent("npc-dialogue:action", handleAction);
  api.onItemOnItem(handleItemOnItem);
  api.onItemOnNpc(handleItemOnNpc);
  api.onItemOnObject("Key print", "Furnace", makeKey, { noted: false });
  api.onBeforeObjectInteraction(makeKeyOnSmelt);
  api.onItemOnObject(useKeyOnCell);
  api.onObjectInteraction("Prison Gate", { Open: openCell });
  api.onPlayerLogout(handleLogout);
};
