// Run after `yarn build`: node --test tests/wanted-stages.test.cjs
// Which line of Wanted!'s talks moves what, as the public recording 2223ad18 has it (docs/quests/wanted/README.md): varp 571's fields change
// on the tick of that line, not as the talk opens or at the menu before it. Left before the line, the talk can be had again.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, setup, TALKS, S, begin, until, stand, varbit, pack, ESSENCE, COMMORB, DAQUARIUS } = require("./helpers/wanted-talks.cjs");

before(setup);
after(() => h.teardown());

const MAIN = 1051, INTEL = 1053, CONTACTED = 1054, HINT = 1055, PRICE = 1056, TOLD = 1058;
/** talk -> [picks, the lines that move something: [line, varbit, before, after, stage after]], ticks of the recording. */
const LIVE = {
  "Amik, the squireship": [["No, not right now..."], [["You are a strange one", MAIN, 3, 4, S.DECLINED]]], // 440
  "Tiffy, the crisis": [["Ask about the Wanted! Quest"], [["You know... Is all this back and forth", MAIN, 4, 5, S.CRISIS]]], // 508
  "Amik, deputised": [["Sure, I'll help you!"], [["Very well then; In the name of King Valence", MAIN, 5, 6, S.MISSION]]], // 642
  "Tiffy, the orb bought": [["Ask about the Wanted! Quest", "Buy One", "YES", "YES"], [ // 732, 768
    ["Well old ", MAIN, 6, 7, S.MISSION], ["Here, take this Communications Orb", MAIN, 7, 8, S.COMMORB]]],
  "Savant, first": [["Current Assignment"], [["Well, hello!", CONTACTED, 0, 1, S.CONTACTED], ["No, that would take far too long", INTEL, 0, 1, S.CONTACTED]]], // 794, 844
  "Daquarius, first": [[], [["Understood.", HINT, 0, 1, S.DAQUARIUS]]], // 1245
  "Daquarius, after a kill": [[], [["Yes, it is, but back to the task at hand", TOLD, 0, 1, S.FUR]]], // 1341
  "the mage, first": [["Solus Dellagar."], [["Twenty parts of rune essence is my price", PRICE, 0, 1, S.MAGE_DEAL]]], // 1565
  "the mage, paid": [["Solus Dellagar."], [["I have your essences right here", PRICE, 1, 2, S.MAGE_DEAL], ["Wow, that's some good thinking", MAIN, 8, 9, S.EAST]]], // 1592, 1636
};
const ALL = [MAIN, INTEL, CONTACTED, HINT, PRICE, TOLD];
const fields = (f) => Object.fromEntries(ALL.map((id) => [id, varbit(f, id)]));
/** At the start of a talk, with the varbits of what is saved. */
async function open(name) {
  const talk = TALKS[name], paid = name === "the mage, paid" ? { "wanted:zammy-mage-hint": 1 } : {};
  return begin({ ...talk, attributes: { ...talk.attributes, ...paid }, async before(f) { h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player }); await talk.before?.(f); } });
}
const orders = new Map();
/** Whether the line after the `i`th of this talk starts with `text`, from one walk through it. */
async function nextIs(text, name, picks, i) {
  if (!orders.has(name)) {
    const f = await open(name), queue = [...picks], lines = [];
    for (let n = 0; n < 90 && h.shown(f); n++) {
      lines.push(h.shown(f).text);
      if (h.shown(f).who !== "menu") await h.continueLine(f);
      else if (queue.length) await h.choose(f, queue.shift());
      else break;
    }
    f.leave();
    orders.set(name, lines);
  }
  return orders.get(name)[i + 1]?.startsWith(text);
}
for (const [name, [picks, moves]] of Object.entries(LIVE)) test(`the varbits move on their recorded lines: ${name}`, async (t) => {
  for (let read = moves.length; read >= 0; read--) {
    // `read` of the lines are read; then the talk is walked away from at the line before the next.
    const f = await open(name), queue = [...picks], due = fields(f), rest = [...moves];
    t.after(() => f.leave());
    let stage = h.stage(f);
    for (let i = 0; i < 90 && h.shown(f); i++) {
      const shown = h.shown(f), [line, id, from, to, after] = rest[0] ?? [];
      if (line && shown.text.startsWith(line)) {
        if (moves.length - rest.length === read) assert.fail(`"${line}" was not to be reached`);
        assert.equal(due[id], from);
        due[id] = to;
        stage = after;
        rest.shift();
      }
      assert.deepEqual([fields(f), h.stage(f)], [due, stage], shown.text);
      if (moves.length - rest.length === read && rest.length && await nextIs(rest[0][0], name, picks, i)) break;
      if (shown.who === "menu") await h.choose(f, queue.shift());
      else await h.continueLine(f);
    }
    f.player.closeInterruptibleInterfaces();
    h.ticks(f, 3);
    assert.deepEqual([fields(f), h.stage(f), moves.length - rest.length], [due, stage, read]);
  }
});
test("the twenty essences go with the line that offers them, and gone from the pack they end the talk", async (t) => {
  const f = await begin(TALKS["the mage, paid"]);
  t.after(() => f.leave());
  await until(f, "I do indeed.", ["Solus Dellagar."]);
  assert.ok(pack(f).includes(`${ESSENCE} x1`));
  await h.continueLine(f);
  assert.ok(!pack(f).some((item) => item.startsWith(`${ESSENCE} `)));
  const g = await begin(TALKS["the mage, paid"]);
  t.after(() => g.leave());
  await until(g, "I do indeed.", ["Solus Dellagar."]);
  g.player.getInventory().deleteNumber(ESSENCE, 1);
  await h.continueLine(g);
  h.ticks(g, 3);
  assert.ok(!/East|Certainly/.test(h.shown(g)?.text ?? ""));
  assert.deepEqual([h.stage(g), pack(g).filter((item) => item === `${ESSENCE} x1`).length], [S.MAGE_DEAL, 19]);
});

