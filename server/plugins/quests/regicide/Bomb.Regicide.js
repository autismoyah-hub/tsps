/**
 * Regicide: the barrel bomb's ingredients, as the user's capture "Regicide" (rev 243.1) makes them.
 *
 * - Coal tar (3975) with an empty barrel held: busy, human_pickupfloor, the barrel gone and a barrel of
 *   coal tar in the first free slot, objectbox "You fill the barrel with coal tar." (t2091, t2095).
 * - Sulphur (3962-3964): the sulphur and its objectbox as the click is answered, one per accepted action
 *   (rsprox.net 2968 t2009-t2134, four inputs for one award at t2131).
 * - Limestone on any furnace, Tyras Camp's "Small furnace" (3994) included (Wiki: Furnace, Locations): "You put the limestone in the furnace.", human_furnace and furnace; three
 *   ticks later "You retrieve a block of quicklime.", human_furnace again, sizzle and the quicklime in the
 *   limestone's slot (t2409-t2412).
 * - The pestle and mortar on quicklime with a pot held: the spam line, human_herbing_grind and grind, the
 *   pot of quicklime where the quicklime was (t2458). On sulphur: "You grind the sulphur to dust." for each
 *   sulphur held, every two ticks (t2466, t2468).
 * - Mixing: quicklime dust into naphtha (t2818), then sulphur dust to seal it (t2822), each result in the
 *   first free slot (rsprox.com 8085 t3916, t3922); the cloth for its fuse (t3217).
 * - The Big Book of Bangs: Read sets regicide_read_book, plays human_readbook and opens the indexed book
 *   (680) as captured (t2248-t2256, data/book.json); its page turns are the runtime's.
 *
 * Wiki: quicklime without gloves (data/gloves.json, Quicklime) hurts for 8; the pestle on quicklime without a
 * pot says its second line and spills the dust (Pot of quicklime) for a little non-lethal damage; sulphur dust
 * first, then quicklime (Naphtha mix).
 *
 * Ours (no capture, no Wiki): the tar's refusal without a barrel and the furnace's before the book; the
 * spill's damage (1) and its timing; the gloveless 8 lands with the quicklime, without a message; quicklime
 * is ground one at a time, as each pot allows.
 */
const { openIndexedBook } = require("../QuestRuntime");
const { STAGE, ITEM, LOC, SEQ, SOUND } = require("./Common.Regicide");
const { staying } = require("../../world/Landing");
const BOOK = require("./data/book.json");
const GLOVES = new Set(require("./data/gloves.json").names.map((name) => name.toLowerCase()));

/** Index entry -> spread (t2248's contents). */
const SPREAD_OF = Object.freeze({ Introduction: 0, Quicklime: 1, Sulphur: 1, Naphtha: 2, Preparation: 2 });
const HANDS_SLOT = 9;
const GLOVELESS_DAMAGE = 8;
const SPILL_DAMAGE = 1;

// A single step beside the work is allowed. Once out of reach, returning cannot resume it.
function atWork(player) {
  const origin = player.getLocation().clone(), present = staying(player);
  let active = true;
  return () => {
    const at = player.getLocation();
    active = active && present() && at.getZ() === origin.getZ()
      && Math.abs(at.getX() - origin.getX()) <= 1 && Math.abs(at.getY() - origin.getY()) <= 1;
    return active;
  };
}

function spam(ctx, player, text) {
  const { ChatType } = ctx.api.core;
  return player.getPacketSender().sendTypedMessage(ChatType.SPAM, text);
}

// ---- the swamp and the shore ---------------------------------------------------------------
function fillBarrel(ctx, player, slot = ctx.common.slotOf(player, ITEM.BARREL)) {
  const { common } = ctx;
  if (slot < 0) return common.message(player, "I need something to hold the coal tar.");
  common.busy(player, true);
  common.anim(player, SEQ.PICKUP);
  common.takeFrom(player, slot, ITEM.BARREL);
  common.give(player, ITEM.BARREL_TAR);
  common.itemBox(player, ITEM.BARREL_TAR, "You fill the barrel with coal tar.");
  common.later(player, 2, () => common.busy(player, false));
}

function breakSulphur(ctx, player) {
  const { common } = ctx;
  if (common.freeSlots(player) < 1) return common.message(player, "You don't have enough inventory space.");
  common.give(player, ITEM.SULPHUR);
  common.itemBox(player, ITEM.SULPHUR, "You break off a piece of the formation.");
}

