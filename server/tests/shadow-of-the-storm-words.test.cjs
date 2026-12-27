// Run after `yarn build`: node --test tests/shadow-of-the-storm-words.test.cjs
//
// Lines and chat heads as rev 243 normal-world recordings 6fda120df59944eb819955286a075c63 and db1de8c79abf40dcbc4a6e81251646b3
// send them: every line both we and they say, against tests/fixtures/shadow-of-the-storm-heads.json, read from the packets.
process.env.DISABLE_PLAYER_BOTS = "1";
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const X = require("./helpers/shadow-of-the-storm.cjs");
const { h, S, BIT, ALL_ARRIVED, NPC, ROOM, DOWN, AL_KHARID, tick, each, actor, talkTo, itemOption, speaks } = X;
/** speaker -> words as the client was sent them, "[N]" for the player's name -> head animation. */
const RECORDED = require("./fixtures/shadow-of-the-storm-heads.json");

/** The incantation both recordings drew (varbits 1373-1377 at 0, 3, 1, 4, 2). */
const BOOK_ORDER = ["Caldar", "Camerinthum", "Nahudu", "Tarren", "Agrith-Naar"], DENATH_ORDER = [...BOOK_ORDER].reverse();
const PACKED = [0, 3, 1, 4, 2].reduce((sum, word, index) => sum | (word << (index * 3)), 0);

const { Appearance } = require("../dist/game/model/Appearance");
const { DialogueExpression } = require("../dist/game/model/dialogues/DialogueExpression");

let I;
before(async () => { ({ I } = await X.setup()); });
after(() => h.PM.emitServerShutdown({}));

const SWORD = () => [I.SILVERLIGHT_2], BOOK = () => [I.SILVERLIGHT_2, I.DEMONIC_TOME, I.DEMONIC_SIGIL], SIGIL = () => [I.DEMONIC_SIGIL, I.SILVERLIGHT_2];
const BLACK = () => [["CAPE_SLOT", I.BLACK_CAPE], ["BODY_SLOT", I.BLACK_DESERT_SHIRT], ["LEG_SLOT", I.BLACK_DESERT_ROBE]];
const LEFT = BIT.DENATH | BIT.TANYA;
const chant = (f) => itemOption(f, I.DEMONIC_SIGIL, "Chant");
/** Every talk both recordings hold a part of: the player's state, how it opens, and a chant's words. */
const TALKS = [
  [{ at: AL_KHARID, items: SWORD }, talkTo(NPC.REEN_AK)],
  [{ stage: S.STARTED, items: SWORD }, talkTo(NPC.BADDEN)],
  [{ stage: S.INFILTRATE, at: DOWN, items: SWORD, worn: BLACK }, talkTo(NPC.DAVE_PORTAL)],
  [{ stage: S.IN_GROUP, at: ROOM }, talkTo("DENATH")],
  [{ stage: S.DENATH, at: ROOM }, talkTo("DENATH")],
  [{ stage: S.DENATH, at: ROOM }, talkTo("JENNIFER_2")],
  [{ stage: S.DENATH, at: ROOM }, talkTo("MATTHEW")],
  [{ stage: S.MATTHEW }, talkTo(NPC.GOLEM)],
  [{ stage: S.GOLEM, at: ROOM, items: BOOK }, talkTo("MATTHEW")],
  [{ stage: S.BOOK, at: ROOM, items: BOOK }, talkTo("MATTHEW")],
  [{ stage: S.RITUAL, at: ROOM, items: SIGIL }, talkTo("DENATH")],
  [{ stage: S.RITUAL, at: ROOM, items: SIGIL }, chant, DENATH_ORDER],
  [{ stage: S.PREPARE, at: DOWN, helpers: LEFT }, talkTo(NPC.DAVE_PASSAGE)],
  [{ stage: S.PREPARE, items: SIGIL, helpers: LEFT }, talkTo(NPC.BADDEN)],
  [{ stage: S.PREPARE, items: SIGIL, helpers: LEFT }, talkTo(NPC.REEN_UZER)],
  [{ stage: S.PREPARE, items: SIGIL, helpers: LEFT }, talkTo(NPC.GOLEM)],
  [{ stage: S.PREPARE, items: SIGIL, helpers: LEFT | BIT.REFUSED | BIT.REPROGRAMMED }, talkTo(NPC.GOLEM)],
  [{ stage: S.PREPARE, at: ROOM, items: SIGIL, helpers: ALL_ARRIVED }, talkTo("MATTHEW")],
  [{ stage: S.READY, at: [2720, 4903, 2], items: SIGIL, helpers: ALL_ARRIVED }, chant, BOOK_ORDER],
];

