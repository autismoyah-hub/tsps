// Second look at fix/the-mess-kitchen-items (b6a63ab6e2): each test passes with main's Mess files and fails on the branch. Run after `yarn build`.
const assert = require("node:assert/strict");
const { test, before } = require("node:test");
const { scenario, boot } = require("./helpers/scenario.cjs");
const { applySetup } = require("../plugins/accounts/setup/Setup.AccountSetup");
const Plan = require("../plugins/player-sdk/plan/Plan.PlayerSdk");
const { ITEM } = require("../plugins/minigames/themess/Shared.TheMess");

const PIZZA = ITEM.PLAIN_PIZZA, CHUNKS = ITEM.PINEAPPLE_CHUNKS;

before(boot);

async function kitchen(t, ids) {
  const s = await scenario(t, { at: [1646, 3626, 0], seed: 1, skills: { cooking: 99 } });
  const inventory = s.player.getInventory();
  ids.forEach((id, slot) => inventory.setItem(slot, new s.core.Item(id, 1)));
  inventory.refreshItems();
  return { ...s, ...s.sdk.client, inventory };
}

// Finding 1: no Wiki sentence or recording lets a click that main serves come to nothing, and the player is not told.
test("the same pizza clicked again with a second pair in the pack makes two pizzas, as on main", async (t) => {
  for (const second of [1, 3]) {
    const s = await kitchen(t, [PIZZA, CHUNKS, PIZZA, CHUNKS]);
    s.write.useItemOnItem(1, 0);
    await s.ticks(1);
    s.write.useItemOnItem(second, 0);
    await s.ticks(6);
    assert.equal(s.inventory.getAmount(ITEM.PINEAPPLE_PIZZA), 2, `chunks of slot ${second}`);
  }
});

test("a pizza dropped in the three ticks leaves the spare one to be topped, as on main", async (t) => {
  const s = await kitchen(t, [PIZZA, CHUNKS, PIZZA]);
  s.write.useItemOnItem(1, 0);
  await s.ticks(1);
  s.write.dropItem(0);
  await s.ticks(6);
  assert.equal(s.inventory.getAmount(ITEM.PINEAPPLE_PIZZA), 1);
});

// Finding 2: the returned bowl sends the Mess bot back to the sink.
test("the bot fills no bowl when it has no flour left to wet", async (t) => {
  const s = await scenario(t, { at: [1646, 3634, 0], seed: 1 });
  for (const part of Plan.expandSetup({ script: "the_mess", params: {} })) applySetup(s.player, part, s.core);
  applySetup(s.player, { skills: { cooking: 20 } }, s.core); // meat pies only
  let fills = 0, needless = 0;
  const send = s.player.sendMessage.bind(s.player);
  s.player.sendMessage = (text) => {
    if (text === "You fill the bowl with water.") {
      fills++;
      if (!s.player.getInventory().contains(ITEM.FLOUR)) needless++;
    }
    return send(text);
  };
  const run = await s.runScript("the_mess", { dishes: 8 }, { maxTicks: 6000 });
  assert.equal(run.status, "finished", run.error);
  assert.ok(fills > 0);
  assert.equal(needless, 0, `${needless} of ${fills} bowls filled for nothing, ${run.ticks} ticks`);
});

// Finding 3: which copy is spent changed without a source. The player gets the same items, in other slots.
test("a recipe spends the first of its kind, as on main", async (t) => {
  const s = await kitchen(t, [ITEM.PASTRY_DOUGH, ITEM.DISH, ITEM.PASTRY_DOUGH, ITEM.DISH]);
  s.write.useItemOnItem(3, 2);
  await s.ticks(1);
  assert.deepEqual(s.inventory.getItems().slice(0, 4).map((item) => item.getId()), [ITEM.PIE_SHELL, -1, ITEM.PASTRY_DOUGH, ITEM.DISH]);
});
