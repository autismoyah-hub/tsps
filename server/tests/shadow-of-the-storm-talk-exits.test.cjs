// Run after `yarn build`: node --test tests/shadow-of-the-storm-talk-exits.test.cjs
//
// Every talk, menu and box of Shadow of the Storm left at its lines by a real death, a spell, a teleport tab, a move by the server, a
// logout, a walk, Escape, the run orb, an emote and a side tab, or by another chat or window over it, with the client's answer to the
// line it still shows sent after it: nothing more of it comes. Ours: no public recording leaves a talk of this quest. Real packets,
// every plugin, the real transcripts.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/shadow-of-the-storm.cjs");
const { h, S, BIT, ALL_ARRIVED, NPC, ROOM, DOWN, AL_KHARID, talkTo, tick, send, each, actor, state, speaks } = X;
let I;

before(async () => { ({ I } = await X.setup()); });
after(h.teardown);

const SWORD = () => [I.SILVERLIGHT_2], SIGIL = () => [I.SILVERLIGHT_2, I.DEMONIC_SIGIL], BOOK = () => [I.SILVERLIGHT_2, I.DEMONIC_TOME];
const BLACK = () => [["HEAD_SLOT", I.BLACK_FULL_HELM], ["BODY_SLOT", I.BLACK_PLATEBODY], ["LEG_SLOT", I.BLACK_PLATELEGS]];
const LEFT = BIT.DENATH | BIT.TANYA | BIT.ROCKS;
const room = (stage, rest = {}) => ({ stage, at: ROOM, items: SIGIL, ...rest });

/** Talk -> [the player, how it opens]. Every menu's options are taken in turn. */
const TALKS = {
  "Reen in Al Kharid": [{ stage: 0, at: AL_KHARID, items: () => [I.SILVERLIGHT] }, talkTo(NPC.REEN_AK)],
  "Reen in Al Kharid, Silverlight lost": [{ stage: 0, at: AL_KHARID }, talkTo(NPC.REEN_AK)],
  "Reen again": [{ stage: S.STARTED, at: AL_KHARID }, talkTo(NPC.REEN_AK)],
  "Badden": [{ stage: S.STARTED, items: () => [I.SILVERLIGHT] }, talkTo(NPC.BADDEN)],
  "the golem": [{ stage: S.STARTED }, talkTo(NPC.GOLEM)],
  "Dave at his portal": [{ stage: S.STARTED, at: DOWN }, (f) => h.clickObject(f, 6310, [2720, 4912])],
  "Dave": [{ stage: S.INFILTRATE, at: DOWN, items: SWORD }, talkTo(NPC.DAVE_PORTAL)],
  "Denath": [room(S.IN_GROUP), talkTo("DENATH")],
  "Jennifer": [room(S.DENATH), talkTo("JENNIFER_2")],
  "Matthew": [room(S.DENATH), talkTo("MATTHEW")],
  "Patrick": [room(S.DENATH), talkTo("PATRICK")],
  "Tanya": [room(S.DENATH), talkTo("TANYA")],
  "Eric": [room(S.DENATH), talkTo("ERIC")],
  "the golem and Josef": [{ stage: S.MATTHEW }, talkTo(NPC.GOLEM)],
  "Matthew and the book": [room(S.GOLEM, { items: BOOK }), talkTo("MATTHEW")],
  "Matthew, before the ritual": [room(S.BOOK, { items: BOOK }), talkTo("MATTHEW")],
  "Denath, the ritual called": [room(S.RITUAL), talkTo("DENATH")],
  "Dave in the passage": [{ stage: S.PREPARE, at: DOWN, helpers: LEFT }, talkTo(NPC.DAVE_PASSAGE)],
  "Badden's sigil": [{ stage: S.PREPARE, items: SIGIL, helpers: LEFT }, talkTo(NPC.BADDEN)],
  "Reen's sigil": [{ stage: S.PREPARE, items: SIGIL, helpers: LEFT }, talkTo(NPC.REEN_UZER)],
  "the golem refuses": [{ stage: S.PREPARE, items: SIGIL, helpers: LEFT }, talkTo(NPC.GOLEM)],
  "the golem reprogrammed": [{ stage: S.PREPARE, items: () => [I.STRANGE_IMPLEMENT], helpers: LEFT | BIT.REFUSED },
    (f) => X.useOn(f, I.STRANGE_IMPLEMENT, h.spawn(f, NPC.GOLEM, [3487, 3092, 0]))],
  "the golem's sigil": [{ stage: S.PREPARE, items: SIGIL, helpers: LEFT | BIT.REFUSED | BIT.REPROGRAMMED }, talkTo(NPC.GOLEM)],
  "Reen in the room": [room(S.PREPARE, { items: () => [], helpers: ALL_ARRIVED }), talkTo("FATHER_REEN")],
  "Matthew, all eight there": [room(S.PREPARE, { helpers: ALL_ARRIVED }), talkTo("MATTHEW")],
  "Matthew, the tome lost": [room(S.PREPARE, { helpers: LEFT }), talkTo("MATTHEW")],
  "the last skill": [{ stage: S.KILLED, worn: () => [["WEAPON_SLOT", I.DARKLIGHT]] }, async (f) => {
    await send(f, { type: "widget_action", widgetId: (387 << 16) | 18, groupId: 387, childId: 18, buttonNum: 1, slot: -1, itemId: I.DARKLIGHT });
    for (let i = 0; i < 5 && !h.shown(f); i++) tick(f);
  }],
  "a wrong kiln": [{ stage: S.GOLEM, at: [3473, 3091, 0], attributes: { [X.KILN]: 0 } }, (f) => h.clickObject(f, 10244, [3472, 3092])],
  "the desert robe's question": [{ stage: S.STARTED, items: () => [I.BLACK_DYE, I.DESERT_ROBE] }, (f) => X.useOn(f, I.BLACK_DYE, I.DESERT_ROBE)],
  "a chant alone": [{ stage: S.PREPARE, items: SIGIL }, (f) => X.itemOption(f, I.DEMONIC_SIGIL, "Chant")],
};

