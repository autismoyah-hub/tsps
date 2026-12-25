// Run after `yarn build`: node --test tests/at-first-light-displaced.test.cjs
// At First Light's talks with another chatbox opened over them, whatever its kind: the talk is over and moves nothing on, also when
// that box is continued on the very tick it opened, and the box is left as it is. Ours: no public recording shows it.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const {
  h, setup, progress, chat, begin, answer, TALKS, OTHERS, continueOf, ELSE, walkThrough, nothingMore, LUMBRIDGE,
} = require("./helpers/at-first-light.cjs");

before(setup);
after(() => h.teardown());

/** The box's continue, read before the tick's tasks have run: the same tick as whatever came before it. */
async function continueNow(f, group, childIndex = -1) {
  await f.connection.dispatch([{ type: "dialogue_continue", widgetId: group === 219 ? h.core.MultiChatboxPrompt.OPTIONS_WIDGET_ID : continueOf[group], childIndex }]);
  f.connection.processTurnPackets();
}
/** Between them they have the quest's six message boxes that something follows. */
const DISPLACED = ["Verity, first", "Wolf, first", "Fox's poultice", "Atza, first", "Atza's pile", "Verity's report", "the bed repaired", "the bed, without catspeak", "Apatura, the end"];

for (const [kind, [group, open]] of Object.entries(OTHERS)) {
  for (const name of DISPLACED) {
    test(`${kind} opened over the talk ends it and stays: ${name}`, async () => {
      await walkThrough(TALKS[name], async (f) => {
        const was = progress(f);
        open(f.player);
        const said = f.said.length;
        h.ticks(f, 8);
        assert.equal(chat(f), group, "still up");
        assert.deepEqual(progress(f), was);
        assert.deepEqual(f.said.slice(said).filter(({ text }) => text !== ELSE && !/^One\|Two$/.test(text)), []);
      });
    });
    if (group === 219) continue;
    test(`${kind} opened over the talk and continued on the same tick moves nothing on: ${name}`, async () => {
      await walkThrough(TALKS[name], async (f) => {
        const was = progress(f), said = f.said.length;
        open(f.player);
        await continueNow(f, group);
        await nothingMore(f, was, said);
      });
    });
  }
}

const SECOND = "And something more.";
for (const name of DISPLACED) for (const [when, wait] of [["on the same tick", 0], ["ticks later", 3]]) {
  test(`another feature's menu over the talk still answers, ${when}: ${name}`, async () => {
    await walkThrough(TALKS[name], async (f) => {
      const was = progress(f), picked = [];
      h.PM.createApi("AtFirstLightOtherMenu").sendMultiChatboxPrompt(f.player, ELSE, "One", () => picked.push("One"), "Two", () => picked.push("Two"));
      h.ticks(f, wait);
      const said = f.said.length;
      await continueNow(f, 219, 2);
      assert.deepEqual(picked, ["Two"]);
      await nothingMore(f, was, said);
    });
  });
  test(`another feature's dialogue over the talk goes on to its second line, ${when}: ${name}`, async () => {
    await walkThrough(TALKS[name], async (f) => {
      const was = progress(f), { DialogueChainBuilder, StatementDialogue } = h.core;
      f.player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(new StatementDialogue(0, ELSE), new StatementDialogue(1, SECOND)));
      h.ticks(f, wait);
      await continueNow(f, 229);
      assert.equal(h.shown(f)?.text, SECOND);
      h.ticks(f, 8);
      assert.deepEqual([h.shown(f)?.text, chat(f)], [SECOND, 229], "still up");
      assert.deepEqual(progress(f), was);
    });
  });
}

for (const name of DISPLACED) test(`another feature's own box, continued over the talk on the same tick, moves nothing on and is left to it: ${name}`, async () => {
  await walkThrough(TALKS[name], async (f) => {
    // What follows a talk's last box is the engine's own end of a chain, which closes every interface.
    if (/^(Wolf hands you|Fox gives you a fur sample|You check the cat's bed)/.test(h.shown(f).text)) return;
    const was = progress(f), owner = {}, sender = f.player.getPacketSender();
    sender.withChatboxOwner(owner, () => h.core.StatementDialogue.send(f.player, ELSE));
    const said = f.said.length;
    await continueNow(f, 229);
    h.ticks(f, 8);
    assert.deepEqual([chat(f), sender.getChatboxOwner() === owner], [229, true]);
    assert.deepEqual(progress(f), was);
    assert.deepEqual(f.said.slice(said), []);
  });
});

// Atza's pile, waiting without a box while the player builds: the same, on each tick of both pauses.
const PAUSED = { "a move": null, "a forced movement": null, ...OTHERS };
for (const [way, other] of Object.entries(PAUSED)) for (const [round, line] of [["first", /^Well, he actually got attacked/], ["second", /^Oh he'll be alright/]]) for (const waited of [0, 1]) {
  test(`${way} ${waited} ticks into the ${round} pause at Atza's pile ends the talk there`, async (t) => {
    const f = await begin(TALKS["Atza's pile"]);
    t.after(() => f.leave());
    for (let i = 0; i < 20 && !line.test(h.shown(f)?.text ?? ""); i++) await answer(f);
    await continueNow(f, 217);
    h.ticks(f, waited);
    assert.equal(chat(f), -1, "the pause has begun");
    const was = progress(f), said = f.said.length;
    if (other) other[1](f.player);
    else if (way === "a move") f.player.moveTo(new h.core.Location(...LUMBRIDGE));
    else f.player.setForceMovement(new h.core.ForceMovement(f.player.getLocation().clone(), new h.core.Location(0, 2), 0, 60, 0, 819));
    h.ticks(f, 8);
    f.player.setForceMovement(null);
    assert.equal(chat(f), other ? other[0] : -1, "what was opened stays");
    assert.deepEqual(progress(f), was);
    assert.deepEqual(f.said.slice(said).filter(({ text }) => text !== ELSE && text !== "One|Two"), []);
  });
}
