"use strict";

/**
 * Minimus takes a spare Dizana's quiver (uncharged) used on him in the lobby (Wiki, Fortis Colosseum: "exchange it
 * with Minimus for a 1/200 chance at the Smol Heredit pet or for 4,000 sunfire splinters"; players who already have the
 * pet can only take the splinters). His transcript (npc-dialogues.json, Minimus) gives the words: the
 * "exchanging-a-quiver" variants, and "attempting-to-exchange-a-charged-or-blessed-dizana-s-quiver" for any other
 * quiver. The trade happens on the final "Yes" and the transcript's conditions read its outcome.
 */

const Shared = require("./Shared.Colosseum");
const Visits = require("./Visits.Colosseum");
const Loot = require("./Loot.Colosseum");

const VARIANT = {
  OFFER: "exchanging-a-quiver",
  OFFER_HAS_PET: "exchanging-a-quiver-after-the-player-has-received-smol-heredit",
  REFUSE: "attempting-to-exchange-a-charged-or-blessed-dizana-s-quiver",
};
const SPLINTERS = 4000;
const PET_CHANCE = 200;
const INT_MAX = 2147483647;
/** The final "Yes" of each trade (the transcript's option text, case-folded). */
const TRADE_CHOICE = /^yes, exchange dizana's quiver for 4,000 sunfire splinters/i;
const GAMBLE_CHOICE = /^yes, gamble for a smol heredit/i;
/** The transcript's condition ids, and what each asks. */
const CONDITION = {
  dgiQD4: (outcome) => outcome.traded === false, // no room
  mejTXJ: (outcome) => outcome.traded === true,
  Eq1TOl: (outcome) => outcome.traded === true,
  "0dfjXe": (outcome) => outcome.traded === false, // no room
  "5jvCju": (outcome) => outcome.pet === false,
  "0LFF3m": (outcome) => outcome.pet === true,
};
/** Other quivers Minimus turns down: only spare uncharged ones (his transcript). */
const OTHER_QUIVERS = [
  "DIZANAS_QUIVER", "DIZANAS_QUIVER_L_", "DIZANAS_QUIVER_L_UNCHARGED_", "BLESSED_DIZANAS_QUIVER", "BLESSED_DIZANAS_QUIVER_L_",
];

const offers = new WeakMap();
const outcomes = new WeakMap();

function ownsSmolHeredit(player) {
  const request = { player, itemId: Loot.SMOL_HEREDIT, owns: false };
  Shared.api().emitCustomEvent("pets:owns", request);
  return request.owns === true;
}

function say(player, npc, variant, beforeSelect) {
  Shared.api().emitCustomEvent("npc-dialogue:start", { player, npc, npcId: Shared.NPC.MINIMUS_LOBBY, variant, beforeSelect, exact: true, handled: false });
}

function useQuiverOnMinimus(event) {
  if (event.npcId !== Shared.NPC.MINIMUS_LOBBY) return;
  const I = Shared.core().ItemIdentifiers;
  const { player, slot, item, target } = event;
  offers.delete(player);
  outcomes.delete(player);
  if (event.itemId === Loot.DIZANAS_QUIVER) {
    event.handled = true;
    if (!Number.isInteger(slot) || item?.getId() !== event.itemId || player.getInventory().getItems()[slot] !== item) return;
    const here = Visits.checkpoint(player), busy = player.getPacketSender().getBusyWrites?.();
    const alive = () => here() && player.getPacketSender().getBusyWrites?.() === busy;
    if (!alive()) return;
    const offer = { slot, item, target, alive, pet: ownsSmolHeredit(player) };
    offers.set(player, offer);
    say(player, target, offer.pet ? VARIANT.OFFER_HAS_PET : VARIANT.OFFER, () => offers.get(player) === offer && alive());
    const owner = player.getDialogueManager().getOwner();
    if (owner) Visits.dialogue(player, owner, alive);
  } else if (OTHER_QUIVERS.some((name) => I[name] === event.itemId)) {
    event.handled = true;
    say(player, target, VARIANT.REFUSE);
  }
}

// The transcript retains the same startedOn object across its lines and menus.
function offered({ player, npcId, startedOn }) {
  const offer = offers.get(player);
  if (npcId === Shared.NPC.MINIMUS_LOBBY && offer) offer.startedOn ??= startedOn;
}

function chose({ player, npcId, option, startedOn }) {
  if (npcId !== Shared.NPC.MINIMUS_LOBBY || typeof option !== "string") return;
  const trade = TRADE_CHOICE.test(option);
  if (!trade && !GAMBLE_CHOICE.test(option)) return;
  const offer = offers.get(player);
  if (!offer || offer.startedOn !== startedOn) return;
  offers.delete(player);
  const { slot, item, target } = offer;
  const inventory = player.getInventory();
  if (!offer.alive() || player.getInterfaceId() >= 0 || target?.isRegistered?.() === false
      || inventory.getItems()[slot] !== item || item.getId() !== Loot.DIZANAS_QUIVER || item.getAmount() !== 1) return;
  if (trade && inventory.getAmount(Loot.SUNFIRE_SPLINTERS) > INT_MAX - SPLINTERS) {
    outcomes.set(player, { traded: false });
    return;
  }
  if (!trade && (offer.pet || ownsSmolHeredit(player))) return;
  const spare = item.clone();
  inventory.deleteAtSlot(slot, 1, false);
  if (trade) {
    inventory.adds(Loot.SUNFIRE_SPLINTERS, SPLINTERS);
    outcomes.set(player, { traded: true });
  } else {
    const won = Math.floor(Math.random() * PET_CHANCE) === 0;
    if (won) {
      const award = { player, itemId: Loot.SMOL_HEREDIT, awarded: false };
      Shared.api().emitCustomEvent("pets:award", award);
      if (!award.awarded) {
        inventory.setItem(slot, spare);
        inventory.refreshItems();
        return;
      }
    }
    outcomes.set(player, { pet: won });
  }
  inventory.refreshItems();
}

function answer({ player, npcId, stepId }) {
  if (npcId !== Shared.NPC.MINIMUS_LOBBY || !(stepId in CONDITION)) return null;
  const outcome = outcomes.get(player);
  return outcome ? CONDITION[stepId](outcome) : null;
}

module.exports = function registerColosseumQuiverExchange(api) {
  Shared.bind(api);
  api.onItemOnNpc(useQuiverOnMinimus);
  api.onCustomEvent("npc-dialogue:line", offered);
  api.onCustomEvent("npc-dialogue:menu", offered);
  api.onCustomEvent("npc-dialogue:choice", chose);
  api.onNpcDialogueCondition(answer);
};

Object.assign(module.exports, { useQuiverOnMinimus, chose, answer, VARIANT, SPLINTERS });
