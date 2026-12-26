// Run after `yarn build`: node --test tests/throne-of-miscellania-talks-left.test.cjs
// Throne of Miscellania's talks, broken off at every box by a player who dies, teleports, is moved, is carried off, clicks elsewhere,
// leaves the game or has something else opened over the chat: what was still open then moves nothing on, gives nothing and says nothing.
// Ours: no public recording continues such a line.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const {
  h, AWAY, CLICKS, home, readyToTeleport, queuedLogout, each, box, setup, begin, answer, step, items, progress, TALKS, BIT, BRAND,
} = require("./helpers/throne-of-miscellania.cjs");

/** Longer than a death or a cast. */
const SETTLE = 15, FORCED_TICKS = 5, BANK = 12, ELSE = "Something else.";
before(setup);
after(() => h.teardown());

const counts = new Map();
async function boxes(talk) {
  if (!counts.has(talk)) counts.set(talk, await each(async (t) => {
    const f = await begin(t, talk);
    let count = 1;
    while (await step(f)) count++;
    return count;
  }));
  return counts.get(talk);
}
async function atBox(t, talk, index) {
  const f = await begin(t, talk);
  for (let i = 0; i < index; i++) assert.ok(await step(f));
  return f;
}
/** Nothing gained, and nothing lost but by a death. */
function assertNothing(f, was, had, label, died = false) {
  assert.deepEqual(progress(f), was, label);
  if (died) items(f).forEach((count, i) => assert.ok(count <= had[i], `${label}: item ${i}`));
  else assert.deepEqual(items(f), had, label);
}
async function reply(f, packet) {
  await f.connection.dispatch([packet]);
  f.connection.processTurnPackets();
}
function carryOff(f) {
  const { ForceMovement, ForceMovementTask, Location, TaskManager } = h.core;
  TaskManager.submit(new ForceMovementTask(f.player, FORCED_TICKS, new ForceMovement(f.player.getLocation().clone(), new Location(0, 0, 0), 0, 60, 2, -1)));
}

/** What can open over a talk, and what is there for as long as it stays. */
const chat = (f) => [...box(f), f.player.getDialogueManager().getCurrent()?.getText?.()];
const OVER = {
  "the bank": [(f) => f.player.getBank(0).open(), (f) => [f.player.getInterfaceId(), ...box(f)]],
  "an amount prompt": [
    (f) => { f.player.setEnteredAmountAction({ execute() {} }); f.player.getPacketSender().sendEnterAmountPrompt("How many?"); },
    (f) => [f.player.getPacketSender().hasInputPrompt()],
  ],
  "another chatbox": [
    (f) => f.player.getDialogueManager().startDialogues(new h.core.DialogueChainBuilder().add(new h.core.StatementDialogue(0, ELSE)), OWNER), chat,
  ],
};
const OWNER = Object.freeze({});
const STAYS = { "the bank": [BANK, -1, undefined], "an amount prompt": [true], "another chatbox": [229, OWNER, ELSE] };

