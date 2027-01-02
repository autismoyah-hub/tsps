// Run after `yarn build`: node --test tests/second-monkey-madness-ch3.test.cjs
// Second look at Monkey Madness I, chapter 3: Awowogei's throne (loc 4771 at 2802,2765) nods, loc animation 1398
// (m_monkey_ape_ruler_nod), on the tick five of his lines open and on no other. Three recordings agree:
// rsprox.com 317dacf489ae4a2db13f59e894d3a491 ticks 8100, 8125, 8167, 8184, 8193; c083e0bca0444119b7e065a14d8b64d3 ticks
// 8516, 8541, 8581, 8601, 8609; 3f908fd3c76e4d478418e3a62a74bd61 ticks 9510, 9538, 9588, 9604, 9611.
"use strict";
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
h.key = "monkey_madness_i";

const GREEGREE = 4031, SPEAK_AMULET = 4021, MONKEY = 4033, THRONE = 4771, NOD = 1398;
const quest = (name) => `quest.monkey_madness_i.${name}`;

before(() => h.setup([[2802, 2762], [2720, 2763]]));
after(() => h.teardown());

/** The lines over which the throne nodded on the screen of the talker, or of `watcher`, in order, while a Karamjan monkey talks to Awowogei. */
async function nods(t, { items = [], attributes = {}, watcher = null } = {}) {
  const f = h.actor(t, { at: [2760, 2780, 0], stage: 8, items: [...items, SPEAK_AMULET, GREEGREE], done: [], attributes: {
    [quest("garkor-asked")]: true, [quest("garkor-met")]: true, [quest("garkor-disguised")]: true, [quest("zooknock-met")]: true, ...attributes } });
  for (const [itemId, option] of [[SPEAK_AMULET, "Wear"], [GREEGREE, "Hold"]]) {
    await h.dispatch(f, { type: "inventory_action", widgetId: 3214, itemId, slot: f.player.getInventory().getSlotForItemId(itemId), option, optionIndex: 2 });
    h.ticks(f, 3);
  }
  f.player.setLocation(new h.core.Location(2802, 2763, 0));
  h.ticks(f, 2);
  const sender = (watcher ?? f).player.getPacketSender(), animate = sender.sendObjectAnimation, ticks = [], lines = [];
  sender.sendObjectAnimation = function (object, animation) {
    if (object.getId() === THRONE && animation.getId() === NOD) ticks.push(f.tick);
    return animate.call(this, object, animation);
  };
  await h.clickObject(f, THRONE, [2802, 2765]);
  for (let i = 0; i < 40 && h.shown(f); i++) {
    lines.push([f.tick, h.shown(f).text]);
    await h.continueLine(f);
  }
  assert.ok(lines.length > 8, "the talk was played");
  // A line opens on the tick before the next Continue is sent, so the line of a nod is the one first seen on its tick.
  return ticks.map((tick) => lines.find(([opened]) => opened === tick)?.[1] ?? `tick ${tick}`);
}

test("the throne nods at three of Awowogei's lines to the envoy", async (t) => {
  assert.deepEqual(await nods(t), ["Greetings, visitor. What brings you to my island?", "What is your opinion, Murowoi?", "This is for you to decide, visitor."]);
});

test("the throne nods at the first two of Awowogei's lines at the hand-in", async (t) => {
  assert.deepEqual(await nods(t, { items: [MONKEY], attributes: { [quest("awowogei-met")]: true } }), ["Have you brought with you a captive?", "Well done!"]);
});

// Live sends the nod as a loc_anim in the zone update of zone 2800,2760 (all three recordings), not as a message to the talker.
test("a player standing by sees the throne nod too", async (t) => {
  const watcher = h.actor(t, { at: [2804, 2762, 0], stage: 8, done: [] });
  assert.deepEqual(await nods(t, { watcher }), ["Greetings, visitor. What brings you to my island?", "What is your opinion, Murowoi?", "This is for you to decide, visitor."]);
});

/** A Karamjan monkey clicks Kruk's gate from `at` and continues his line: the leaves put up, and the tile and sound of that very tick. */
async function passGate(t, at) {
  const f = h.actor(t, { at: [2760, 2780, 0], stage: 8, items: [SPEAK_AMULET, GREEGREE], done: [], attributes: {
    [quest("garkor-asked")]: true, [quest("garkor-met")]: true, [quest("garkor-disguised")]: true, [quest("zooknock-met")]: true } });
  for (const [itemId, option] of [[SPEAK_AMULET, "Wear"], [GREEGREE, "Hold"]]) {
    await h.dispatch(f, { type: "inventory_action", widgetId: 3214, itemId, slot: f.player.getInventory().getSlotForItemId(itemId), option, optionIndex: 2 });
    h.ticks(f, 3);
  }
  f.player.setLocation(new h.core.Location(...at));
  h.ticks(f, 2);
  const { ObjectManager } = h.core, { register } = ObjectManager, leaves = [];
  t.mock.method(ObjectManager, "register", function put(object, ...rest) {
    const where = object.getLocation();
    if ([4789, 4790].includes(object.getId())) leaves.push([object.getId(), where.getX(), where.getY(), object.getFace()]);
    return register.call(this, object, ...rest);
  });
  await h.clickObject(f, 4788, [2721, 2766]);
  await f.connection.dispatch([{ type: "dialogue_continue", widgetId: (231 << 16) | 5, childIndex: -1 }]);
  h.worldTick(f); // As World.process has it: the client's input, then the step.
  const here = f.player.getLocation();
  const passed = { leaves: leaves.sort(([a], [b]) => a - b), tile: [here.getX(), here.getY()],
    sounded: f.calls.some(({ tick, name, args }) => name === "sendSoundEffect" && tick === f.tick && args[0] === 1684) };
  h.ticks(f, 8);
  return passed;
}

// A 7767, B 8183, C 9069, and after the quest rsprox.com 545344dee44043a1aa9cb3153306871d tick 608.
test("northward the gate opens onto its own row, and the first step is taken on that tick", async (t) => {
  assert.deepEqual(await passGate(t, [2721, 2765, 0]), { leaves: [[4789, 2719, 2766, 0], [4790, 2722, 2766, 2]], tile: [2721, 2766], sounded: true });
});

// rsprox.net 1440 tick 7091 (revision 224): southward the leaves swing the other way, onto row 2765.
test("southward the gate opens onto row 2765, ahead of the player", async (t) => {
  assert.deepEqual(await passGate(t, [2721, 2767, 0]), { leaves: [[4789, 2719, 2765, 2], [4790, 2722, 2765, 0]], tile: [2721, 2766], sounded: true });
});