/** Continues the line on screen, or takes the first option not taken yet (`taken`); false once the talk is over. */
async function goOn(f, taken) {
  const line = speaks(f);
  if (!line) return false;
  if (line.who !== "menu") await h.continueLine(f);
  else {
    const pick = option(line, taken);
    if (!pick) return false;
    taken.push(`${line.title}${pick}`);
    await h.choose(f, pick);
  }
  for (let i = 0; i < 4 && !speaks(f) && f.player.getDialogueManager().isActive(); i++) tick(f); // an overhead line's own time
  return true;
}
/** A chant's word menus take the first word every time. */
const option = (line, taken) => line.title === "Select a word." ? line.text.split("|")[0]
  : line.text.split("|").find((words) => !taken.includes(`${line.title}${words}`));
/** The client's answer to what it had on screen. */
const reply = (f, line, taken) => line.who !== "menu" ? X.packetFor(f)
  : { type: "dialogue_continue", widgetId: h.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: line.text.split("|").indexOf(option(line, taken)) + 1 };
/** A death takes the items. */
const kept = (name, { items, ...rest }) => (name === "a death" ? rest : { items, ...rest });

async function openTalk(t, talk, depth = 0) {
  const [who, open] = TALKS[talk], f = actor(t, who), taken = [];
  await open(f);
  assert.ok(speaks(f), `${talk} opens`);
  for (let i = 0; i < depth; i++) if (!await goOn(f, taken) || !speaks(f)) return { f, taken, over: true };
  return { f, taken, over: false };
}

