// Run after `yarn build`: node --test tests/throne-of-miscellania-talks-left.test.cjs
// Throne of Miscellania's talks, broken off at every box by a player who dies, teleports, is moved, is carried off, clicks elsewhere,
// logs out or has something else opened over the chat: what was still open then moves nothing on, gives nothing and says nothing.
// Ours: no public recording continues such a line.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, AWAY, CLICKS, home, logout, each, box, setup, begin, answer, step, items, progress, TALKS } = require("./helpers/throne-of-miscellania.cjs");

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
/** Nothing gained; a death can lose what was held. */
function assertNothing(f, was, had, label) {
  assert.deepEqual(progress(f), was, label);
  items(f).forEach((count, i) => assert.ok(count <= had[i], `${label}: item ${i}`));
}
async function reply(f, packet) {
  await f.connection.dispatch([packet]);
  f.connection.processTurnPackets();
}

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
      assertNothing(f, was, had, label);
      assert.deepEqual([h.shown(f), box(f)[0], f.said.slice(said)], [null, -1, []], label);
    });
  });

  test(`${name}: continued in a forced move, it does nothing, then or once it lands`, async () => {
    const count = await boxes(talk);
    for (let i = 0; i < count; i++) await each(async (t) => {
      const label = `box ${i + 1} of ${count}`, { ForceMovement, ForceMovementTask, Location, TaskManager } = h.core;
      const f = await atBox(t, talk, i), was = progress(f), had = items(f), packet = answer(f), said = f.said.length;
      TaskManager.submit(new ForceMovementTask(f.player, FORCED_TICKS, new ForceMovement(f.player.getLocation().clone(), new Location(0, 0, 0), 0, 60, 2, -1)));
      assert.ok(f.player.getForceMovement());
      await reply(f, packet);
      h.ticks(f, SETTLE);
      assertNothing(f, was, had, label);
      assert.deepEqual([h.shown(f), box(f)[0], f.said.slice(said)], [null, -1, []], label);
    });
  });

  test(`${name}: another click or a logout gives nothing`, async () => {
    const count = await boxes(talk);
    for (const [way, click] of Object.entries({ ...CLICKS, "a logout": logout })) for (let i = 0; i < count; i++) await each(async (t) => {
      const f = await atBox(t, talk, i), was = progress(f), had = items(f);
      await click(f);
      h.ticks(f, 5);
      assertNothing(f, was, had, `${way}, box ${i + 1} of ${count}`);
    });
  });

  test(`${name}: what opens over it ends it and stays`, async () => {
    const count = await boxes(talk);
    const over = {
      "the bank": [(f) => f.player.getBank(0).open(), (f) => assert.equal(f.player.getInterfaceId(), BANK)],
      "an amount prompt": [
        (f) => { f.player.setEnteredAmountAction({ execute() {} }); f.player.getPacketSender().sendEnterAmountPrompt("How many?"); },
        (f) => assert.ok(f.player.getPacketSender().hasInputPrompt()),
      ],
      "another chatbox": [
        (f) => f.player.getDialogueManager().startDialogues(new h.core.DialogueChainBuilder().add(new h.core.StatementDialogue(0, ELSE))), () => {},
      ],
    };
    for (const [what, [open, assertOpen]] of Object.entries(over)) for (const wait of [0, 2]) for (let i = 0; i < count; i++) await each(async (t) => {
      const label = `${what} ${wait} ticks on, box ${i + 1} of ${count}`;
      const f = await atBox(t, talk, i), was = progress(f), had = items(f), packet = answer(f);
      open(f);
      h.ticks(f, wait);
      const said = f.said.length;
      await reply(f, packet);
      h.ticks(f, 3);
      assertOpen(f);
      assert.deepEqual([progress(f), items(f)], [was, had], label);
      assert.deepEqual(f.said.slice(said).filter(({ text }) => text !== ELSE), [], label);
    });
  });
}