test("the Black Knight's death counts once Daquarius's Stop! is continued, as recorded; left unread, another can be killed", async (t) => {
  const f = stand({ stage: S.DAQUARIUS, items: [COMMORB], attributes: { "wanted:daquarius-hint": 1 } });
  t.after(() => f.leave());
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  const kill = () => {
    const knight = h.spawn(f, 516, [2997, 3375, 0]);
    h.PM.emitNpcDeath({ killer: f.player, npc: knight, npcId: 516, location: { x: 2997, y: 3375, z: 0 } });
    h.tick(f);
  };
  kill();
  assert.match(h.shown(f).text, /^Stop! I will tell you what you want!/);
  assert.equal(varbit(f, HINT), 1);
  f.player.closeInterruptibleInterfaces();
  h.ticks(f, 3);
  assert.equal(varbit(f, HINT), 1);
  kill();
  await h.continueLine(f);
  assert.equal(varbit(f, HINT), 2);
  assert.equal(h.shown(f), null);
  kill();
  assert.equal(h.shown(f), null, "he says it once");
  f.player.moveTo(new h.core.Location(2996, 3373, 0));
  await h.talk(f, require("./helpers/wanted-talks.cjs").partners.get(DAQUARIUS));
  await until(f, "Okay Daquarius, you tell me the whereabouts");
});

