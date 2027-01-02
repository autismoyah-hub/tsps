// Run after `yarn build`: node --test tests/legends-quest-gujuo-banked-seeds.test.cjs
//
// Wiki, Legends' Quest: once the totem is replaced Gujuo "will also take any remaining germinated yommi seeds in your
// possession, even from your bank". Real clicks and ticks from the totem on the pole to his farewell.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { STAGE, NPC, ITEM, LOC } = require("../plugins/quests/legendsquest/Common.LegendsQuest");
const Guild = require("../plugins/quests/legendsquest/TalkGuild.LegendsQuest");
const POLE = [2852, 2917];
let core, common;

before(async () => {
  h.key = "legends_quest";
  await h.setup([POLE], { definitions: true });
  core = h.core;
  common = Guild.registeredCommon();
});
after(() => h.teardown());

for (const [place, packed, banked] of [["pack", 2, 0], ["bank", 0, 3], ["pack and bank", 2, 3]]) {
  test(`Gujuo takes the germinated seeds left in the ${place}`, async (t) => {
    const f = h.actor(t, { at: [2851, 2917, 0], stage: 0, done: [], attributes: { "account:onboarded": true, "quest.legends_quest.schema": 1 } });
    t.after(() => common.despawn(f.player, NPC.GUJUO));
    f.player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets());
    h.quest().setStage(f.player, STAGE.DEMON_FINAL);
    const seeds = ITEM.YOMMI_SEEDS_GERMINATED, pack = f.player.getInventory(), bank = f.player.getBank(0);
    pack.setItem(5, new core.Item(ITEM.YOMMI_TOTEM, 1));
    if (packed) pack.setItem(6, new core.Item(seeds, packed));
    if (banked) bank.adds(seeds, banked);
    core.World.refreshActiveRegions();
    for (let i = 0; i < 2; i++) core.World.process();
    const send = (packet) => f.connection.dispatch([packet]);
    await send({ type: "item_on_object", objectId: LOC.TOTEM_POLE, x: POLE[0], y: POLE[1], itemId: ITEM.YOMMI_TOTEM, slot: 5, widgetId: core.Inventory.INTERFACE_ID });
    for (let i = 0; i < 6 && f.player.getPacketSender().getChatboxGroupId() < 0; i++) core.World.process();
    assert.equal(f.player.getPacketSender().getChatboxGroupId(), 229, "the pole's box");
    let talked = false;
    for (let i = 0; i < 80; i++) {
      const group = f.player.getPacketSender().getChatboxGroupId(), npc = common.findSpawn(f.player, NPC.GUJUO);
      if (group >= 0) await send({ type: "dialogue_continue", widgetId: (group << 16) | ({ 217: 5, 231: 5, 229: 4 }[group] ?? 0), childIndex: -1 });
      else if (npc && i > 20 && !talked) { talked = true; await send({ type: "npc_option", index: npc.getIndex(), clickType: 1 }); }
      core.World.process();
    }
    assert.equal(h.stage(f), STAGE.GILDED);
    assert.equal(common.findSpawn(f.player, NPC.GUJUO), null, "he has gone");
    assert.deepEqual({ pack: pack.getAmount(seeds), bank: bank.getAmount(seeds) }, { pack: 0, bank: 0 });
  });
}