for (const talk of Object.keys(TALKS)) {
  test(`${talk}: left at any line, nothing more of it comes`, async () => {
    const lines = await each(async (t) => {
      const { f, taken } = await openTalk(t, talk);
      let count = 1;
      while (await goOn(f, taken) && speaks(f)) assert.ok(++count < 120, `${talk} ends`);
      return count;
    });
    const exits = Object.entries({ ...X.AWAY, ...X.CLICKS, "a logout": X.logout });
    // At every line one exit, each in its turn (all of them in a short talk), and the move by the server at every third.
    for (let depth = 0; depth < lines; depth++) for (const [index, [name, leave]] of exits.entries()) {
      if (lines > 3 && depth % exits.length !== index && !(name === "a move by the server" && depth % 3 === 0)) continue;
      await each(async (t) => {
        const { f, taken, over } = await openTalk(t, talk, depth);
        if (over) return;
        const line = speaks(f), stale = reply(f, line, taken), what = `${name} at "${line.text}"`;
        const was = state(f), said = f.said.length, current = f.player.getDialogueManager().getCurrent();
        await leave(f);
        // The run orb may leave the chat as it is: then its continue is no stale one.
        if (X.CLICKS[name] && speaks(f)?.text === line.text && f.player.getDialogueManager().getCurrent() === current) tick(f);
        if (X.CLICKS[name] && speaks(f)?.text === line.text) return;
        await send(f, stale);
        tick(f, X.AWAY[name] ? 14 : 5);
        assert.deepEqual(kept(name, state(f)), kept(name, was), what);
        assert.deepEqual(f.said.slice(said).filter(({ who, text }) => text && who !== "ActionDialogue" && text !== line.text), [], what);
        if (X.AWAY[name]) X.free(f, what);
      });
    }
  });
  test(`${talk}: another chat or window over any line ends it, and stays up`, async () => {
    const windows = Object.keys(X.WINDOWS);
    for (let depth = 0, done = false; !done && depth < 120; depth += 2) await each(async (t) => {
      const { f, taken, over } = await openTalk(t, talk, depth);
      done = over;
      if (over) return;
      const line = speaks(f), stale = reply(f, line, taken), was = state(f);
      if (depth % 4 === 0) {
        const kind = X.KINDS[(depth / 4) % X.KINDS.length], what = `${kind} over "${line.text}"`, other = X.replaceTalk(f, kind);
        tick(f, 4);
        assert.equal(f.player.getPacketSender().getChatboxGroupId(), other.group, `${what}: still up`);
        assert.deepEqual(f.boxes.slice(other.boxes), [], `${what}: a box over it`);
        await send(f, { type: "dialogue_continue", ...other.answer });
        tick(f, 5);
        assert.deepEqual([state(f), f.boxes.slice(other.boxes), f.player.getPacketSender().getChatboxGroupId()], [was, [], -1], what);
      } else {
        const kind = windows[((depth - 2) / 4) % windows.length], what = `${kind} over "${line.text}"`, [open, up] = X.WINDOWS[kind];
        open(f);
        assert.ok(up(f), `control: ${kind}`);
        const boxes = f.boxes.length;
        await send(f, stale);
        tick(f, 4);
        assert.ok(up(f), `${what}: still up`);
        assert.deepEqual([state(f), f.boxes.slice(boxes)], [was, []], what);
      }
    });
  });
}

test("a line carried off by a forced movement moves nothing on", async () => {
  // Ours: a shove can start under an open line, on the tick its continue comes.
  for (const [talk, last] of [["Badden's sigil", "You'll need to hold this sigil for the ritual."], ["Matthew, all eight there", "*gulp* Okay, here we go..."]]) await each(async (t) => {
    const { f, taken } = await openTalk(t, talk);
    for (let i = 0; i < 60 && speaks(f)?.text !== last; i++) await goOn(f, taken);
    assert.equal(speaks(f)?.text, last, talk);
    const was = state(f);
    X.force(f);
    await send(f, X.packetFor(f));
    tick(f, 3);
    assert.deepEqual(state(f), was, talk);
    assert.equal(h.shown(f), null, talk);
  });
});
