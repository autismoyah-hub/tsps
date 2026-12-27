/**
 * The penguin suit and the greeting, as the user's revision 243.1 capture (ColdWar.bin) plays them; ticks are that
 * recording's.
 *
 * Into the suit (Larry's "Penguin time!", t1345-1352): weapon and shield slots empty (a hood and gloves may stay,
 * t1206-1213) and no cape, or Larry's refusal; then peng_transmog (3306) = 1, peng_transmogrify (1015) and its seq
 * (5714) on the player while Larry casts (711), and the suit (10595) goes from the inventory into the worn cape slot.
 * Seven ticks later "You shrink and Larry puts you in the penguin suit.", the player is a penguin (npc 846), the
 * penguin emote tab (223) replaces the emotes and the magic tab closes.
 *
 * Out of it: Larry's "Tuxedo-time" in the suit, or taking the worn suit off (t3062), plays peng_detransmogrify (1016)
 * and its seq (5716) at once (Larry casts too when it is his), and three ticks later "The spell wears off as you climb
 * out of the suit, growing back to normal size.", the suit back in the inventory and the tabs back. Walking out of
 * Larry's reach away from the iceberg (t1663-1666; rsprox.com 14ba9173e24f45968c4b0b0e266bf08c t35-38): the same three
 * ticks, the player held, and the message box "The spell fades and you quickly climb out of the penguin suit." The iceberg and the outpost have no reach ("The ice magnifies this spell").
 *
 * The greeting (t1450-1480, t1709-1715, t2574-2591): once the player says "I better try and get this greeting right."
 * (or its sheep and guard lines), peng_emote_chat (3303) = 1 and peng_doing_greeting (3308) = 1. Every penguin emote
 * plays its seq; a right move counts peng_emote_check (3307) up, with the player's "*Whew...*" and "*I just need...*"
 * thoughts; a wrong one ends it: "That is not the right greeting." and the penguin's refusal. The third right move
 * clears 3308 and the penguin talks.
 */
const SUIT_REACH = 20; // ours: no capture measured it; the spell broke 28 tiles from Larry at Lumbridge (t1663)
const TRANSFORM_TICKS = 7;
const DETRANSFORM_TICKS = 3;
const GREETING_REACH = 4; // still on at 4 tiles, off at 5