// ---- the furnace ----------------------------------------------------------------------------
function gloved(ctx, player) {
  const { ItemDefinition } = ctx.api.core;
  const id = player.getEquipment?.()?.getItems?.()?.[HANDS_SLOT]?.getId?.() ?? -1;
  if (id < 0) return false;
  const name = String(ItemDefinition.forId(id)?.getName?.() ?? "").toLowerCase();
  return GLOVES.has(name);
}

function burnLimestone(ctx, player, stone) {
  const { common } = ctx;
  if (common.stage(player) < STAGE.BOOK) return common.message(player, "I see no reason to put this in the furnace.");
  common.message(player, "You put the limestone in the furnace.");
  common.anim(player, SEQ.FURNACE);
  common.sound(player, SOUND.furnace);
  const here = atWork(player);
  let release;
  common.later(player, 1, () => { if (here()) release = common.holdBusy(player, here); });
  common.later(player, 3, () => {
    release?.();
    if (!here() || !stone.valid() || !common.replaceInSlot(player, ITEM.LIMESTONE, ITEM.QUICKLIME, stone.slot)) return;
    common.message(player, "You retrieve a block of quicklime.");
    common.anim(player, SEQ.FURNACE);
    common.sound(player, SOUND.sizzle);
    if (!gloved(ctx, player)) common.hurt(player, GLOVELESS_DAMAGE);
  });
}

// ---- grinding -------------------------------------------------------------------------------
function grindQuicklime(ctx, player, slot) {
  const { common, api } = ctx;
  if (!common.has(player, ITEM.POT)) {
    spam(ctx, player, "You grind the quicklime to dust and store it in a pot.");
    common.message(player, "You burn yourself on the caustic dust before spilling it on the ground. Maybe you need something to store it in.");
    common.anim(player, SEQ.GRIND);
    common.takeFrom(player, slot, ITEM.QUICKLIME);
    const hp = player.getHitpoints?.() ?? player.getSkillManager?.().getCurrentLevel?.(api.core.Skill.HITPOINTS) ?? 10;
    if (hp > SPILL_DAMAGE) common.hurt(player, SPILL_DAMAGE);
    return;
  }
  common.replaceInSlot(player, ITEM.QUICKLIME, ITEM.QUICKLIME_DUST, slot);
  common.take(player, ITEM.POT);
  spam(ctx, player, "You grind the quicklime to dust and store it in a pot.");
  common.anim(player, SEQ.GRIND);
  common.sound(player, SOUND.grind);
}

/** One sulphur every two ticks while any is held (t2466, t2468), the one the pestle was used on first. */
function grindSulphur(ctx, player, first) {
  const { grinding, common } = ctx;
  if (grinding.has(player)) return;
  grinding.add(player);
  const here = atWork(player);
  const step = (slot) => {
    if (!common.inSlot(player, slot, ITEM.SULPHUR) || !common.has(player, ITEM.PESTLE) || !here() || !grinding.has(player)) {
      grinding.delete(player);
      return;
    }
    common.takeFrom(player, slot, ITEM.SULPHUR);
    common.give(player, ITEM.SULPHUR_DUST);
    spam(ctx, player, "You grind the sulphur to dust.");
    common.anim(player, SEQ.GRIND);
    common.sound(player, SOUND.grind);
    common.later(player, 2, () => step(common.slotOf(player, ITEM.SULPHUR)));
  };
  const piece = common.offer(player, ITEM.SULPHUR, first);
  common.later(player, 1, () => piece?.valid() ? step(first) : stopGrinding(ctx, player));
}

function stopGrinding(ctx, player) {
  const { grinding } = ctx;
  grinding.delete(player);
}

// ---- mixing ---------------------------------------------------------------------------------
/** [ingredient, barrel, result, lines]: both go, the pot with the quicklime, and the result takes the first free
 *  slot (rsprox.com 8085 t3916: from 8 and 11 to 5; t3922: from 5 and 9 to 5). */
