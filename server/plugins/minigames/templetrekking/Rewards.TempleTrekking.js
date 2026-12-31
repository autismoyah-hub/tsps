/**
 * The reward token and the tomes (Wiki, Reward token; captured): Look-at opens trek_rewards with
 * nothing chosen (templetrek_reward_selected 9), a click picks a reward - the cache scripts show
 * its ranges for each token - and Claim swaps the token for the amount its trek earned:
 *
 *   low + floor((high - low) * (points - 325) / (8000 - 325))
 *
 * The tome is a random skill's, in the token's colour; reading it gives that colour's XP.
 */
const Common = require("./Common.TempleTrekking");
const CHOSEN = new Map();
/** if_setevents OP1 (bit 1), as captured on trek_rewards:icons 0-8. */
const ICON_FLAGS = 1 << 1;

function tokenTier(itemId) {
  for (const direction of Object.values(Common.data.directions)) {
    for (const [tier, id] of Object.entries(direction.tokens)) if (id === itemId) return Number(tier);
  }
  return 0;
}

function held(player, { item, itemId, slot }) {
  return Number.isInteger(slot) && item?.getId() === itemId && item.getAmount() === 1
    && player.getInventory().getItems()[slot] === item;
}

function lookAt(event) {
  const { player, item, itemId, slot } = event;
  if (!tokenTier(itemId)) return false;
  if (!held(player, event) || !Common.available(player) || event.preserveInterface) return true;
  show(player, { item, itemId, slot, reward: Common.data.rewards.none });
  return true;
}

function show(player, choice) {
  const { interfaces, rewards } = Common.data;
  Common.varbit(player, "templetrek_reward_token_slot", choice.slot);
  Common.varbit(player, "templetrek_reward_selected", choice.reward);
  const sender = player.getPacketSender();
  choice.window = Common.openWindow(player, interfaces.trek_rewards);
  sender.sendInterfaceFlagsRange((interfaces.trek_rewards << 16) | interfaces["trek_rewards:icons"], 0, rewards.slots.length - 1, ICON_FLAGS);
  CHOSEN.set(player, choice);
}

function retire({ player }) {
  const choice = CHOSEN.get(player);
  if (!choice) return;
  CHOSEN.delete(player);
  Common.closeWindow(player, choice.window);
}

function current(player) {
  const choice = CHOSEN.get(player);
  if (!choice) return null;
  if (held(player, choice) && Common.currentWindow(player, choice.window)) return choice;
  retire({ player });
  return null;
}

/** Play has already redrawn the chatbox. Restore only our still-current reward window. */
function redraw({ player }) {
  const choice = current(player);
  if (choice) show(player, choice);
}

/** Keep the existing oldest-first points queue for each token kind. */
function spendPoints(player, itemId) {
  const saved = { ...(player.getAttribute(Common.TOKEN_POINTS_ATTRIBUTE) ?? {}) };
  const list = [...(saved[itemId] ?? [])];
  list.shift();
  saved[itemId] = list;
  player.setAttribute(Common.TOKEN_POINTS_ATTRIBUTE, saved);
}

function count([low, high], points) {
  const { min, max } = Common.data.points;
  const clamped = Math.max(min, Math.min(max, points));
  return low + Math.floor(((high - low) * (clamped - min)) / (max - min));
}

function payout(itemId, amount, noted) {
  const { Item, ItemDefinition } = Common.core;
  const noteId = noted ? ItemDefinition.forId(itemId)?.getNoteId?.() : -1;
  return new Item(noteId > 0 ? noteId : itemId, amount);
}

function itemName(itemId) {
  return Common.core.ItemDefinition.forId(itemId)?.getName?.() ?? "item";
}

/** Roll once. Preview and delivery must use exactly the same items, including both stacks. */
function roll(index, tier, points) {
  const { slots, tomes } = Common.data.rewards;
  const slot = slots[index];
  if (slot.random) return roll(Common.randomInt(0, slots.length - 2), tier, points);
  if (slot.tome) {
    const skill = Common.randomOf(Object.keys(tomes.items));
    const tome = tomes.items[skill][tier - 1];
    const items = [payout(tome, 1, false)];
    return { items, itemId: tome, text: `You gain ${itemName(tome)} x 1.` };
  }
  const amount = count(slot.ranges[tier - 1], points);
  if (slot.herbs) {
    const low = Math.floor((2 * amount) / 3);
    const herb = Common.randomOf(slot.herbs);
    const items = [payout(herb, low, slot.noted), payout(slot.high, amount - low, slot.noted)];
    return { items, itemId: herb, text: `You gain ${itemName(herb)} x ${low} and ${itemName(slot.high)} x ${amount - low}.` };
  }
  if (slot.coal) {
    const iron = Math.floor(amount / 3);
    const items = [payout(slot.coal, amount - iron, slot.noted), payout(slot.iron, iron, slot.noted)];
    return { items, itemId: slot.coal, text: `You gain ${itemName(slot.coal)} x ${amount - iron} and ${itemName(slot.iron)} x ${iron}.` };
  }
  const items = [payout(slot.item, amount, slot.noted)];
  return { items, itemId: slot.item, text: `You gain ${itemName(slot.item)} x ${amount}.` };
}