module.exports = function createSuit(api, ids, state, hooks = {}) {
  const { Animation, Equipment, Flag, Graphic, Item } = api.core;
  const { NPC, ITEM, SEQ, GFX, SYNTH, IF, EMOTES } = ids;
  const { VARBIT } = require("./State.ColdWar");
  /** player -> { larry: npc|null, ready: boolean } */
  const suited = new Map();
  /** player -> { context, onRight(progress), onWrong(), onDone() } */
  const greetings = new Map();

  const LARRYS = new Set([NPC.LARRY_ZOO, NPC.LARRY_RELLEKKA, NPC.LARRY_ICEBERG, NPC.LARRY_FARM]);

  const inSuit = (player) => suited.has(player);
  const transformed = (player) => suited.get(player)?.ready === true;
  /** A penguin who is not already climbing out of the suit. */
  const settled = (player) => transformed(player) && !suited.get(player).leaving;

  /**
   * The penguin takes another of the quest's forms (an instrument played), or its own back; nothing once out of the suit.
   * `stance`: the seq the form stands in, with no turn, walk or run (t2210), until the next form or the end of the suit.
   */
  function setForm(player, npcId, stance = null) {
    if (!transformed(player)) return;
    const entry = suited.get(player);
    dropStance(player, entry);
    if (stance !== null) {
      entry.stance = { playing: [stance, -1, -1, -1, -1, -1, -1], before: player.getRenderAnimations() };
      player.setRenderAnimations(entry.stance.playing);
    }
    player.setNpcTransformationId(npcId);
    player.getUpdateFlag().flag(Flag.APPEARANCE);
  }

  /** Puts back what the player stood in before (the course's swim), unless something else has changed it since. */
  function dropStance(player, entry) {
    const stance = entry?.stance;
    if (!stance) return;
    entry.stance = null;
    if (player.getRenderAnimations() === stance.playing) player.setRenderAnimations(stance.before);
  }

  function handsFree(player) {
    const items = player.getEquipment().getItems();
    return !(items[Equipment.WEAPON_SLOT]?.getId() > 0) && !(items[Equipment.SHIELD_SLOT]?.getId() > 0);
  }
  function capeFree(player) {
    return !(player.getEquipment().getItems()[Equipment.CAPE_SLOT]?.getId() > 0);
  }
  function hasSuit(player) {
    return player.getInventory().getAmount(ITEM.SUIT) > 0 || player.getInventory().getAmount(ITEM.SUIT_WOUND) > 0;
  }

  const hasRoom = (player) => player.getInventory().getFreeSlots() > 0;

  function setCape(player, itemId) {
    player.getEquipment().setItem(Equipment.CAPE_SLOT, new Item(itemId, itemId > 0 ? 1 : 0));
    player.getEquipment().refreshItems();
    player.getUpdateFlag().flag(Flag.APPEARANCE);
  }

  function penguinTabs(player, on) {
    const sender = player.getPacketSender();
    if (on) {
      sender.sendTabInterface(88, IF.PENGUIN_EMOTES);
      sender.closeSubInterface((161 << 16) | 82);
      return;
    }
    sender.sendTabInterface(88, IF.EMOTES).sendGameframeTabSetup(IF.EMOTES);
    sender.sendTabInterface(6, player.getSpellbook().getInterfaceId());
  }

  function later(player, ticks, run) {
    api.core.TaskManager.submit(new api.core.CountdownTask(player, ticks, () => {
      if (player.isRegistered?.() === false) return;
      run();
    }));
  }

  /** "Penguin time!" once the refusals are past (the transcript's message PCdoMg). */
  function putOn(player, larry) {
    if (inSuit(player)) return;
    const itemId = player.getInventory().getAmount(ITEM.SUIT) > 0 ? ITEM.SUIT : ITEM.SUIT_WOUND;
    if (player.getInventory().getAmount(itemId) <= 0) return;
    player.getInventory().deleteNumber(itemId, 1);
    setCape(player, ITEM.SUIT);
    suited.set(player, { larry: larry ?? null, ready: false });
    state.varbit(player, VARBIT.TRANSMOG, 1);
    player.performGraphic(new Graphic(GFX.TRANSMOGRIFY));
    player.performAnimation(new Animation(SEQ.TRANSMOGRIFY));
    player.getPacketSender().sendSoundEffect(SYNTH.INTO_PENGUIN, 1, 10);
    larry?.performAnimation?.(new Animation(SEQ.LARRY_CAST));
    player.getMovementQueue().reset();
    later(player, TRANSFORM_TICKS, () => {
      const entry = suited.get(player);
      if (!entry) return;
      entry.ready = true;
      player.sendMessage("You shrink and Larry puts you in the penguin suit.");
      player.setNpcTransformationId(NPC.PLAYER_PENGUIN);
      player.getUpdateFlag().flag(Flag.APPEARANCE);
      penguinTabs(player, true);
    });
  }

  /**
   * The suit's worn item back into the inventory, the penguin gone. With no room for it, it stays worn as a plain cape
   * (ours), to be taken off once there is.
   */
  function clear(player, { keepSuit = true } = {}) {
    const entry = suited.get(player);
    dropStance(player, entry);
    suited.delete(player);
    cancelGreeting(player);
    state.varbit(player, VARBIT.TRANSMOG, 0);
    const worn = player.getEquipment().getItems()[Equipment.CAPE_SLOT]?.getId();
    const isWorn = worn === ITEM.SUIT || worn === ITEM.SUIT_WOUND;
    if (isWorn && !keepSuit) setCape(player, -1);
    else if (isWorn && hasRoom(player)) {
      setCape(player, -1);
      player.getInventory().adds(ITEM.SUIT, 1);
    }
    player.setNpcTransformationId(-1);
    player.getUpdateFlag().flag(Flag.APPEARANCE);
    if (entry?.ready) penguinTabs(player, false);
  }

  /**
   * Out of the suit. `how`: "larry" (Tuxedo-time, Talk-to), "unequip" (the worn suit taken off), "reach" (too far from
   * Larry), "silent" (Pax's anti-magic: no message, the suit taken).
   */
  function takeOff(player, how = "larry", larry = null, then) {
    if (!inSuit(player)) {
      then?.();
      return;
    }
    if (how === "silent") {
      clear(player, { keepSuit: false });
      then?.();
      return;
    }
    const entry = suited.get(player);
    if (entry.leaving) return;
    const faded = how === "reach";
    if (!faded && !hasRoom(player)) {
      player.sendMessage("You don't have enough inventory space.");
      return;
    }
    state.varbit(player, VARBIT.TRANSMOG, 0);
    player.performGraphic(new Graphic(GFX.DETRANSMOGRIFY));
    player.performAnimation(new Animation(SEQ.DETRANSMOGRIFY));
    player.getPacketSender().sendSoundEffect(SYNTH.INTO_HUMAN, 1, 10);
    if (how === "larry") (larry ?? entry.larry)?.performAnimation?.(new Animation(SEQ.LARRY_CAST));
    entry.leaving = true;
    // Out of Larry's reach live holds the player still for it (rsprox.com 14ba9173 t35-38: their walk clicks do nothing).
    const queue = player.getMovementQueue();
    if (faded) queue.reset().setBlockMovement(true);
    const held = queue.getBlockMovementGeneration();
    later(player, DETRANSFORM_TICKS, () => {
      if (faded && queue.getBlockMovementGeneration() === held) queue.setBlockMovement(false);
      if (suited.get(player) !== entry) return;
      clear(player);
      if (faded) {
        const { DialogueChainBuilder, StatementDialogue } = api.core;
        player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(
          new StatementDialogue(0, "The spell fades and you quickly climb out of the penguin suit.")
        ));
        then?.();
        return;
      }
      player.sendMessage("The spell wears off as you climb out of the suit, growing back to normal size.");
      hooks.onDetransformed?.(player, how);
      then?.();
    });
  }

  /** A logout, a death or a teleport out: the suit goes back without a scene. */
  function drop(player) {
    if (inSuit(player)) clear(player);
  }

  /** On the iceberg and in the outpost the spell has no reach (Larry's "the ice magnifies this spell", t2510). */
  function unlimited(location) {
    return NO_REACH.some(([x1, x2, y1, y2]) => location.getX() >= x1 && location.getX() <= x2
      && location.getY() >= y1 && location.getY() <= y2);
  }

  /** Larry, near enough to a player for his spell; none in his reach. */
  function larryNear(player) {
    const at = player.getLocation();
    return [...api.core.World.getNpcs()].find((npc) => npc && LARRYS.has(npc.getId()) && npc.getLocation().getZ() === at.getZ()
      && Math.max(Math.abs(npc.getLocation().getX() - at.getX()), Math.abs(npc.getLocation().getY() - at.getY())) <= SUIT_REACH) ?? null;
  }

  /**
   * A logout keeps the suit worn, so the next login is still a penguin (rsprox.com 6ea42b7d t5212 in the sheep's field, and
   * 14ba9173 t0 in the same place).
   */
  function loggedOut({ player }) {
    if (!suited.get(player)?.ready || suited.get(player).leaving) return drop(player);
    dropStance(player, suited.get(player));
    suited.delete(player);
    cancelGreeting(player);
  }

  function loggedIn({ player }) {
    const worn = player.getEquipment().getItems()[Equipment.CAPE_SLOT]?.getId();
    if (worn !== ITEM.SUIT && worn !== ITEM.SUIT_WOUND) return;
    // Where the spell doesn't hold it comes back into the inventory.
    const larry = larryNear(player);
    if (!larry && !unlimited(player.getLocation())) return clear(player);
    suited.set(player, { larry, ready: true });
    state.varbit(player, VARBIT.TRANSMOG, 1);
    player.setNpcTransformationId(NPC.PLAYER_PENGUIN);
    player.getUpdateFlag().flag(Flag.APPEARANCE);
    // After the login's own side tabs.
    later(player, 1, () => { if (suited.get(player)?.ready) penguinTabs(player, true); });
  }

  // ---------------------------------------------------------------------- the greeting

  /**
   * Starts listening to the emote tab. `handlers`: { onRight(progress), onWrong(), onDone() }; `npc`: whom it is for. It is off
   * once they are more than GREETING_REACH tiles apart (rsprox.com 6ea42b7d t5186-5191, 93016b8b t1490-1495).
   */
  function beginGreeting(player, npc, handlers) {
    state.ensureGreeting(player);
    const greeting = { ...handlers, progress: 0 };
    const from = player.getLocation().clone(), serial = player.getTeleportSerial();
    greetings.set(player, greeting);
    const task = new api.core.Task(1, greeting, false);
    task.execute = () => {
      if (greetings.get(player) !== greeting) return task.stop();
      const at = player.getLocation(), to = npc?.isRegistered?.() ? npc.getLocation() : from;
      if (player.isRegistered() !== false && player.getTeleportSerial() === serial && at.getZ() === to.getZ()
        && Math.max(Math.abs(at.getX() - to.getX()), Math.abs(at.getY() - to.getY())) <= GREETING_REACH) return;
      cancelGreeting(player);
      task.stop();
    };
    api.core.TaskManager.submit(task);
    // Kept from the first greeting on (300c2e36 t1623, 6ea42b7d t4931): State.ColdWar.js sends it at a login.
    state.varbit(player, VARBIT.EMOTE_CHAT, 1);
    state.varbit(player, VARBIT.DOING_GREETING, 1);
    state.varbit(player, VARBIT.EMOTE_CHECK, 0);
  }

  function cancelGreeting(player) {
    if (!greetings.has(player)) return;
    greetings.delete(player);
    state.varbit(player, VARBIT.DOING_GREETING, 0);
    state.varbit(player, VARBIT.EMOTE_CHECK, 0);
  }

  /** A penguin emote button (223:1-8). */
  function emote(event) {
    const { player } = event;
    const child = (event.childId ?? event.buttonId) & 0xffff;
    const move = EMOTES[child];
    if (!move || !transformed(player)) return false;
    if (hooks.isPlaying?.(player)) return true;
    player.performAnimation(new Animation(move.seq));
    const greeting = greetings.get(player);
    if (!greeting) return true;
    const expected = state.greeting(player);
    if (!expected || expected[greeting.progress] !== child) {
      cancelGreeting(player);
      player.sendMessage("That is not the right greeting.");
      greeting.onWrong?.();
      return true;
    }
    greeting.progress += 1;
    if (greeting.progress >= 3) {
      cancelGreeting(player);
      greeting.onDone?.();
      return true;
    }
    state.varbit(player, VARBIT.EMOTE_CHECK, greeting.progress);
    greeting.onRight?.(greeting.progress);
    return true;
  }

  // ---------------------------------------------------------------------- reach

  const NO_REACH = [
    [2600, 2700, 3960, 4100], // the iceberg and the agility course
    [2600, 2700, 10360, 10440], // the outpost
  ];

  function moved(player) {
    const entry = suited.get(player);
    if (!entry?.ready || entry.leaving) return;
    // A scene's copy of the outpost (the bards, Pax) lies far off the map: no reach check there.
    if (hooks.inScene?.(player)) return;
    const at = player.getLocation();
    if (NO_REACH.some(([x1, x2, y1, y2]) => at.getX() >= x1 && at.getX() <= x2 && at.getY() >= y1 && at.getY() <= y2)) return;
    const larry = entry.larry?.isRegistered?.() !== false ? entry.larry : null;
    const anchor = larry?.getLocation?.();
    if (anchor && anchor.getZ() === at.getZ()
      && Math.max(Math.abs(anchor.getX() - at.getX()), Math.abs(anchor.getY() - at.getY())) <= SUIT_REACH) return;
    takeOff(player, "reach");
  }

  /** The worn suit taken off by hand comes out as Larry's spell would (t3062), and inside the outpost the KGP see. */
  function unequip(event) {
    const { player, item } = event;
    const id = item?.getId?.();
    if (id !== ITEM.SUIT && id !== ITEM.SUIT_WOUND || !inSuit(player)) return;
    event.allow = false;
    takeOff(player, "unequip");
  }

  /**
   * Nothing in the hands in the suit (recording 1858, tick 15815), and no cape over it (ours: the suit is worn in that
   * slot).
   */
  function equip(event) {
    const { player, slot } = event;
    if (!inSuit(player)) return;
    if (slot === Equipment.WEAPON_SLOT || slot === Equipment.SHIELD_SLOT) {
      player.sendMessage("You can't hold anything in your hands in the penguin suit.");
    } else if (slot === Equipment.CAPE_SLOT) {
      player.sendMessage("You can't wear a cape over the penguin suit."); // ours
    } else return;
    event.allow = false;
  }

  const emoteButtons = [1, 2, 3, 4, 5, 6, 7, 8].map((child) => (IF.PENGUIN_EMOTES << 16) | child);

  function register() {
    api.onInterfaceActionButton(emoteButtons, emote);
    api.onCanUnequip(unequip);
    api.onPlayerLocationChange(({ player }) => moved(player));
    api.onPlayerLogout(loggedOut);
    api.onPlayerDeath(({ player }) => drop(player));
    api.onCanAttack((event) => {
      const attacker = event.attacker;
      if (!attacker?.isPlayer?.() || !inSuit(attacker)) return;
      event.allow = false;
      event.message = "You cannot attack while in the penguin suit.";
    });
    api.onPlayerLogin(loggedIn);
  }

  return {
    inSuit, transformed, settled, setForm, handsFree, capeFree, hasSuit, putOn, takeOff, drop, beginGreeting, cancelGreeting,
    greetingActive: (player) => greetings.has(player), register, emote, equip, moved,
  };
};
