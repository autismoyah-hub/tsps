// From server/: node --test tests/ernest-the-chicken-rev243-parity.test.cjs (after yarn build).
// Ernest the Chicken against rsprox.com 2576473a and 32eebc31: the start prompt and the line the quest starts on, the
// scroll, and Ernest's thanks, which complete the quest as soon as they are broken off. The secret-room lever is in
// draynor-manor-locs.test.cjs.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const VERONICA_TILE = [3110, 3329, 0];
const LAB = [3110, 3366, 2];
const STAGE = { started: 1, oddenstein: 2, complete: 3 };
const HANDED_IN = "ernest-the-chicken:parts-handed-in";
const SCROLL = 153, SCROLL_MODEL = (153 << 16) | 5;
const THANKS = "Thank you, sir. It was dreadfully irritating being a chicken. How can I ever thank you?";

before(() => { h.key = "ernest_the_chicken"; return h.setup([[3110, 3329], [3110, 3366]]); });
after(() => h.teardown());

const coins = (f) => f.player.getInventory().getAmount(h.core.ItemIdentifiers.COINS);
const points = (f) => Number(f.player.getAttribute("quest.points")) || 0;

test("Veronica asks the start question and the quest starts on the player's last line", async (t) => {
  const f = h.actor(t, { done: [], at: VERONICA_TILE });
  const veronica = h.spawn(f, h.core.NpcIdentifiers.VERONICA, [3110, 3330, 0]);
  await h.talk(f, veronica);
  await h.continueLine(f);
  assert.deepEqual(h.shown(f), { who: "menu", text: "Yes.|No.", title: "Start the Ernest the Chicken quest?" });
  await h.choose(f, "Yes.");
  assert.equal(h.shown(f).text, "Aha, sounds like a quest. I'll help.");
  for (let i = 0; i < 4; i++) {
    assert.equal(h.stage(f), 0, h.shown(f).text);
    await h.continueLine(f);
  }
  assert.equal(h.shown(f).text, "Ok, I'll see what I can do.");
  assert.equal(h.stage(f), STAGE.started, "2576473a tick 283, a line before Veronica's thanks");
  const started = () => f.messages.filter((m) => /started a new quest/.test(m.text)).length;
  assert.equal(started(), 1);
  await h.continueLine(f); await h.continueLine(f);
  assert.equal(h.shown(f), null);
  assert.equal(started(), 1, "the transcript's own start step does not start it again");
});

test("No leaves the quest unstarted", async (t) => {
  const f = h.actor(t, { done: [], at: VERONICA_TILE });
  const veronica = h.spawn(f, h.core.NpcIdentifiers.VERONICA, [3110, 3330, 0]);
  await h.converse(f, () => h.talk(f, veronica), ["No."]);
  assert.equal(h.stage(f), 0);
});

/** The machine's scene, up to Ernest's first line. */
async function thanked(t) {
  const f = h.actor(t, { done: [], stage: STAGE.oddenstein, at: LAB, attributes: { [HANDED_IN]: 1 } });
  const oddenstein = h.spawn(f, h.core.NpcIdentifiers.PROFESSOR_ODDENSTEIN, [3110, 3367, 2]);
  await h.talk(f, oddenstein);
  for (let i = 0; i < 4 && h.shown(f); i++) await h.continueLine(f);
  for (let i = 0; i < 15 && h.shown(f)?.text !== THANKS; i++) h.tick(f);
  assert.equal(h.shown(f)?.text, THANKS);
  h.tick(f);
  assert.equal(h.quest().isComplete(f.player), false, "nothing completes while he is still being heard");
  return f;
}

function completed(f) {
  assert.equal(h.stage(f), STAGE.complete);
  assert.equal(points(f), 4);
  assert.equal(coins(f), 500);
  assert.equal(f.player.getInterfaceId(), SCROLL);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendItemOnInterfaces" && c.args[0] === SCROLL_MODEL).map((c) => c.args.slice(1, 3)),
    [[h.core.ItemIdentifiers.FEATHER, 400]]);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  assert.equal(f.player.getArea()?.constructor.name === "ErnestScene", false, "the scene is over");
}

for (const line of [1, 2, 3]) test(`a walk click on line ${line} of his thanks completes the quest on its own tick, without a step`, async (t) => {
  const f = await thanked(t);
  for (let i = 1; i < line; i++) await h.continueLine(f);
  assert.equal(h.quest().isComplete(f.player), false);
  const from = f.player.getLocation().clone();
  await f.connection.dispatch([{ type: "move", worldX: 3110, worldY: 3363, modifierFlags: 0 }]);
  h.tick(f);
  completed(f);
  h.ticks(f, 3);
  assert.ok(f.player.getLocation().equals(from), "32eebc31 tick 898: the walk is dropped");
  assert.equal(points(f), 4, "once");
});

test("a click on the professor during his thanks completes the quest instead of talking to him", async (t) => {
  const f = await thanked(t);
  const professor = [...h.core.World.getNpcs()].find((npc) => npc?.getId() === h.core.NpcIdentifiers.PROFESSOR_ODDENSTEIN && npc.getArea?.() === f.player.getArea());
  assert.ok(professor, "the scene's own professor");
  await f.connection.dispatch([{ type: "npc_option", index: professor.getIndex(), clickType: 1 }]);
  h.tick(f);
  completed(f);
  h.ticks(f, 3);
  assert.equal(h.shown(f), null, "2576473a tick 1023: no talk over the scroll");
  assert.equal(f.player.getInterfaceId(), SCROLL);
  assert.equal(coins(f), 500);
});

test("heard to the end, his thanks complete the quest once", async (t) => {
  const f = await thanked(t);
  await h.continueLine(f);
  assert.equal(h.shown(f).text, "Well a cash reward is always nice...");
  assert.equal(h.quest().isComplete(f.player), false);
  await h.continueLine(f);
  assert.equal(h.shown(f).text, "Of course, of course.");
  await h.continueLine(f);
  h.ticks(f, 2);
  completed(f);
});

test("a logout during his thanks pays nothing, and the professor's talk finishes it later", async (t) => {
  const f = await thanked(t);
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  h.ticks(f, 3);
  assert.equal(h.quest().isComplete(f.player), false);
  assert.equal(coins(f), 0);
  assert.equal(f.player.getAttribute("ernest-the-chicken:transformed"), 1, "saved: Oddenstein goes straight to the thanks");
});