function fits(player, slot, items) {
  // The token frees a slot. Reserve it only once, even for mixed herbs and ores.
  const preview = new Common.core.Inventory(player).setItems(player.getInventory().getCopiedItems());
  preview.deleteAtSlot(slot, 1, false);
  for (const item of items) {
    if (preview.getAddableAmount(item) !== item.getAmount()) return false;
    preview.add(item, false);
  }
  return true;
}

function claim(player, choice) {
  if (choice.reward === Common.data.rewards.none) return;
  const points = player.getAttribute(Common.TOKEN_POINTS_ATTRIBUTE)?.[choice.itemId]?.[0] ?? Common.data.points.min;
  const { items, itemId, text } = roll(choice.reward, tokenTier(choice.itemId), points);
  if (!fits(player, choice.slot, items)) {
    player.sendMessage("You don't have enough room for that reward.");
    return;
  }
  CHOSEN.delete(player);
  const inventory = player.getInventory();
  inventory.deleteAtSlot(choice.slot, 1, false);
  spendPoints(player, choice.itemId);
  for (const item of items) inventory.add(item, false);
  inventory.refreshItems();
  if (Common.closeWindow(player, choice.window) && Common.available(player)) Common.itemStatement(player, itemId, text);
}

function rewardsAction(event) {
  const { interfaces } = Common.data;
  if (event.groupId !== interfaces.trek_rewards) return;
  event.handled = true;
  const { player } = event;
  const chosen = current(player);
  if (!chosen || !Common.button(event, chosen.window)) return;
  if (event.childId === interfaces["trek_rewards:icons"] && Number.isInteger(event.slot) && event.slot >= 0 && event.slot < Common.data.rewards.slots.length) {
    chosen.reward = event.slot;
    Common.varbit(player, "templetrek_reward_selected", event.slot);
  } else if (event.childId === interfaces["trek_rewards:buybutton"]) {
    claim(player, chosen);
  }
}

/** Only the rewards interface closing ends the choice (opening it closes whatever was open). */
function interfaceClosed({ player, interfaceId }) {
  if (interfaceId === Common.data.interfaces.trek_rewards) CHOSEN.delete(player);
}

function readTome(event) {
  const { player, itemId, slot } = event;
  const { tomes } = Common.data.rewards;
  for (const [skill, ids] of Object.entries(tomes.items)) {
    const tier = ids.indexOf(itemId);
    if (tier < 0) continue;
    if (!held(player, event) || !Common.available(player) || event.preserveInterface) return true;
    const xp = Common.randomInt(...tomes.xp[tier]);
    const skills = player.getSkillManager();
    if (!skills.canGainExperience(Common.core.Skill[skill], xp, true)) {
      player.sendMessage("You cannot gain experience in that skill right now.");
      return true;
    }
    // The XP policy runs plugin hooks. Recheck the exact book after they return.
    if (!held(player, event) || !Common.available(player)) return true;
    player.getInventory().deleteAtSlot(slot, 1);
    skills.addExperience(Common.core.Skill[skill], xp, true);

    const name = skill.charAt(0) + skill.slice(1).toLowerCase();
    Common.itemStatement(player, itemId, `After reading the magical tome, you gain some experience in ${name}. The book magically disappears.`);
    return true;
  }
  return false;
}

function attachRewards(api) {
  api.onItemAction("Reward token", { "Look-at": lookAt });
  for (const skill of Object.keys(Common.data.rewards.tomes.items)) {
    api.onItemAction(`${skill.charAt(0)}${skill.slice(1).toLowerCase()} tome`, { Read: readTome });
  }
  api.onInterfaceActionClick(rewardsAction);
  api.onCustomEvent("gameframe:ready", redraw);
  api.onPlayerDeath(retire);
  api.onPlayerLogout(retire);
  api.onPlayerDisconnect(retire);
  api.onServerShutdown(() => {
    for (const player of CHOSEN.keys()) retire({ player });
  });
  api.onCustomEvent("interface:closed", interfaceClosed);
}

module.exports = { attachRewards, count };