test("started and asked at once, Tiffy gives his whole plan, and Sir Amik offers the squireship on the first visit", async (t) => {
  const { JOBS, ASK, TIFFY, AMIK, partners, answer } = require("./helpers/wanted-talks.cjs");
  const f = stand({ stage: 0 }), lines = [];
  t.after(() => f.leave());
  await h.talk(f, partners.get(TIFFY));
  const read = async (picks) => {
    const queue = [...picks];
    for (let i = 0; i < 90 && h.shown(f) && (h.shown(f).who !== "menu" || queue.length); i++) {
      lines.push([h.shown(f).text, varbit(f, MAIN)]);
      await answer(f, h.shown(f).who === "menu" ? queue.shift() : undefined);
    }
  };
  await read([JOBS, "Yes.", ASK]);
  // 2223ad18, ticks 268-290; 714ad099 has the same lines.
  const from = lines.findIndex(([text]) => text.startsWith("I guess..."));
  assert.deepEqual(lines.slice(from).map(([text, value]) => [text.slice(0, 40), value]), [
    ["I guess... I don't really like blindly following orders though...".slice(0, 40), 2],
    ["Ask about the Wanted! Quest|Ask about buying armour|Can I switch respawns, please?".slice(0, 40), 2],
    ["So what exactly do you want me to do?", 2],
    ["Well now, it's really very simple. I want you to go to Sir Amik".slice(0, 40), 2],
    ["He will then offer you to join as a squire; You will then".slice(0, 40), 2],
    ["Okaaaay....", 3],
    ["If you run into any problems with that, come and see me.".slice(0, 40), 3],
  ]);
  const topics = "How will all that help?|Do I really have to quit the Temple Knights?|What am I supposed to be doing again?";
  assert.equal(h.shown(f).text, topics);
  await read(["Do I really have to quit the Temple Knights?"]);
  assert.equal(h.shown(f).who, "menu", "his other answers lead on");
  await h.talk(f, partners.get(AMIK));
  h.tick(f);
  await until(f, "You are a strange one", ["No, not right now..."]);
  assert.deepEqual([h.stage(f), varbit(f, MAIN)], [S.DECLINED, 4]);
});

test("Amik knows nothing of a plan the player has not heard out from Tiffy", async (t) => {
  const f = await begin(TALKS["Tiffy, the offer"]);
  t.after(() => f.leave());
  await until(f, "I'm still up for joining", ["Yes.", "Yes"]);
  assert.equal(varbit(f, MAIN), 1);
  f.player.closeInterruptibleInterfaces();
  await h.talk(f, require("./helpers/wanted-talks.cjs").partners.get(require("./helpers/wanted-talks.cjs").AMIK));
  await until(f, "Aaaaawwwww...");
  await h.continueLine(f);
  h.ticks(f, 2);
  assert.deepEqual([h.shown(f), h.stage(f)], [null, S.STARTED]);
});

test("Savant's call from Canifis starts the hunt on its own line; left before it, she calls again", async (t) => {
  const { CANIFIS, orb, LUMBRIDGE } = require("./helpers/wanted-talks.cjs"), MISSION_CANIFIS = 1065, LINE = "So I should try a scan here in Canifis?";
  const f = stand({ stage: S.EAST, items: [COMMORB] });
  t.after(() => f.leave());
  const enter = () => {
    f.player.moveTo(new h.core.Location(...LUMBRIDGE));
    h.ticks(f, 3);
    f.player.moveTo(new h.core.Location(...CANIFIS));
    for (let i = 0; i < 6 && !h.shown(f); i++) h.tick(f);
  };
  const upTo = async (last) => {
    for (let i = 0; i < 90; i++) {
      assert.ok(h.shown(f), "she calls");
      const { text } = h.shown(f);
      if (text === last) return;
      assert.deepEqual([h.stage(f), varbit(f, MISSION_CANIFIS), varbit(f, MAIN)], [S.EAST, 0, 9], text);
      if (last === null && i === 2) return;
      await h.continueLine(f);
    }
    assert.fail(`never "${last}"`);
  };
  enter();
  await upTo(null);
  f.player.moveTo(new h.core.Location(...LUMBRIDGE));
  h.ticks(f, 4);
  assert.deepEqual([h.shown(f), h.stage(f)], [null, S.EAST]);
  enter();
  await upTo(null);
  f.player.closeInterruptibleInterfaces();
  h.ticks(f, 3);
  await orb("Scan")(f);
  h.ticks(f, 3);
  await upTo(LINE);
  assert.deepEqual([h.stage(f), varbit(f, MISSION_CANIFIS), varbit(f, MAIN)], [S.HUNT, 1, 9]);
  assert.equal(f.player.getAttribute("quest.wanted.mission"), 1);
});
