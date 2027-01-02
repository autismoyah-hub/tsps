// node --test tests/akd-completion-rewards.test.cjs   (after yarn build)
// A Kingdom Divided's completion (rsprox.com 9405d6837b8244138374f753124a1f84 tick 16080, 2130b79ce0ba4d4b896e94f7ae2bd078
// tick 13975): the Book of the Dead goes into the first free slot, then lamp 25820, then lamp 23082, on the tick the scroll
// opens, with the completion line alone.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const XpReward = require("../plugins/interface/XpReward.plugin");

h.key = "a_kingdom_divided";
const CASTLE = [1613, 3669, 0], LYDIA = 11117, LAST_LINE = "Now, I'll let you get going. Thanks again, for everything.";
const BOOK = 25818, LAMP = 25820, ALLIANCE_LAMP = 23082, FILLER = 1205, LAMP_XP = 10000;
const RUBBED = "quest.a_kingdom_divided.lamps-rubbed";

before(() => h.setup([[1613, 3669]], { definitions: true }));
after(h.teardown);

const pack = (f) => f.player.getInventory().getItems().map((item) => item?.getId() ?? -1).map((id) => (id > 0 ? id : -1));
const count = (f, id) => f.player.getInventory().getAmount(id);
const lamps = (f) => [count(f, LAMP), count(f, ALLIANCE_LAMP)];
const onFloor = (f) => h.core.ItemOnGroundManager.ownedBy(f.player.getUsername()).map((ground) => ground.getItem().getId());
const fill = (f, free) => { while (f.player.getInventory().getFreeSlots() > free) f.player.getInventory().add(new h.core.Item(FILLER, 1), false); };

/** Talks to Fullore at the last stage and continues the whole coronation, up to the line the quest completes on. */
async function complete(t, { free = 28, attributes, presses = 1 } = {}) {
  const f = h.actor(t, { stage: 148, at: CASTLE, attributes });
  fill(f, free);
  const lydia = h.spawn(f, LYDIA, [1612, 3669, 0]);
  await h.talk(f, lydia);
  for (let i = 0; i < 200 && h.shown(f)?.text !== LAST_LINE; i++) await h.continueLine(f);
  assert.equal(h.shown(f)?.text, LAST_LINE);
  assert.equal(h.stage(f), 148);
  f.messages.length = 0;
  const press = { type: "dialogue_continue", widgetId: (231 << 16) | 5, childIndex: -1 };
  await f.connection.dispatch(Array(presses).fill(press));
  h.tick(f);
  assert.equal(h.stage(f), 150);
  return { f, lydia };
}

const close = (f) => { f.player.getDialogueManager().reset(); f.player.getPacketSender().sendInterfaceRemoval(); };

async function askAgain(f, lydia) {
  close(f);
  await h.talk(f, lydia);
  close(f);
}

async function rub(f, id) {
  const slot = f.player.getInventory().getSlotForItemId(id);
  await h.dispatch(f, { type: "inventory_action", itemId: id, slot, widgetId: 3214, option: "Rub" });
  const skill = [...Array(24).keys()].find((at) => XpReward._test.skillForSlot(at) === h.core.Skill.ATTACK);
  await h.dispatch(f, { type: "dialogue_continue", widgetId: 240 << 16, childIndex: skill });
  close(f);
}

test("her last Continue gives the book, then one of each lamp, with the scroll and the completion line alone", async (t) => {
  const { f } = await complete(t, { free: 3 });
  assert.deepEqual(pack(f).slice(-3), [BOOK, LAMP, ALLIANCE_LAMP]);
  assert.equal(f.calls.some(({ tick, name, args }) => tick === f.calls.at(-1).tick && name === "sendString" && args.includes("2 Antique Lamps")), true);
  // The music lines are for the songs of the stages this player was set past.
  const said = f.messages.map(({ text }) => text.replace(/<[^>]*>/g, "")).filter((text) => !text.startsWith("You have unlocked a new music track"));
  assert.deepEqual(said, ["Congratulations, you've completed a quest: A Kingdom Divided"]);
});

