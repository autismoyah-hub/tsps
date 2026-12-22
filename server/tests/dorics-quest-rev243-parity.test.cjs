// From server/: node --test tests/dorics-quest-rev243-parity.test.cjs (after yarn build).
// Doric's anvils and whetstone after the quest, against rsprox.com ae760e45 (rev 241) ticks 5347-5372, and Smith without a
// hammer on any anvil.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const COMPLETE = 100;
const DORICS_ANVIL = 2031, WHETSTONE = 10641;
const NO_HAMMER = "You need a hammer to work the metal with.";
const NOTHING_SUITABLE = "You don't have anything suitable to use with the whetstone.";
const SMITHING_INTERFACE = 312;

before(() => { h.key = "dorics_quest"; return h.setup([[2951, 3451]]); });
after(() => h.teardown());

const box = (f) => { const line = h.shown(f); return line && [line.who, line.text]; };
const { ItemIdentifiers: I } = require("../dist/util/ItemIdentifiers");

test("Smith without a hammer opens the message box, with or without a bar", async (t) => {
  for (const items of [[], [I.BRONZE_BAR]]) {
    const f = h.actor(t, { done: [], stage: COMPLETE, items, at: [2951, 3451, 0] });
    await h.clickObject(f, DORICS_ANVIL, [2950, 3451]);
    assert.deepEqual(box(f), ["StatementDialogue", NO_HAMMER], "ticks 5362, 5366");
    assert.deepEqual(f.messages.filter((m) => /hammer to work metal bars/.test(m.text)), [], "not the old chat line");
    assert.notEqual(f.player.getInterfaceId(), SMITHING_INTERFACE);
    await h.continueLine(f);
    assert.equal(h.shown(f), null);
  }
});

test("with a hammer, an anvil answers as before: the interface with a bar, the box without one", async (t) => {
  const f = h.actor(t, { done: [], stage: COMPLETE, items: [I.HAMMER, I.BRONZE_BAR], at: [2951, 3451, 0] });
  await h.dispatch(f, { type: "object_option", id: DORICS_ANVIL, x: 2950, y: 3451, clickType: 1 });
  h.ticks(f, 3);
  assert.equal(f.player.getInterfaceId(), SMITHING_INTERFACE);
  const bare = h.actor(t, { done: [], stage: COMPLETE, items: [I.HAMMER], at: [2951, 3451, 0] });
  await h.clickObject(bare, DORICS_ANVIL, [2950, 3451]);
  assert.deepEqual(box(bare), ["StatementDialogue", "You should select an item from your inventory and use it on the anvil."]);
});

test("Use on the whetstone after the quest says there is nothing suitable", async (t) => {
  const f = h.actor(t, { done: [], stage: COMPLETE, at: [2952, 3451, 0] });
  await h.clickObject(f, WHETSTONE, [2953, 3451]);
  assert.deepEqual(box(f), ["StatementDialogue", NOTHING_SUITABLE], "tick 5372");
  await h.continueLine(f);
  assert.equal(h.shown(f), null);
});

test("Use on the whetstone with a mithril 2h sword (Devious Minds) is not told so", async (t) => {
  const f = h.actor(t, { done: [], stage: COMPLETE, items: [I.MITHRIL_2H_SWORD], at: [2952, 3451, 0] });
  await h.dispatch(f, { type: "object_option", id: WHETSTONE, x: 2953, y: 3451, clickType: 1 });
  h.ticks(f, 4);
  assert.notEqual(h.shown(f)?.text, NOTHING_SUITABLE);
});

test("before the quest is done the whetstone and anvil are still Doric's", async (t) => {
  for (const [id, x, answer] of [[WHETSTONE, 2953, "You should probably ask before using that."],
    [DORICS_ANVIL, 2950, "Hey, who said you could use that? My anvils get enough work with my own use. I make pickaxes, and it takes a lot of hard work."]]) {
    const f = h.actor(t, { done: [], stage: 0, at: [2952, 3451, 0] });
    await h.clickObject(f, id, [x, 3451]);
    assert.equal(h.shown(f)?.text, answer);
  }
});

test("the scroll shows the pickaxe at zoom 400", (t) => {
  const f = h.actor(t, { done: [], stage: 10, at: [2951, 3451, 0] });
  h.quest().complete(f.player);
  h.tick(f);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendItemOnInterfaces" && c.args[0] === ((153 << 16) | 5)).map((c) => c.args.slice(1, 3)),
    [[I.STEEL_PICKAXE, 400]], "tick 5347");
});