test("every recorded line we say has its recorded words and head", async () => {
  const heard = new Map();
  // Each talk five times over, a menu's least taken option each time.
  for (const [who, open, words] of TALKS) for (let round = 0, counts = {}; round < (words ? 1 : 5); round++) await each(async (t) => {
    const f = actor(t, { ...who, attributes: { [X.WORDS]: PACKED } });
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
    tick(f, 2);
    const order = words && [...words], name = f.player.getDisplayName();
    await open(f);
    for (let i = 0, idle = 0, menus = 0; i < 260 && idle < 45; i++) {
      const line = speaks(f);
      if (!line) { idle++; tick(f); continue; }
      idle = 0;
      if (line.who === "menu") {
        const options = line.text.split("|"), times = (o) => counts[line.title + o] ?? 0;
        if (++menus > 12) break;
        const pick = order?.length ? order.shift() : options.reduce((least, o) => (times(o) < times(least) ? o : least));
        counts[line.title + pick] = times(pick) + 1;
        await h.choose(f, pick);
        continue;
      }
      if (/Dialogue$/.test(line.who)) { await h.continueLine(f); continue; } // a box: no head
      const animation = f.calls.findLast((c) => c.name === "sendInterfaceAnimation" && [(231 << 16) | 2, (217 << 16) | 2].includes(c.args[0])).args[1];
      const key = `${line.who === "PLAYER" ? "player" : line.who}|${line.text.split(name).join("[N]")}`;
      if (!heard.has(key)) heard.set(key, new Set());
      heard.get(key).add(Number(animation));
      await h.continueLine(f);
    }
  });
  const missing = [], wrong = [];
  let right = 0;
  for (const [speaker, lines] of Object.entries(RECORDED)) for (const [words, head] of Object.entries(lines)) {
    const got = heard.get(`${speaker}|${words}`);
    if (!got) missing.push(`${speaker}: ${words}`);
    else if (got.size !== 1 || !got.has(head)) wrong.push(`${speaker}: ${words} ${[...got]} not ${head}`);
    else right++;
  }
  assert.deepEqual(wrong, []);
  assert.deepEqual(missing, [], `${right} right`);
});

/** Has the talk, again when it ends, a menu's least taken option each time, until a line fits `match`: its words and head animation. */
async function headOf(f, open, match) {
  const asked = {};
  for (let i = 0, idle = 45; i < 400; i++) {
    const line = speaks(f);
    if (!line && idle >= 45) { idle = 0; await open(f); continue; }
    if (!line) { idle++; tick(f); continue; }
    idle = 0;
    if (line.who === "menu") {
      const pick = line.text.split("|").reduce((least, o) => ((asked[o] ?? 0) < (asked[least] ?? 0) ? o : least));
      asked[pick] = (asked[pick] ?? 0) + 1;
      await h.choose(f, pick);
      continue;
    }
    if (!/Dialogue$/.test(line.who) && match.test(line.text)) {
      return [line.text, Number(f.calls.findLast((c) => c.name === "sendInterfaceAnimation" && [(231 << 16) | 2, (217 << 16) | 2].includes(c.args[0])).args[1])];
    }
    await h.continueLine(f);
  }
  return null;
}

