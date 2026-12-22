// Run after `yarn build`: node --test tests/black-knights-fortress-rev243-parity.test.cjs
//
// Black Knights' Fortress against the rev 243 recordings rsprox 236d4c27 and 1f33652f: the sabotage scene's waits, and
// the lamps' chatbox menu with their used count. Real plugins, players, packets and ticks (quest-capture-harness).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const HOLE = 2336, HOLE_TILE = [3031, 3507], CABBAGE = 1965, LAMP = 34748, ERNEST_LAMP = 34750;
const CAULDRON_BROKEN = 2494, LAMPS_USED = 16776, ERNEST_LAMP_USED = 16778;
const NOISE = 1414, SPLASH = 1416, LAMP_SOUND = 2655;
const MENU_TITLE = "Choose the skill you wish to gain XP in.";

before(async () => {
  h.key = "black_knights_fortress";
  await h.setup([[3031, 3507], [3222, 3218]]);
});
after(h.teardown);

const slotOf = (f, id) => f.player.getInventory().getItems().findIndex((item) => item?.getId() === id);
const varbits = (f, id) => f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === id).map((c) => [c.tick, c.args[1]]);
const soundTicks = (f, id) => f.calls.filter((c) => c.name === "sendSoundEffect" && c.args[0] === id).map((c) => c.tick);
const blankBoxes = (f) => f.calls.filter((c) => c.name === "sendString" && c.args[1] === ((229 << 16) | 3) && c.args[0] === "").length;
const chatOpen = (f) => f.player.getPacketSender().getChatboxGroupId() >= 0;
function wait(f, text, limit = 40) {
  while (h.shown(f)?.text !== text) { assert.ok(limit-- > 0, `never said "${text}"`); h.tick(f); }
  return f.tick;
}

async function sabotage(t) {
  const f = h.actor(t, { stage: 2, items: [CABBAGE], at: [3031, 3506, 1], done: [] });
  await h.dispatch(f, { type: "item_on_object", itemId: CABBAGE, slot: slotOf(f, CABBAGE), widgetId: 149 << 16, objectId: HOLE, x: HOLE_TILE[0], y: HOLE_TILE[1] });
  wait(f, "Where has Greldo got to with that magic cabbage!");
  return f;
}

test("the sabotage scene closes the chat for each wait and speaks on the recorded ticks", async (t) => {
  const f = await sabotage(t);

  await h.continueLine(f); // 1715 / 746
  let from = f.tick;
  assert.equal(chatOpen(f), false, "no empty box");
  assert.equal(wait(f, "What's that noise?") - from, 5); // 1720 / 751
  assert.deepEqual(soundTicks(f, NOISE).map((at) => at - from), [2]); // 1717 / 748

  await h.continueLine(f);
  assert.match(h.shown(f).text, /^Hopefully Greldo/);
  await h.continueLine(f); // 1727 / 758
  from = f.tick;
  assert.equal(chatOpen(f), false);
  assert.equal(wait(f, "My potion!") - from, 6); // 1733 / 764
  assert.deepEqual(soundTicks(f, SPLASH).map((at) => at - from), [1]); // 1728 / 759
  assert.deepEqual(varbits(f, CAULDRON_BROKEN).map(([at, value]) => [at - from, value]).filter(([at]) => at >= 0), [[6, 1]]);

  await h.continueLine(f); // 1735 / 767
  from = f.tick;
  assert.equal(chatOpen(f), false);
  assert.equal(wait(f, "Oh boy, this doesn't look good!") - from, 1); // 1736 / 768

  await h.continueLine(f);
  assert.equal(h.shown(f).text, "Meow!");
  await h.continueLine(f);
  assert.equal(chatOpen(f), false);
  assert.match(h.shown(f)?.text ?? (h.ticks(f, 8), h.shown(f).text), /^Looks like my work here is done/);
  assert.equal(h.stage(f), 3);
  assert.equal(blankBoxes(f), 0, "no empty statement box in the whole scene");
  assert.equal(varbits(f, CAULDRON_BROKEN).at(-1)[1], 1, "the cauldron stays broken");
});