const SEAL = ["Now you just need to make a fuse for it."];
const MIXES = [
  [ITEM.QUICKLIME_DUST, ITEM.BARREL_NAPHTHA, ITEM.MIX_QUICKLIME, ["You mix the quicklime dust into the naphtha."]],
  [ITEM.SULPHUR_DUST, ITEM.BARREL_NAPHTHA, ITEM.MIX_SULPHUR, ["You mix the sulphur dust into the naphtha."]],
  [ITEM.SULPHUR_DUST, ITEM.MIX_QUICKLIME, ITEM.BOMB, ["You mix the sulphur dust into the naphtha and seal the barrel.", ...SEAL]],
  [ITEM.QUICKLIME_DUST, ITEM.MIX_SULPHUR, ITEM.BOMB, ["You mix the quicklime dust into the naphtha and seal the barrel.", ...SEAL]],
  [ITEM.CLOTH, ITEM.BOMB, ITEM.BOMB_FUSED, ["You stuff cloth through a hole in the barrel to make a fuse."]],
];
/** `a` and `b`: `[id, slot]` of the two items used on each other. */
function mix(ctx, player, a, b) {
  const { common } = ctx;
  for (const [ingredient, barrel, result, lines] of MIXES) {
    const pair = [[a, b], [b, a]].find(([x, y]) => x[0] === ingredient && y[0] === barrel);
    if (!pair) continue;
    for (const [id, slot] of pair) common.takeFrom(player, slot, id);
    common.give(player, result);
    lines.forEach((line) => common.message(player, line));
    return true;
  }
  return false;
}

// ---- the book --------------------------------------------------------------------------------
function readBook(ctx, player) {
  const { common } = ctx;
  common.setFlag(player, "READ_BOOK");
  common.busy(player, true);
  common.anim(player, SEQ.READBOOK);
  openIndexedBook(player, { title: BOOK.title, spreads: BOOK.spreads, spreadOf: (index) => SPREAD_OF[index] }, () => {
    common.busy(player, false);
    common.anim(player, -1);
  });
}

// ---- hooks ----------------------------------------------------------------------------------
function objectInteraction(ctx, event) {
  const { player, objectId } = event;
  if (!player) return;
  if (objectId === LOC.TAR) { event.handled = true; fillBarrel(ctx, player); return; }
  if (LOC.SULPHUR.includes(objectId)) { event.handled = true; breakSulphur(ctx, player); }
}

function itemOnObject(ctx, event) {
  const { common } = ctx;
  const { ObjectDefinition } = ctx.api.core;
  const { player, itemId, objectId } = event;
  if (!player) return;
  if (objectId === LOC.TAR && itemId === ITEM.BARREL) { event.handled = true; if (common.clicked(event)) fillBarrel(ctx, player, event.itemSlot); return; }
  if (itemId === ITEM.LIMESTONE && /^(small )?furnace$/i.test(String(ObjectDefinition.forId(objectId)?.getName?.() ?? ""))) {
    event.handled = true;
    const stone = common.clicked(event);
    if (stone) burnLimestone(ctx, player, stone);
  }
}

function itemOnItem(ctx, event) {
  const { player } = event;
  if (!player) return;
  const used = [event.usedItemId, event.usedItemSlot], on = [event.usedWithItemId, event.usedWithItemSlot];
  /** The slot of the item the pestle was used on, or that was used on it. */
  const ground = (id) => (used[0] === ITEM.PESTLE && on[0] === id ? on[1] : on[0] === ITEM.PESTLE && used[0] === id ? used[1] : -1);
  const quicklime = ground(ITEM.QUICKLIME), sulphur = ground(ITEM.SULPHUR);
  if (quicklime >= 0) { event.handled = true; grindQuicklime(ctx, player, quicklime); return; }
  if (sulphur >= 0) { event.handled = true; grindSulphur(ctx, player, sulphur); return; }
  if (mix(ctx, player, used, on)) event.handled = true;
}

function itemAction(ctx, event) {
  const { player, itemId } = event;
  if (!player || itemId !== ITEM.BOOK) return;
  const option = String(event.option ?? "").toLowerCase();
  if (option && option !== "read") return;
  if (!option && event.clickType !== 1) return;
  event.handled = true;
  readBook(ctx, player);
}

function logout(ctx, { player }) { stopGrinding(ctx, player); }

function createContext(api, common) {
  return {
    api, common,
    grinding: new WeakSet(),
  };
}

function register(api, ctx) {
  api.onObjectInteraction(objectInteraction.bind(null, ctx));
  api.onItemOnObject(itemOnObject.bind(null, ctx), { noted: false });
  api.onItemOnItem(itemOnItem.bind(null, ctx), { noted: false });
  api.onItemAction(itemAction.bind(null, ctx));
  api.onPlayerLogout(logout.bind(null, ctx));
}

module.exports = { register, createContext, SPREAD_OF, GLOVELESS_DAMAGE };
