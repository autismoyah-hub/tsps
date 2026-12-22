/**
 * The antique lamps the 3 November 2026 update added to free-to-play quests (Wiki: Update:Quest
 * Month Kick Off, TFA Tweaks & More; each lamp's own page). Rub, choose a skill, gain the lamp's experience.
 *
 *   34755 Shield of Arrav, 34750 Ernest the Chicken, 34754 Romeo & Juliet: 500 XP, any skill, chosen on the
 *     shared xpreward interface (plugins/interface/XpReward.plugin.js; Ernest: rsprox 2576473a tick 1026)
 *   34748 Black Knights' Fortress, 34749 Demon Slayer: 1,000 XP in a combat skill or Prayer, chosen in the
 *     chatbox (rsprox 236d4c27 tick 1845, 6b362d46 tick 622, 885e3d5b tick 440)
 *
 * The quests hand them out ("quest-lamps:give" { player, lamp, count }), may refuse a rub ("quest-lamps:use"
 * { player, itemId, allowed }) and hear of each lamp used ("quest-lamps:used" { player, itemId }). The line is
 * Shield of Arrav's recorded one (revision 243 capture ShieldOfArrav-BlackArmGang tick 1474).
 */
const LAMP_IDS = Object.freeze({
  BLACK_KNIGHTS_FORTRESS: 34748,
  DEMON_SLAYER: 34749,
  ERNEST_THE_CHICKEN: 34750,
  ROMEO_AND_JULIET: 34754,
  SHIELD_OF_ARRAV: 34755,
});
const LAMP_SOUND = 2655;
const MENU_TITLE = "Choose the skill you wish to gain XP in.";
const MORE_OPTIONS = "More options...";
const PREVIOUS_OPTIONS = "Previous options...";

/**
 * Lamps the server counts as they are rubbed, in the cache varbit named after them. Live writes it on the tick the
 * lamp goes: bkf_lamps 0 -> 1 -> 2 (rsprox 236d4c27 ticks 1849, 1868), ernest_chicken_lamp_used 0 -> 1 (2576473a
 * tick 1028). Demon Slayer keeps its own count (demon_slayer_lamps), which Aris's replacements read.
 */
const USED_COUNTS = new Map([
  [LAMP_IDS.BLACK_KNIGHTS_FORTRESS, { attribute: "quest-lamps:black-knights-fortress-used", varbit: 16776, max: 2 }],
  [LAMP_IDS.ERNEST_THE_CHICKEN, { attribute: "quest-lamps:ernest-the-chicken-used", varbit: 16778, max: 1 }],
]);

let core;
let pluginApi;
let LAMPS;
let MENU_PAGES;
const pending = new WeakMap();

function initialize(coreApi) {
  core = coreApi;
  const { Skill } = core;
  // The first page is the three captures'. None opens "More options...": the second is the same menu's on The Ides
  // of Milk's lamp, captured there with "Prayer" unpointed (docs/ides-of-milk.md).
  MENU_PAGES = [
    [["Attack.", Skill.ATTACK], ["Strength.", Skill.STRENGTH], ["Defence.", Skill.DEFENCE], ["Ranged.", Skill.RANGED]],
    [["Magic.", Skill.MAGIC], ["Hitpoints.", Skill.HITPOINTS], ["Prayer", Skill.PRAYER]],
  ];
  const combat = MENU_PAGES.flat().map(([, skill]) => skill);
  LAMPS = new Map([
    [LAMP_IDS.SHIELD_OF_ARRAV, { xp: 500 }],
    [LAMP_IDS.ERNEST_THE_CHICKEN, { xp: 500 }],
    [LAMP_IDS.ROMEO_AND_JULIET, { xp: 500 }],
    [LAMP_IDS.BLACK_KNIGHTS_FORTRESS, { xp: 1000, skills: combat, chatMenu: true }],
    [LAMP_IDS.DEMON_SLAYER, { xp: 1000, skills: combat, chatMenu: true }],
  ]);
}