test("logging out in the scene's waits keeps the quest at the hole; the broken cauldron shows again only once it is broken", async (t) => {
  const f = await sabotage(t);
  await h.continueLine(f);
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  h.ticks(f, 10);
  assert.equal(h.shown(f), null, "no pending line runs after the logout");
  assert.equal(h.stage(f), 2);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  assert.equal(varbits(f, CAULDRON_BROKEN).at(-1)[1], 0);

  const done = h.actor(t, { stage: 4, at: [3222, 3218, 0], done: [] });
  h.PM.emitPlayerLogin({ player: done.player, username: done.player.getUsername(), isNewAccount: false });
  assert.equal(varbits(done, CAULDRON_BROKEN).at(-1)[1], 1); // 236d4c27 1849: still 1 after the quest
});

const rub = (f, id) => h.dispatch(f, { type: "inventory_action", slot: slotOf(f, id), itemId: id, widgetId: 149 << 16, option: "Rub" });
const xp = (f, skill) => f.player.getSkillManager().getExperience(skill);

test("each lamp opens the chatbox menu, pays on the choice's tick and is counted", async (t) => {
  const { Skill } = h.core;
  const f = h.actor(t, { stage: 4, items: [LAMP, LAMP], at: [3222, 3218, 0], done: [] });
  const start = xp(f, Skill.ATTACK);
  for (const used of [1, 2]) {
    await rub(f, LAMP); // 1845 / 1864
    assert.deepEqual(h.shown(f), { who: "menu", title: MENU_TITLE, text: "Attack.|Strength.|Defence.|Ranged.|More options..." });
    assert.notEqual(f.player.getInterfaceId(), 240, "not the xpreward interface");
    await h.choose(f, "Attack."); // 1849 / 1868
    assert.equal(xp(f, Skill.ATTACK) - start, 1000 * used);
    assert.equal(f.player.getInventory().getAmount(LAMP), 2 - used);
    assert.deepEqual(varbits(f, LAMPS_USED).at(-1), [f.tick, used]);
    assert.equal(soundTicks(f, LAMP_SOUND).at(-1), f.tick);
    assert.match(h.shown(f).text, /You have been awarded 1,000 Attack experience!$/);
    await h.continueLine(f);
    assert.equal(chatOpen(f), false);
  }
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  assert.deepEqual(varbits(f, LAMPS_USED).at(-1), [f.tick, 2], "the count comes back at login");
});

test("the menu's second page pays Prayer; closing the menu, or losing the lamp while it is up, pays nothing", async (t) => {
  const { Skill } = h.core;
  const f = h.actor(t, { stage: 4, items: [LAMP, LAMP], at: [3222, 3218, 0], done: [] });
  await rub(f, LAMP);
  await h.choose(f, "More options...");
  assert.equal(h.shown(f).text, "Magic.|Hitpoints.|Prayer|Previous options...");
  await h.choose(f, "Previous options...");
  assert.equal(h.shown(f).text, "Attack.|Strength.|Defence.|Ranged.|More options...");
  await h.choose(f, "More options...");
  const prayer = xp(f, Skill.PRAYER);
  await h.choose(f, "Prayer");
  assert.equal(xp(f, Skill.PRAYER) - prayer, 1000);
  await h.continueLine(f);

  const attack = xp(f, Skill.ATTACK);
  const pick = { type: "dialogue_continue", widgetId: h.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: 1 };
  await rub(f, LAMP);
  await h.dispatch(f, { type: "move", worldX: 3222, worldY: 3219, modifierFlags: 0, run: false });
  await h.dispatch(f, pick);
  assert.equal(xp(f, Skill.ATTACK), attack, "walked off: the menu is gone");

  await rub(f, LAMP);
  f.player.getInventory().delete(LAMP, 1);
  await h.dispatch(f, pick);
  assert.equal(xp(f, Skill.ATTACK), attack, "no lamp, no experience");
  assert.equal(varbits(f, LAMPS_USED).at(-1)[1], 1);
});

test("Ernest the Chicken's lamp keeps the interface and sets its used varbit on Confirm (2576473a 1026-1028)", async (t) => {
  const f = h.actor(t, { items: [ERNEST_LAMP], at: [3222, 3218, 0], done: [] });
  await rub(f, ERNEST_LAMP);
  assert.equal(f.player.getInterfaceId(), 240);
  await h.dispatch(f, { type: "dialogue_continue", widgetId: 240 << 16, childIndex: 0 });
  assert.equal(f.player.getInventory().getAmount(ERNEST_LAMP), 0);
  assert.equal(varbits(f, ERNEST_LAMP_USED).at(-1)[1], 1);
});