test("Continue pressed twice in one tick gives one of each", async (t) => {
  const { f } = await complete(t, { presses: 2 });
  h.tick(f);
  assert.deepEqual([count(f, BOOK), ...lamps(f)], [1, 1, 1]);
});

test("she has nothing more for a player who has all three", async (t) => {
  const { f, lydia } = await complete(t);
  await askAgain(f, lydia);
  assert.deepEqual([count(f, BOOK), ...lamps(f)], [1, 1, 1]);
});

for (const [free, packed] of [[2, [1, 1, 0]], [1, [1, 0, 0]], [0, [0, 0, 0]]]) {
  test(`with ${free} free slots what does not fit is not lost`, async (t) => {
    const { f, lydia } = await complete(t, { free });
    assert.deepEqual([count(f, BOOK), ...lamps(f)], packed);
    assert.deepEqual(onFloor(f), free ? [] : [BOOK], "the book lies under the player, as before; no lamp does");
    assert.equal(f.messages.filter(({ text }) => text.includes("Commander Fullore")).length, 1);
    f.player.getInventory().deleteNumber(FILLER, 5);
    await askAgain(f, lydia);
    assert.deepEqual([count(f, BOOK), ...lamps(f)], [1, 1, 1]);
  });
}

test("each lamp pays 10,000 experience once, and neither comes back", async (t) => {
  const { f, lydia } = await complete(t);
  for (const skill of h.core.Skill.values()) f.player.getSkillManager().setMaxLevels(skill, 99).setCurrentLevels(skill, 99);
  const attack = () => f.player.getSkillManager().getExperience(h.core.Skill.ATTACK), start = attack();
  close(f);
  await rub(f, ALLIANCE_LAMP);
  assert.deepEqual([attack() - start, ...lamps(f)], [LAMP_XP, 1, 0]);
  await askAgain(f, lydia);
  assert.deepEqual(lamps(f), [1, 0], "a rubbed lamp is not replaced");
  await rub(f, LAMP);
  assert.deepEqual([attack() - start, ...lamps(f)], [2 * LAMP_XP, 0, 0]);
  await askAgain(f, lydia);
  assert.deepEqual(lamps(f), [0, 0]);
});

for (const lost of [LAMP, ALLIANCE_LAMP]) {
  test(`a lost lamp ${lost} comes back as itself`, async (t) => {
    const { f, lydia } = await complete(t);
    f.player.getInventory().deleteNumber(lost, 1);
    await askAgain(f, lydia);
    assert.deepEqual(lamps(f), [1, 1]);
  });
}

test("a player who finished before keeps the count of two", async (t) => {
  const two = h.actor(t, { stage: 150, at: CASTLE, items: [BOOK, LAMP, LAMP] });
  await askAgain(two, h.spawn(two, LYDIA, [1612, 3669, 0]));
  assert.deepEqual(lamps(two), [2, 0], "two of the same lamp are both of them");
  const one = h.actor(t, { stage: 150, at: CASTLE, items: [BOOK, LAMP], attributes: { [RUBBED]: 1 } });
  await askAgain(one, h.spawn(one, LYDIA, [1612, 3669, 0]));
  assert.deepEqual(lamps(one), [1, 0], "one rubbed, one held");
  const none = h.actor(t, { stage: 150, at: CASTLE, attributes: { [RUBBED]: 2 } });
  await askAgain(none, h.spawn(none, LYDIA, [1612, 3669, 0]));
  assert.deepEqual([count(none, BOOK), ...lamps(none)], [1, 0, 0], "both rubbed");
});

test("a league quest pack gives the book and no lamp", (t) => {
  const f = h.actor(t, { stage: 0, at: CASTLE });
  h.quest().complete(f.player, { experience: false, scroll: false, announce: false, autoCompleted: true });
  assert.deepEqual([count(f, BOOK), ...lamps(f)], [1, 0, 0]);
  assert.deepEqual(f.messages, []);
});
