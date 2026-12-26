// Run after `yarn build`: node --test tests/tail-of-two-cats-lines.test.cjs
// The chatheads and line breaks of A Tail of Two Cats' talks: rsprox.com dee90af81a064f0c9aef3eb9bf6127e5 (t16610-16705,
// t16726-16812, t17444-17530, t17579-17661, t17772-17882) and 91ccd60ef3f64047adcb3029131b470a (t501-508, t738-763), revision 243.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const { h, ITEM, NPC, REGIONS, actor } = require("./tail-of-two-cats-harness.cjs");
const LINES = require("../plugins/quests/tailoftwocats/data/lines.json");
before(() => h.setup(REGIONS));
after(() => h.teardown());

/** Plays the whole talk; every line as [chat animation, words with their breaks, whose head]. */
async function play(f, npc, picks = [], until = null) {
  const at = f.player.getLocation(), queue = [...picks], lines = [];
  f.npc = h.spawn(f, npc, [at.getX() + 1, at.getY(), at.getZ()]);
  f.npc.getMovementQueue().setBlockMovement(true);
  await h.talk(f, f.npc);
  for (let i = 0; i < 90; i++) {
    const line = h.shown(f);
    if (!line) {
      h.ticks(f, 2);
      if (!h.shown(f)) return lines;
      continue;
    }
    if (line.who === "menu") {
      if (!queue.length) return lines;
      await h.choose(f, queue.shift());
      continue;
    }
    const current = f.player.getDialogueManager().getCurrent();
    if (["PlayerDialogue", "NpcDialogue"].includes(current.constructor.name)) lines.push([f.heads.at(-1), current.getText(), line.who, line.npcId]);
    if (until && line.text.startsWith(until)) return lines;
    await h.continueLine(f);
  }
  return assert.fail("the talk never ends");
}
const named = (f, text) => text.replace("[player name]", h.core.Misc.formatText?.(f.player.getUsername()) ?? f.player.getUsername());
const plain = (text) => text.replaceAll("<br>", " ").toLowerCase();

for (const [name, variants, stage, npc, picks, options] of [
  ["Unferth's first talk", ["starting-out"], 0, NPC.UNFERTH, ["Yes."]],
  ["Hild's", ["starting-out-talking-to-hild", "starting-out-talking-to-hild-again-before-enchanting-the-amulet"], 1, NPC.HILD, [], { amulet: ITEM.AMULET, items: [[ITEM.DEATH_RUNE, 5]] }],
  ["Bob found", ["finding-bob"], 2, NPC.BOB, []],
  ["Gertrude's", ["finding-bob-talking-to-gertrude"], 3, NPC.GERTRUDE, ["Ask about Bob's parents."]],
  ["Reldo's", ["finding-bob-talking-to-reldo"], 4, NPC.RELDO, ["I have a cat related question."]],
  ["Unferth's last", ["back-to-bob-returning-to-unferth"], 60, NPC.UNFERTH, []],
]) {
  test(`${name} talk: every head, break and cat as recorded`, async (t) => {
    const f = actor(t, stage, options);
    const lines = (await play(f, npc, picks)).filter(([, text]) => !text.startsWith("Hello there, ")); // Reldo's usual greeting
    const recorded = variants.flatMap((variant) => LINES[variant]);
    assert.deepEqual(lines.map(([head, text]) => [head, plain(text)]), recorded.map(([head, text]) => [head, plain(named(f, text))]));
    for (const [index, [, text]] of recorded.entries()) if (!text.includes("[player name]")) assert.equal(lines[index][1], text);
    const cat = lines.filter(([, , who]) => who === "Hell-kitten");
    assert.ok(cat.length > 0 && cat.every(([, , , id]) => id === NPC.HELL_KITTEN), "the cat is the player's own");
    assert.ok(lines.every(([, , who]) => who !== "Cat"));
    for (const [, , who, id] of lines) if (who === "Bob") assert.equal(id, NPC.BOB);
  });
}

test("Bob back from his holiday: his own head", async (t) => {
  const f = actor(t, 50);
  const lines = await play(f, NPC.BOB, [], "Wonderful!");
  assert.deepEqual(lines.map(([head, text]) => [head, text]), LINES["back-to-bob"].slice(0, 2));
  assert.equal(lines[1][3], NPC.BOB);
});