function rub({ player, item, itemId, slot }) {
  const lamp = LAMPS?.get(itemId);
  if (!lamp) return false;
  if (player.getInventory().get(slot) !== item) return true;
  const use = { player, itemId, allowed: true };
  pluginApi.emitCustomEvent("quest-lamps:use", use);
  if (!use.allowed) {
    player.sendMessage("Nothing interesting happens.");
    return true;
  }
  const request = { item, slot, lamp, itemId };
  pending.set(player, request);
  if (lamp.chatMenu) {
    showSkillPage(player, request, 0);
    return true;
  }
  pluginApi.emitCustomEvent("xpreward:open", {
    player, skills: lamp.skills, onConfirm: (skill, name) => grant(player, request, skill, name),
  });
  return true;
}

function showSkillPage(player, request, page) {
  const pairs = MENU_PAGES[page].flatMap(([label, skill]) => [label, () => chooseInChat(player, request, skill)]);
  pairs.push(page === 0 ? MORE_OPTIONS : PREVIOUS_OPTIONS, () => showSkillPage(player, request, 1 - page));
  pluginApi.sendMultiChatboxPrompt(player, MENU_TITLE, ...pairs);
}

/** The lamp, its count, the sound and the message box all land on the tick of the choice (rsprox 236d4c27 tick 1849). */
function chooseInChat(player, request, skill) {
  const text = grant(player, request, skill);
  if (!text) return;
  player.getPacketSender().sendSound(LAMP_SOUND, 1, 0);
  player.getDialogueManager().startDialogues(new core.DialogueChainBuilder().add(new core.StatementDialogue(0, text)));
}

function usedCount(player, { attribute, max }) {
  return Math.max(0, Math.min(max, Math.floor(Number(player.getAttribute(attribute)) || 0)));
}

function countUsed(player, itemId) {
  const count = USED_COUNTS.get(itemId);
  if (!count) return;
  const used = Math.min(count.max, usedCount(player, count) + 1);
  player.setAttribute(count.attribute, used);
  player.getPacketSender().sendVarbit(count.varbit, used);
}

function sendUsedCounts({ player }) {
  for (const count of USED_COUNTS.values()) player.getPacketSender().sendVarbit(count.varbit, usedCount(player, count));
}

/** The message box text, or null when the lamp is kept. */
function grant(player, request, skill, name = skill.getName()) {
  if (pending.get(player) !== request) return null;
  pending.delete(player);
  if (request.lamp.skills && !request.lamp.skills.includes(skill)) return null;
  const inventory = player.getInventory();
  // A lamp taken away empties its item in place, so its id is checked too.
  if (inventory.get(request.slot) !== request.item || request.item.getId() !== request.itemId) return null;
  const manager = player.getSkillManager();
  const before = manager.getExperience(skill);
  manager.addExperience(skill, request.lamp.xp, true);
  if (manager.getExperience(skill) === before) {
    player.sendMessage("You cannot gain experience in that skill right now.");
    return null;
  }
  inventory.deleteAtSlot(request.slot, 1);
  countUsed(player, request.itemId);
  pluginApi.emitCustomEvent("quest-lamps:used", { player, itemId: request.itemId });
  return `<col=0000ff>Your wish has been granted!</col><br>You have been awarded ${request.lamp.xp.toLocaleString("en-GB")} ${name} experience!`;
}

/** "quest-lamps:give" { player, lamp (a LAMP_IDS key), count }: what fits goes in the pack, the rest to the floor. */
function give(event) {
  const id = LAMP_IDS[event?.lamp];
  if (!event?.player || id === undefined) return;
  event.player.getInventory().forceAdd(event.player, new core.Item(id, Math.max(1, event.count | 0)));
  event.given = true;
}

module.exports = {
  name: "QuestRewardLamps",
  description: "The antique lamps from Shield of Arrav, Ernest the Chicken, Romeo & Juliet, Black Knights' Fortress and Demon Slayer: rub for their experience.",
  LAMP_IDS,
  register(api) {
    pluginApi = api;
    for (const { attribute } of USED_COUNTS.values()) api.persistAttribute(attribute, 0);
    api.onPlayerLogin(sendUsedCounts);
    api.onServerStartup(initialize.bind(null, api.core));
    api.onItemAction("Antique lamp", { Rub: rub });
    api.onCustomEvent("quest-lamps:give", give);
  },
  _test: { rub, grant, give, initialize },
};
