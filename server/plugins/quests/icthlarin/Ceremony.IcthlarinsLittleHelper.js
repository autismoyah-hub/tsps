/**
 * Icthlarin's Little Helper: the ceremony, from its supplies to the end (stages 15-26), as the capture plays it
 * (local 1002310; docs/quests/ictlharins-little-helper).
 *
 * - Supplies (the salt from the Wiki, not captured: the account brought a bag of salt; the sap as rec 1002310
 *   t192-t203 cuts it): a bucket filled at
 *   the salt lake (Water 6605, "Collect"), dried on the suntrap (6606, "Use"); sap from a knife on a sap
 *   tree with a bucket (items/BucketOfSap.plugin.js); linen from Raetul (Talk).
 * - The ceremony: its priests and High Priest stand in the eastern room from stage 16 (t2515). Opening its door
 *   at stage 19 (t3111) is the cutscene: the Wanderer teleports in, turns into Amascut and possesses a priest
 *   (stage 22, t3148). Killing him (stage 23, t3219) leaves the jar's potion (Wiki). The High Priest's
 *   thanks takes the holy symbol (stage 24, t3281).
 * - Leaving the room at 24 (t3298) is the last flashback: Icthlarin frees the player at the ladder (stage 25,
 *   t3325), back outside the pyramid. The town High Priest's trinket completes the quest (t3378).
 */
