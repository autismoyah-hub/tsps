// Run after `yarn build`: node --test tests/wanted-completion.test.cjs
// Sir Amik takes Solus's hat: the scroll opens with nothing said under it, and he goes on once the player closes it, on that tick, as
// the public recording 8f6aed1f has it (ticks 1714-1716).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, setup, TALKS, HAT, begin, until, packet, chat, pack, varbit } = require("./helpers/wanted-talks.cjs");

before(setup);
after(() => h.teardown());

const SCROLL = 153, CLOSE = 16, EXPLAINS = "Now that you are a White Knight I should perhaps explain a little about how our system works.";
async function completed(t) {
  const f = await begin(TALKS["Amik, the hat"]);
  t.after(() => f.leave());
  await until(f, "Well hand it over then");
  await h.continueLine(f);
  assert.equal(h.stage(f), h.quest().completionValue);
  assert.equal(varbit(f, 1051), 11);
  assert.ok(!pack(f).some((item) => item.startsWith(`${HAT} `)), "the hat is his");
  assert.equal(f.player.getInterfaceId(), SCROLL);
  return f;
}

test("nothing is said under the scroll; closed, he explains the armoury, to the end", async (t) => {
  const f = await completed(t);
  h.ticks(f, 5);
  assert.equal(h.shown(f), null);
  assert.equal(f.player.getInterfaceId(), SCROLL, "it stays until it is closed");
  await packet(f, { type: "widget_action", widgetId: (SCROLL << 16) | CLOSE, groupId: SCROLL, childId: CLOSE, buttonNum: 1 });
  assert.equal(f.player.getInterfaceId(), -1);
  assert.equal(h.shown(f)?.text, EXPLAINS);
  assert.equal(chat(f), 231);
  await until(f, "Okay Amik, thanks for explaining!");
  await h.continueLine(f);
  assert.equal(chat(f), -1);
});

test("a player who is taken away with the scroll open hears no more of it", async (t) => {
  const f = await completed(t);
  f.player.moveTo(new h.core.Location(3222, 3218, 0));
  h.ticks(f, 6);
  assert.equal(h.shown(f), null);
});