test("the words nobody recorded keep the default head: to a female character, and an incantation in another order", async () => {
  const DEFAULT = DialogueExpression.CALM.getExpression();
  const female = (f) => f.player.getAppearance().setLook(Appearance.GENDER, 1);
  const OTHER = [1, 4, 0, 3, 2].reduce((sum, word, index) => sum | (word << (index * 3)), 0);
  for (const [who, open, words, look = () => {}, match, recorded] of [
    [{ at: AL_KHARID, items: SWORD }, talkTo(NPC.REEN_AK), PACKED, female, /I have an urgent job for her\./, 576],
    [{ stage: S.INFILTRATE, at: DOWN, items: SWORD, worn: BLACK }, talkTo(NPC.DAVE_PORTAL), PACKED, female, /Can you vouch for her\?/, 555],
    [{ stage: S.INFILTRATE, at: DOWN, items: SWORD, worn: BLACK }, talkTo(NPC.DAVE_PORTAL), PACKED, female, /^Yeah! She's totally evil!/, 567],
    [{ stage: S.DENATH, at: ROOM }, talkTo("DENATH"), OTHER, undefined, /^Ignoramus!/, 616],
  ]) await each(async (t) => {
    const f = actor(t, { ...who, attributes: { [X.WORDS]: words } });
    look(f);
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
    tick(f, 2);
    const said = await headOf(f, open, match);
    assert.ok(said, `control: ${match} is said`);
    assert.notEqual(DEFAULT, recorded, "control");
    assert.equal(said[1], DEFAULT, said[0]);
  });
});

test("6fda t3277: without the dyed sword the demon line stands alone, and Matthew stalls", async () => {
  await each(async (t) => {
    const f = actor(t, { stage: S.GOLEM, at: ROOM, items: () => [I.DEMONIC_TOME] });
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
    tick(f, 2);
    await talkTo("MATTHEW")(f);
    for (let i = 0; i < 40 && speaks(f); i++) await h.continueLine(f);
    const said = f.said.map((l) => l.text);
    assert.ok(said.includes("Don't worry. I'm here to kill the demon!"), said.join("\n"));
    assert.ok(!said.some((text) => /This is the demon-slaying sword/.test(text)));
  });
});

test("db1d t14256: an empty row between Matthew's '*gulp*' and 'Okay, here we go...'", async () => {
  await each(async (t) => {
    const f = actor(t, { stage: S.PREPARE, at: ROOM, items: SIGIL, helpers: ALL_ARRIVED });
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
    tick(f, 2);
    await talkTo("MATTHEW")(f);
    for (let i = 0; i < 12 && speaks(f) && !speaks(f).text.startsWith("*gulp*"); i++) {
      if (speaks(f).who === "menu") await h.choose(f, "Yes."); else await h.continueLine(f);
    }
    assert.equal(f.player.getDialogueManager().getCurrent().getText(), "*gulp*<br><br>Okay, here we go...");
  });
});

test("6fda t3277, t4331: with the dyed sword the demon line and the sword's are one, and Badden says 'Alright!'", async () => {
  for (const [who, npc, expected, old] of [
    [{ stage: S.GOLEM, at: ROOM, items: () => [I.DEMONIC_TOME, I.SILVERLIGHT_2] }, "MATTHEW",
      "Don't worry. I'm here to kill the demon! This is the demon-slaying sword Silverlight, the only weapon that can kill Agrith-Naar!", /^This is the demon-slaying sword/],
    [{ stage: S.PREPARE, items: SIGIL, helpers: BIT.DENATH | BIT.TANYA }, NPC.BADDEN, "Alright!", /^All right!/],
  ]) await each(async (t) => {
    const f = actor(t, who), asked = {};
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
    tick(f, 2);
    await talkTo(npc)(f);
    for (let i = 0; i < 40 && speaks(f); i++) {
      const line = speaks(f), least = line.who === "menu" && line.text.split("|").reduce((a, b) => ((asked[b] ?? 0) < (asked[a] ?? 0) ? b : a));
      if (!least) { await h.continueLine(f); continue; }
      asked[least] = (asked[least] ?? 0) + 1;
      await h.choose(f, least);
    }
    const said = f.said.map((l) => l.text);
    assert.equal(said.filter((text) => text === expected).length > 0, true, said.join("\n"));
    assert.ok(!said.some((text) => old.test(text)), "not as the transcript has it");
  });
});