function createCeremony(api, state, common, { STAGE, VARBIT, JARS, pyramid, passage, getQuest }) {
  const { Location, Item, NpcIdentifiers, ItemOnGroundManager, Graphic } = api.core;
  const { CAMERA_RATES, holdSceneClicks } = require("../QuestScenes");
  const Scenes = pyramid.Scenes;
  const hold = require("./CeremonyHold.IcthlarinsLittleHelper").createCeremonyHold(api, Scenes);

  const NPC = Object.freeze({
    HIGH_PRIEST: 11649, // ics_little_hipriest_ceremony (multi: 11602 noop, 11603 op)
    PRIEST: 11606, // ics_little_priest_ceremony
    WANDERER: 11590, // ics_little_redheadlady_ceremony
    DEVOURER: 11591, // ics_little_devourer_ceremony
    POSSESSING: 11608, // ics_little_priest_ceremony_possessed
    POSSESSED: 4210, // ics_little_possessedpriest
    ICTHLARIN: 4199, // ics_little_ic
  });
  /** The ceremony's places (t2515, t3076). The priest at (3303, 9195) is the one possessed (t3136). */
  const CEREMONY_ACTORS = [
    { id: NPC.HIGH_PRIEST, tile: [3308, 9195], face: [3307, 9195], role: "highPriest" },
    { id: NPC.PRIEST, tile: [3307, 9193], face: [3307, 9194] },
    { id: NPC.PRIEST, tile: [3304, 9193], face: [3304, 9194] },
    { id: NPC.PRIEST, tile: [3303, 9195], face: [3304, 9195], role: "victim" },
  ];
  const WANDERER_TILE = [3308, 9197]; // t3120
  const PLAYER_TILE = [3306, 9197]; // where the walk in ends (rsprox.com 594ee603 t2177)
  const VICTIM_TILE = [3303, 9195];
  const ICTHLARIN_TILE = [3274, 9171]; // t3307
  const LAST_FLASHBACK_AT = [3282, 9171, 0]; // t3307
  const WATER = 6605; // icthalarins_waters_edge
  const SUNTRAP = 6606; // icthalarins_suntrap_centre

  const roles = new WeakMap();
  const stage = (player) => state.stage(player);

  // ---------------------------------------------------------------------------
  // Supplies
  // ---------------------------------------------------------------------------

  /** Wiki (Bucket of saltwater): a bucket filled from the lake, 1 tick. Ours: no message (none recorded). */
  function collectWater(event) {
    const { player } = event;
    if (stage(player) !== STAGE.PREPARATIONS) return false;
    if (!common.held(player, common.ITEM.BUCKET)) return false;
    common.replaceInSlot(player, common.ITEM.BUCKET, common.ITEM.BUCKET_OF_SALTWATER);
    return true;
  }

  // Only the original item use expires. Leave movement and other object routes alone.
  const routes = new WeakMap();
  function bucketRoute({ objectId, itemId, action }) {
    if (action && ((objectId === WATER && itemId === common.ITEM.BUCKET)
      || (objectId === SUNTRAP && itemId === common.ITEM.BUCKET_OF_SALTWATER))) {
      routes.set(action, passage.shutdownGeneration());
    }
  }
  api.onObjectRoute(bucketRoute);

  /** The item-on-object packet keeps the original item even when a walk precedes the use. */
  function bucketOnWater({ player, itemId, item, action }) {
    if (routes.get(action) !== passage.shutdownGeneration()) return false;
    if (itemId !== common.ITEM.BUCKET || stage(player) !== STAGE.PREPARATIONS) return false;
    if (item?.getId() !== itemId || item.getAmount() !== 1) return false;
    const inv = player.getInventory(), slot = inv.getItems().indexOf(item);
    if (slot < 0) return false;
    inv.set(slot, new Item(common.ITEM.BUCKET_OF_SALTWATER, 1));
    inv.refreshItems();
    return true;
  }

  const pours = new WeakMap();
  // Live's wording for a full pack here is not recorded. This is the line other quests use.
  const NO_ROOM = "You don't have enough inventory space.";
  const SUNTRAP_TALK = "ceremony-preparations-aiding-the-embalmer-using-the-suntrap";

  /** The bucket chosen here is the one poured, wherever in the pack it is dragged meanwhile. */
  function useSuntrap({ player, item }) {
    const inv = player.getInventory(), id = common.ITEM.BUCKET_OF_SALTWATER;
    const bucket = item ?? inv.getItems()[common.slotOf(player, id)];
    pours.delete(player);
    if (stage(player) < STAGE.STARTED) return false;
    if (!bucket) return passage.play(player, NpcIdentifiers.EMBALMER, SUNTRAP_TALK);
    const initial = stage(player);
    const ready = () => stage(player) === initial && inv.getItems().includes(bucket)
      && bucket.getId() === id && bucket.getAmount() === 1;
    if (!ready()) return false;
    if (!common.freeSlots(player)) {
      player.sendMessage(NO_ROOM);
      return true;
    }
    if (!passage.play(player, NpcIdentifiers.EMBALMER, SUNTRAP_TALK, null, ready)) return false;
    pours.set(player, { bucket, ready });
    return true;
  }

  function saltwaterOnSuntrap(event) {
    if (event.itemId !== common.ITEM.BUCKET_OF_SALTWATER) return false;
    if (routes.get(event.action) !== passage.shutdownGeneration()) return false;
    return useSuntrap(event);
  }

  /** Continue may come after the last space filled. Never discard the water or drop the salt. */
  function makeSalt(player) {
    const pour = pours.get(player);
    pours.delete(player);
    if (!pour?.ready()) return;
    const inv = player.getInventory();
    const free = inv.getItems().findIndex(entry => !entry || entry.getId() === -1);
    if (free < 0) {
      player.sendMessage(NO_ROOM);
      return;
    }
    inv.set(free, new Item(common.ITEM.PILE_OF_SALT, 1));
    inv.set(inv.getItems().indexOf(pour.bucket), new Item(common.ITEM.BUCKET, 1));
    inv.refreshItems();
    state.set(player, VARBIT.SALT_FROM_SUNTRAP, 1);
  }

  /** Empty on the quest's buckets: the bucket back (items' cache option). */
  function emptyBucket(event) {
    const { player, item, itemId, option, slot } = event;
    if (option !== "Empty") return false;
    if (itemId !== common.ITEM.BUCKET_OF_SAP && itemId !== common.ITEM.BUCKET_OF_SALTWATER) return false;
    const inventory = player.getInventory();
    if (inventory.getItems()[slot] !== item || item?.getId() !== itemId) return false;
    inventory.set(slot, new Item(common.ITEM.BUCKET, 1));
    inventory.refreshItems();
    return true;
  }

  // ---------------------------------------------------------------------------
  // The ceremony in the eastern room
  // ---------------------------------------------------------------------------

  /** Pyramid's visit setup: the ceremony's NPCs, from the holy symbol to the priest's thanks. */
  function ceremonySetup(scene, visit) {
    const player = scene.owner;
    const s = stage(player);
    const present = s === STAGE.CEREMONY_BEGUN || (s >= STAGE.WARN_CEREMONY && s <= STAGE.ICTHLARIN_NEXT);
    if (!present) return;
    const cast = {};
    for (const actor of CEREMONY_ACTORS) {
      const npc = Scenes.actor(scene, actor.id, [...actor.tile, 0], actor.face);
      if (npc && actor.role) cast[actor.role] = npc;
    }
    if (s >= STAGE.POSSESSED && s < STAGE.PRIEST_DEAD && cast.victim) {
      // A fight left by a logout is fought again (Wiki: leave and re-enter for a full-health priest).
      Scenes.removeActor(scene, cast.victim);
      cast.victim = Scenes.actor(scene, NPC.POSSESSED, [3303, 9195, 0], [3304, 9195]);
      if (cast.victim) cast.victim.__icthlarinOwner = player;
    }
    if (s >= STAGE.PRIEST_DEAD && cast.victim) Scenes.removeActor(scene, cast.victim);
    roles.set(player, cast);
    visit.ceremony = cast;
  }

  /** The eastern door at 19 (the cutscene) and 24 (the last flashback). */
  /** A scene a logout broke can start again (Pyramid puts the stage back to 19). */
  function sceneLeft({ player }) { hold.release(player, { left: true }); inLastFlashback.delete(player); }

  function eastDoor(request) {
    const { player } = request;
    if (pyramid.inFlashback(player)) return;
    if (request.stage === STAGE.WARN_CEREMONY) {
      // Through the door (t2174: its opens/closes and scrape), then the scene in the room two ticks on (t2176).
      // A second click before it begins would walk the player out again.
      request.handled = true;
      if (!pyramid.startPending(player, 0)) return;
      pyramid.stepThrough(player, request.object, pyramid.EAST_DOOR);
      pyramid.steps(player)(2, () => ceremonyScene(player));
    } else if (request.stage === STAGE.CEREMONY || request.stage === STAGE.DEVOURER) {
      // A second click while the scene plays does nothing; a scene a logout broke starts again.
      request.handled = true;
      if (!hold.has(player)) ceremonyScene(player);
    } else if (request.stage === STAGE.ICTHLARIN_NEXT) {
      request.handled = true;
      lastFlashback(player);
    }
  }

  /**
   * The cutscene (rsprox.com 594ee603 t2176-2229): cinematic on, the camera on the room, the walk in from the door a
   * tile a tick whatever the run setting, and two ticks on the variant's lines at the player's pace.
   */
  function ceremonyScene(player) {
    // Only in the room's copy: a player who left in the door's wait (a teleport, a respawn) gets no scene.
    if (!pyramid.inPyramid(player)) return;
    state.setStage(player, STAGE.CEREMONY);
    state.setStage(player, STAGE.DEVOURER);
    hold.take(player);
    pyramid.eastDoorLoc(player, pyramid.LOC.EAST_DOOR_SHUT);
    walkIn(player);
    pyramid.steps(player)(1, () => walkIn(player));
    pyramid.steps(player)(2, () => common.play(player, NPC.HIGH_PRIEST, "the-devourer-revealed-opening-the-door-to-the-eastern-chamber"));
  }

  /** A tile further in from the door, up to where the player stands through the scene (t2176, t2177). */
  function walkIn(player) {
    const here = Scenes.toSource(player);
    if (here.getX() === PLAYER_TILE[0] && here.getY() > PLAYER_TILE[1]) player.getMovementQueue().stepWhileHeld(0, -1);
  }

  /** An empty box for a tick, then the next line (t2191, t2223). */
  function blankTick(player, event) {
    if (!hold.has(player)) return;
    event.wait = (resume) => {
      hold.pause(player);
      pyramid.steps(player)(1, resume);
    };
  }

  function wandererArrives(player) {
    const scene = Scenes.get(player);
    const cast = roles.get(player);
    if (!scene || !cast) return;
    cast.wanderer = Scenes.actor(scene, NPC.WANDERER, [...WANDERER_TILE, 0], [3306, 9195]);
    cast.wanderer?.performGraphic?.(new Graphic(common.SPOTANIM.abyssal_demon_teleport));
    common.sfx(player, "quick_teleport");
  }

  /** Lines that move the scene (t2201 Amascut, t2213 the priest, t2224 she leaves), and who turns to whom on them. */
  const SCENE_LINES = {
    "Ah there you are. Do you have the holy symbol?": (player, cast) => faces(cast.highPriest, PLAYER_TILE),
    "What the...": (player, cast) => faces(cast.highPriest, WANDERER_TILE),
    "You have done well, adventurer. All my brother's dogs in one place, with no one around to save them.": (player, cast) => {
      faces(player, WANDERER_TILE);
      faces(cast.wanderer, PLAYER_TILE);
    },
    "Adventurer, kill these pathetic priests.": (player, cast) => cast.wanderer?.setNpcTransformationId(NPC.DEVOURER),
    "You! Priest of the dog lord. You are now mine. Kill your brethren!": (player, cast) => {
      cast.victim?.setNpcTransformationId(NPC.POSSESSING);
      faces(cast.victim, WANDERER_TILE);
      faces(cast.wanderer, VICTIM_TILE);
    },
    "Protect us, adventurer! We must complete the ceremony!": (player, cast) => {
      faces(cast.highPriest, [3305, 9195]);
      if (cast.wanderer) Scenes.removeActor(Scenes.get(player), cast.wanderer);
      cast.wanderer = null;
    },
  };

  function faces(mobile, tile) { if (mobile) Scenes.face(mobile, tile); }

  function sceneLine(request) {
    const cast = roles.get(request.player);
    const effect = SCENE_LINES[String(request.text ?? "")];
    if (!cast || !effect || stage(request.player) !== STAGE.DEVOURER) return;
    const before = request.before;
    request.before = () => { before?.(); effect(request.player, cast); };
  }

  /** "The Devourer teleports away" (t3144: 409 and quick_teleport, both 20 cycles late). */
  function devourerLeaves(player) {
    const cast = roles.get(player);
    cast?.wanderer?.performGraphic?.(new Graphic(common.SPOTANIM.abyssal_demon_teleport, 20));
    common.sfx(player, "quick_teleport", 20);
  }

  /** The cutscene's end: stage 22 and the possessed priest (t2228), everything back a tick on (t2229), then his attack (t2230). */
  function sceneEnds(player) {
    if (stage(player) !== STAGE.DEVOURER) return;
    state.setStage(player, STAGE.POSSESSED);
    const scene = Scenes.get(player);
    const cast = roles.get(player);
    if (scene && cast?.victim) {
      Scenes.removeActor(scene, cast.victim);
      cast.victim = Scenes.actor(scene, NPC.POSSESSED, [...VICTIM_TILE, 0], WANDERER_TILE);
      if (cast.victim) cast.victim.__icthlarinOwner = player;
    }
    if (hold.has(player)) hold.blank(player);
    const later = pyramid.steps(player), priest = cast?.victim;
    later(1, () => {
      hold.release(player);
      pyramid.eastDoorLoc(player, pyramid.LOC.EAST_DOOR_ESCAPE);
    });
    later(2, () => { if (priest?.isRegistered?.()) priest.getCombat?.().attack?.(player); });
  }

  /** The way out is an ordinary door again as the priest falls (t2261, two ticks before stage 23). */
  function priestFalls({ npc }) {
    const player = npc?.__icthlarinOwner;
    if (player && npc.getId() === NPC.POSSESSED && pyramid.inPyramid(player)) pyramid.eastDoorLoc(player, pyramid.LOC.EAST_DOOR);
  }

  /** The possessed priest's death (t3217): stage 23 and the jar's potion (Wiki, Possessed Priest). */
  function priestDied(event) {
    const npc = event.npc;
    const player = npc?.__icthlarinOwner;
    if (!player || npc.getId() !== NPC.POSSESSED) return;
    if (stage(player) !== STAGE.POSSESSED) return;
    state.setStage(player, STAGE.PRIEST_DEAD);
    const cast = roles.get(player);
    if (cast) cast.victim = null;
  }

  /**
   * The possessed priest's table lists four potions, each "Always" if its apparition was fought (Wiki, Possessed
   * Priest): only the jar's stays (the capture's Apmeken jar: the attack potion(4), t3223).
   */
  const JAR_POTIONS = new Set(JARS.filter(Boolean).map((jar) => jar.potion));
  function priestDrops({ player, npc, npcId, drops }) {
    if (npcId !== NPC.POSSESSED || !Array.isArray(drops)) return;
    const owner = npc?.__icthlarinOwner ?? player;
    const keep = state.jar(owner)?.potion;
    for (let i = drops.length - 1; i >= 0; i--) {
      const id = drops[i]?.itemId ?? drops[i]?.id;
      if (JAR_POTIONS.has(id) && id !== keep) drops.splice(i, 1);
    }
  }

  // ---------------------------------------------------------------------------
  // The last flashback (t3298-t3333)
  // ---------------------------------------------------------------------------

  /** Only the scenes' own lines end them (both hold the player), so no other click closes one. */
  const inLastFlashback = new WeakSet();
  holdSceneClicks(api, (player) => hold.has(player) || inLastFlashback.has(player));

  function lastFlashback(player) {
    if (!pyramid.startPending(player, 3)) return;
    inLastFlashback.add(player);
    const later = pyramid.steps(player);
    common.mesbox(player, "All of a sudden, a final sense of deja-vu sweeps over you...");
    later(3, () => {
      common.release(player);
      common.sfx(player, "hypnotise");
      common.fade(player, common.FADE.TO_BLACK);
      later(2, () => {
        Scenes.controls(player, true, true);
        Scenes.hideTabs(player);
        pyramid.build(player, LAST_FLASHBACK_AT, {
          flashback: true,
          setup: (scene) => { roles.set(player, { icthlarin: Scenes.actor(scene, NPC.ICTHLARIN, [...ICTHLARIN_TILE, 0], [3274, 9172]) }); },
        });
        later(1, () => Scenes.camera(player, [3286, 9169, 510], [3277, 9171, 110], CAMERA_RATES));
        later(2, () => common.fade(player, common.FADE.TO_PAST));
        later(5, () => common.play(player, NPC.ICTHLARIN, "the-devourer-revealed-flashback-4-leaving-the-ceremonial-room",
          (steps) => steps.filter((step) => step.id !== "9NX8C8")));
      });
    });
  }

  /** "The flashback ends" (t3325): stage 25, out to the door, the last line. */
  function lastFlashbackEnds(player, event) {
    if (stage(player) !== STAGE.ICTHLARIN_NEXT) return void inLastFlashback.delete(player);
    state.setStage(player, STAGE.FINISH);
    common.sfx(player, "hypnotise");
    common.fade(player, common.FADE.FROM_PAST);
    if (event) {
      // The last line waits for the town (t3327 -> t3331).
      event.pauseTicks = 4;
    }
    common.later(player, 2, () => {
      state.set(player, VARBIT.FLASHBACK, 0);
      pyramid.toTown(player);
      inLastFlashback.delete(player);
      Scenes.controls(player, false);
      Scenes.restoreTabs(player);
      player.getPacketSender().sendCameraReset();
      common.later(player, 2, () => common.fade(player, common.FADE.FROM_BLACK, { close: 7 }));
    });
  }

  // ---------------------------------------------------------------------------
  // Completion (t3378)
  // ---------------------------------------------------------------------------

  /** The High Priest's trinket: the amulet, the quest's rewards and scroll, the quest-only items gone. */
  function finish(player) {
    clearQuestItems(player);
    getQuest().complete(player);
  }

  /**
   * The quest's own items go with it (a save from before this cleanup loses them at its next login). Buckets of sap, piles
   * of salt and linen are ordinary, tradeable items (Wiki), and The Eyes of Glouphrie needs sap: those are the player's.
   */
  function clearQuestItems(player) {
    for (const jar of JARS) if (jar) removeAll(player, jar.item);
    for (const id of [common.ITEM.TOKEN, common.ITEM.HOLY_SYMBOL, common.ITEM.UNHOLY_SYMBOL, common.ITEM.BUCKET_OF_SALTWATER]) {
      removeAll(player, id);
    }
  }

  function removeAll(player, itemId) {
    const amount = player.getInventory().getAmount(itemId);
    if (amount > 0) player.getInventory().deleteNumber(itemId, amount);
  }

  function handleAction(event) {
    const { player, stepId } = event;
    switch (stepId) {
      case "v-TFI2": event.handled = true; makeSalt(player); return;
      case "juxFZi": event.handled = true; wandererArrives(player); blankTick(player, event); return;
      case "KGKUnx": event.handled = true; devourerLeaves(player); blankTick(player, event); return;
      case "zMjQK_": event.handled = true; sceneEnds(player); return;
      case "UAAgOr": event.handled = true; lastFlashbackEnds(player, event); return;
      default:
    }
  }

  return {
    collectWater, bucketOnWater, useSuntrap, saltwaterOnSuntrap, sceneLeft, emptyBucket, ceremonySetup, eastDoor, sceneLine,
    priestDied, priestFalls, priestDrops, finish, clearQuestItems, handleAction, WATER, SUNTRAP, NPC,
  };
}

module.exports = { createCeremony };
