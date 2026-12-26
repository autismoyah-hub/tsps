// Run after `yarn build`: node --test tests/tail-of-two-cats-talks.test.cjs
// A Tail of Two Cats: a line, box or menu left open goes on to nothing once its player is out of the talk.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const { h, NPC, REGIONS, actor, talkTo, group, kept, WAYS_OUT, WINDOWS } = require("./tail-of-two-cats-harness.cjs");

const hookErrors = [], { error } = console;
before(async () => {
  console.error = (...args) => {
    if (/hook failed|failed \(/.test(String(args[0]))) hookErrors.push(args.map(String).join(" "));
    error(...args);
  };
  await h.setup(REGIONS);
});
after(() => {
  h.teardown();
  console.error = error;
  assert.deepEqual(hookErrors, []);
});

/** Every box whose Continue moves the quest on: { stage, npc, the line before }. */
const BOXES = {
  "Bob's kittenhood (20)": { stage: 2, npc: NPC.BOB, shows: "Nothing! The furthest back I can remember" },
  "Robert the Strong, to Gertrude (25)": { stage: 3, npc: NPC.GERTRUDE, shows: "Hmm... Gertrude, do you know anything" },
  "\"Bob?!\", to Reldo (30)": { stage: 4, npc: NPC.RELDO, shows: "Bob?!" },
  "the Devourer, to Bob (35)": { stage: 5, npc: NPC.BOB, shows: "Well no... I was hypnotised!" },
  "\"We can't let Bob see him like this!\" (50)": { stage: 20, npc: NPC.UNFERTH, shows: "We can't let Bob see him like this!" },
  "the package under the bed (70)": { stage: 60, npc: NPC.UNFERTH, shows: "Before you go, I found the strangest thing." },
};
async function up(t, { stage, npc, shows }) {
  const f = actor(t, stage);
  await talkTo(f, npc, shows);
  return f;
}

for (const [name, box] of Object.entries(BOXES)) {
  test(`${name}: goes on for a player who stays`, async (t) => {
    const f = await up(t, box);
    await h.continueLine(f);
    assert.ok(h.stage(f) > box.stage);
  });

  test(`${name}: continued by a player taken out of it, nothing goes on`, async (t) => {
    for (const [how, leave] of Object.entries(WAYS_OUT)) for (const wait of [0, 2]) {
      const f = await up(t, box), was = kept(f), what = `${how}, ${wait ? "two ticks later" : "in the same tick"}`;
      leave(f);
      if (wait) h.ticks(f, wait);
      if (h.shown(f)) await h.continueLine(f);
      h.tick(f);
      assert.equal(h.shown(f), null, `${what}: no line or menu follows`);
      assert.ok(!f.player.getDialogueManager().isActive(), `${what}: no talk is left`);
      assert.equal(kept(f), was, what);
    }
  });

  test(`${name}: a window opened over it ends it and stays open`, async (t) => {
    for (const [window, [open, isUp]] of Object.entries(WINDOWS)) {
      const f = await up(t, box), was = kept(f);
      open(f);
      h.ticks(f, 2);
      assert.deepEqual([isUp(f), h.shown(f), f.player.getDialogueManager().isActive()], [true, null, false], window);
      assert.equal(kept(f), was, window);
    }
  });
}

test("another box in a talk's place stays, and its Continue is its own", async (t) => {
  const { DialogueChainBuilder, StatementDialogue, ActionDialogue } = h.core;
  for (const [name, box] of Object.entries(BOXES)) {
    const f = await up(t, box), was = kept(f);
    let went = 0;
    f.player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(new StatementDialogue(0, "Another box."))
      .add(new ActionDialogue(1, { execute() { went++; f.player.getPacketSender().sendInterfaceRemoval(); } })));
    h.ticks(f, 2);
    assert.equal(h.shown(f)?.text, "Another box.", name);
    await h.continueLine(f);
    h.tick(f);
    assert.deepEqual([went, h.shown(f), kept(f)], [1, null, was], name);
  }
});

const PICKER = 140, NURSE = (PICKER << 16) | 2;
const pickNurse = (f) => f.connection.dispatch([{ type: "dialogue_continue", widgetId: NURSE, childIndex: -1 }]);
const openPicker = async (t) => {
  const f = actor(t, 30);
  await talkTo(f, NPC.APOTHECARY, "Easy, make sure", ["Talk about A Tail of Two Cats."]);
  await h.continueLine(f);
  assert.equal(group(f), PICKER);
  return f;
};
test("the Apothecary's hats stay up for a player who stays, and give the one picked", async (t) => {
  const f = await openPicker(t);
  h.ticks(f, 5);
  assert.equal(group(f), PICKER);
  await pickNurse(f);
  h.tick(f);
  assert.equal(h.stage(f), 40);
});
test("the Apothecary's hats give nothing to a player taken away from them", async (t) => {
  for (const [how, leave] of Object.entries(WAYS_OUT)) {
    const f = await openPicker(t), was = kept(f);
    leave(f);
    h.ticks(f, 2);
    await pickNurse(f);
    h.ticks(f, 2);
    assert.deepEqual([kept(f), group(f)], [was, -1], how);
  }
});