for (const [name, talk] of Object.entries(TALKS)) {
  test(`${name}: continued by a player who has left, it does nothing`, async () => {
    const count = await boxes(talk);
    for (const [way, leave] of Object.entries(AWAY)) for (const settled of way === "a move" ? [true] : [false, true]) for (let i = 0; i < count; i++) await each(async (t) => {
      const label = `${way}${settled ? "" : " still under way"}, box ${i + 1} of ${count}`;
      const f = await atBox(t, talk, i), was = progress(f), had = items(f), packet = answer(f), said = f.said.length;
      await leave(f);
      if (settled) h.ticks(f, way === "a move" ? 1 : SETTLE);
      await reply(f, packet);
      h.ticks(f, SETTLE);
      assert.ok(home(f), `${label}: away`);
      assertNothing(f, was, had, label, way === "a death");
      assert.deepEqual([h.shown(f), box(f)[0], f.said.slice(said)], [null, -1, []], label);
    });
  });

  test(`${name}: continued in a forced move, it does nothing, then or once it lands`, async () => {
    const count = await boxes(talk);
    for (let i = 0; i < count; i++) await each(async (t) => {
      const label = `box ${i + 1} of ${count}`, f = await atBox(t, talk, i), was = progress(f), had = items(f), packet = answer(f), said = f.said.length;
      carryOff(f);
      await reply(f, packet);
      h.ticks(f, FORCED_TICKS + 3);
      await reply(f, packet);
      h.ticks(f, 3);
      assertNothing(f, was, had, label);
      assert.deepEqual([h.shown(f), f.said.slice(said)], [null, []], label);
    });
  });

  test(`${name}: another click gives nothing`, async () => {
    const count = await boxes(talk);
    for (const [way, click] of Object.entries(CLICKS)) for (let i = 0; i < count; i++) await each(async (t) => {
      const f = await atBox(t, talk, i), was = progress(f), had = items(f), label = `${way}, box ${i + 1} of ${count}`;
      await click(f);
      h.ticks(f, 3);
      assertNothing(f, was, had, label);
    });
  });

  test(`${name}: continued by a player who has left the game, it does nothing`, async () => {
    const count = await boxes(talk);
    for (let i = 0; i < count; i++) await each(async (t) => {
      const f = await atBox(t, talk, i), was = progress(f), had = items(f), packet = answer(f), before = h.shown(f), label = `box ${i + 1} of ${count}`;
      queuedLogout(f);
      assert.equal(f.player.isRegistered(), false);
      await reply(f, packet);
      const now = h.shown(f);
      assert.ok(now === null || (now.who === before.who && now.text === before.text), `${label}: ${now?.text}`);
      h.ticks(f, 3);
      assertNothing(f, was, had, label);
      assert.equal(h.shown(f), null, label);
    });
  });

  test(`${name}: what opens over it ends it and stays`, async () => {
    const count = await boxes(talk);
    for (const [what, [open, look]] of Object.entries(OVER)) for (const wait of [0, 2]) for (let i = 0; i < count; i++) await each(async (t) => {
      const label = `${what} ${wait} ticks on, box ${i + 1} of ${count}`;
      const f = await atBox(t, talk, i), was = progress(f), had = items(f), packet = answer(f);
      open(f);
      h.ticks(f, wait);
      const said = f.said.length;
      await reply(f, packet);
      h.ticks(f, 3);
      assert.deepEqual(look(f), STAYS[what], label);
      assertNothing(f, was, had, label);
      assert.deepEqual(f.said.slice(said).filter(({ text }) => text !== ELSE), [], label);
    });
  });
}

/** Prince Brand's menu offers another topic, which plays on the next tick. */
const ANOTHER = { ...BRAND, stage: 10, bits: BIT.MET, attributes: { "throne-of-miscellania:partner": 1 }, picks: ["[Random option]"] };
async function pickAnother(t) {
  const f = await begin(t, ANOTHER);
  readyToTeleport(f);
  for (let i = 0; i < 20 && h.shown(f)?.who !== "menu"; i++) await step(f);
  assert.equal(h.shown(f)?.who, "menu");
  await reply(f, answer(f));
  assert.equal(h.shown(f), null, "the menu is answered, and the next topic waits for the tick");
  return f;
}

test("Prince Brand's next topic plays on the tick after the pick, for a player still there", async (t) => {
  const f = await pickAnother(t);
  h.tick(f);
  assert.ok(["PLAYER", "Prince Brand"].includes(h.shown(f)?.who));
});

test("Prince Brand's next topic does not follow a player who has left", async () => {
  const leaving = { ...AWAY, "a forced move": carryOff, "a one-tile move": (f) => f.player.moveTo(f.player.getLocation().clone().add(1, 0)), "a walk": CLICKS["a one-tile walk"], "a logout": queuedLogout };
  for (const [way, leave] of Object.entries(leaving)) await each(async (t) => {
    const f = await pickAnother(t), was = progress(f), said = f.said.length;
    await leave(f);
    h.ticks(f, SETTLE);
    assert.deepEqual([h.shown(f), f.said.slice(said), progress(f)], [null, [], was], way);
  });
});

test("Prince Brand's next topic does not replace what opens before it", async () => {
  for (const [what, [open, look]] of Object.entries(OVER)) await each(async (t) => {
    const f = await pickAnother(t), said = f.said.length;
    open(f);
    h.ticks(f, 4);
    assert.deepEqual(look(f), STAYS[what], what);
    assert.deepEqual(f.said.slice(said).filter(({ text }) => text !== ELSE), [], what);
  });
});
