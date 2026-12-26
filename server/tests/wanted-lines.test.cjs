// Run after `yarn build`: node --test tests/wanted-lines.test.cjs
// Wanted!'s lines as the public recordings send them (A is 2223ad18, B 8f6aed1f, C 714ad099, D ded1bb52, E 5eaa3344, docs/quests/wanted/README.md): who
// says each to whom, where it breaks and the head's animation. fixtures/wanted-recorded-lines.json has a row per line, read from the
// recordings' own packets and not from plugins/quests/wanted/data/lines.json: [NPC talked to, or "scan" for a CommOrb scene; speaker;
// animation; words, the player's name as [name]; recording and tick].
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const W = require("./helpers/wanted-talks.cjs");
const { h, S, begin, stand, TALKS, orb, COMMORB } = W;
const Scenes = require("../plugins/quests/wanted/Scenes.Wanted");
const ROWS = require("./fixtures/wanted-recorded-lines.json").map(([talk, speaker, head, text, at]) => ({ talk, speaker, head, text, at }));
/** The quest's own table; empty where there is none, so that this file also runs, and fails line by line, on code from before it. */
const { lines: TABLE, reworded: REWORDED } = (() => {
  const file = require("node:path").resolve(__dirname, "../plugins/quests/wanted/data/lines.json");
  return require("node:fs").existsSync(file) ? require(file) : { lines: {}, reworded: {} };
})();

const KNIGHT = 4959, MINE_EXIT = [3252, 3401, 0];
/** Chase position -> where the player scans, the stop's mission and what the trail then points at. */
const STOPS = {
  1: { at: [3489, 3482, 0], destination: 1, pending: 6 },
  2: { at: [3083, 3248, 0], destination: 6 },
  3: { at: [3191, 3362, 0], destination: 2, pending: 13 },
  4: { at: [2797, 3163, 0], destination: 13 },
  5: { at: [3317, 9611, 0], destination: 3, pending: 18 },
  6: { at: [2551, 3082, 0], destination: 18 },
};
const hunt = (position, { at, destination, pending = 0 }) => stand({
  at, stage: S.HUNT, items: [COMMORB], attributes: { "quest.wanted.mission": position, "wanted:destination": destination, "wanted:pending-destination": pending },
});
async function scanned(position, pending = STOPS[position].pending) {
  const f = hunt(position, { ...STOPS[position], pending });
  await orb("Scan")(f);
  return f;
}
/** The mine's finale, `tick` ticks after the Curse (the copy of the mine is there at 4). */
function finale(tick) {
  const f = hunt(7, { at: MINE_EXIT, destination: 4 });
  const claim = { player: f.player, from: MINE_EXIT, steps: {}, land: null };
  h.PM.emitCustomEvent("runecrafting:essence-teleport", claim);
  claim.steps[1]();
  claim.land();
  f.from = f.tick - 4;
  h.ticks(f, tick - 4);
  return f;
}
// NPCs come into the world, and leave it, after a tick's tasks, as World.process has it.
const bare = h.tick;
h.tick = (f) => {
  bare(f);
  h.core.World.getAddNPCQueue().splice(0).forEach((npc) => h.core.World.getNpcs().add(npc));
  h.core.World.getRemoveNPCQueue().splice(0).forEach((npc) => h.core.World.getNpcs().remove(npc));
};
const owned = (f, id) => [...h.core.World.getNpcs()].find((npc) => npc?.isRegistered?.() && npc.getOwner?.() === f.player
  && (npc.getId() === id || npc.getNpcTransformationId() === id));
const kill = (f, npc) => h.PM.emitNpcDeath({ killer: f.player, npc, npcId: npc.getId(), location: { x: npc.getLocation().getX(), y: npc.getLocation().getY(), z: npc.getLocation().getZ() } });

/** Two names as wide as the recorded players' (70 and 86 pixels): they wrap five of the lines differently. */
const NAMES = { A: "Sir Tester", B: "Sir Tester", C: "Some Knight", D: "Some Knight", E: "Some Knight" };
const part = (child) => [(231 << 16) | child, (217 << 16) | child];
const HEAD = part(2), SPEAKER = part(4), TEXT = part(6);
/** What each sender was sent, a chathead line at a time: [player's side, speaker, animation or null, words]. */
const spoken = new WeakMap(), open = new WeakMap();

before(async () => {
  await W.setup();
  for (const { at } of Object.values(STOPS)) h.core.RegionManager.loadMapFiles(at[0], at[1]);
  h.core.RegionManager.loadMapFiles(...MINE_EXIT);
  h.core.RegionManager.loadMapFiles(2910, 4830);
  const proto = require("../dist/net/packet/PacketSender").PacketSender.prototype;
  const now = (sender) => open.get(sender) ?? open.set(sender, {}).get(sender);
  const { sendInterfaceAnimation, sendString } = proto;
  proto.sendInterfaceAnimation = function (uid, animation) {
    if (HEAD.includes(uid)) now(this).head = animation?.getId?.() ?? animation;
    return sendInterfaceAnimation.call(this, uid, animation);
  };
  proto.sendString = function (text, uid) {
    if (SPEAKER.includes(uid)) now(this).speaker = text;
    if (TEXT.includes(uid)) {
      const { speaker, head = null } = now(this);
      (spoken.get(this) ?? spoken.set(this, []).get(this)).push([uid === TEXT[1], speaker, head, text]);
      open.delete(this); // the next line's animation is its own
    }
    return sendString.call(this, text, uid);
  };
});
after(() => h.teardown());

/** After the quest: who is talked to, the picks, and the lines and menus of plain main. */
const FINISHED = [
  [W.TIFFY, ["Goodbye."], [
    ["Sir Tiffy Cashien", 568, "Jolly good show on getting into the White Knights, what?"],
    ["Sir Tiffy Cashien", 554, "Now how can I help you old boy?"],
    ["player", 567, "Well, see you around Tiffy."],
    ["Sir Tiffy Cashien", 567, "Ta-ta for now, old bean!"],
    "Do you have any jobs for me yet?|Can you explain the Gaze of Saradomin to me?|Can I buy some armour?|Can I switch respawns please?|Goodbye.",
  ]],
  [W.AMIK, [], [
    ["Sir Amik Varze", 555, "I am the leader of the White Knights of Falador. Why do you seek my audience?"],
    "I seek a quest!|I don't, I'm just looking around.",
  ]],
];

const named = (f, name) => { f.player.getDisplayName = () => name; return f; };
const heard = (f) => (spoken.get(f.player.getPacketSender()) ?? []).map(([mine, speaker, head, text]) =>
  ({ speaker: mine ? "player" : speaker, head, text: text.replaceAll(f.player.getDisplayName(), "[name]") }));
const plain = (text) => text.replace(/<br>/g, " ").replace(/\s+/g, " ").replace(/- /g, "-").trim();
const row = ({ speaker, head, text }) => [speaker, head, text];

/** Each step of the quest's page that says something, with its variant. */
function steps() {
  const found = [];
  const walk = (value, variant) => {
    if (Array.isArray(value)) value.forEach((entry) => walk(entry, variant));
    else if (value && typeof value === "object") {
      const words = value.player ?? value.npc ?? (value.type === "line" ? value.text : undefined);
      if (typeof words === "string") found.push({ variant, words, step: value });
      Object.values(value).forEach((entry) => walk(entry, variant));
    }
  };
  for (const [variant, list] of Object.entries(require("../data/definitions/npc-dialogues.json")["Wanted!"].variants)) walk(list, variant);
  return found;
}
/** Says one step of the page in a talk with `npcId`, and returns the line sent. */
function say(f, npcId, { variant, step }) {
  const from = heard(f).length;
  const request = { player: f.player, npc: null, npcId, variant: { page: "Wanted!", variant }, select: () => [step], exact: true, handled: false };
  h.PM.emitCustomEvent("npc-dialogue:start", request);
  assert.ok(request.handled, `${npcId} ${variant}`);
  for (let i = 0; i < 3 && heard(f).length === from; i++) h.tick(f);
  const line = heard(f)[from];
  f.player.getPacketSender().sendInterfaceRemoval();
  return line;
}
/** The words as the page has them, for a player called [name] whose pronouns are he and him. */
const spelled = (words) => plain((REWORDED[words] ?? words).replaceAll("[player name]", "[name]").replace(/\[([^\]/]+)\/[^\]]+\]/g, "$1"));

test("every recorded line of a talk: speaker, breaks and head", () => {
  const page = steps(), faults = [], rows = ROWS.filter(({ talk }) => talk !== "scan");
  const players = Object.fromEntries(Object.values(NAMES).map((name) => [name, named(stand({ stage: 0 }), name)]));
  assert.ok(rows.length > 260);
  for (const want of rows) {
    const said = page.find(({ words, step }) => spelled(words) === plain(want.text) && (step.player !== undefined) === (want.speaker === "player")
      && [undefined, want.speaker].includes(step.speaker));
    if (!said) { faults.push(`${want.at}: not on the page: ${want.text}`); continue; }
    const line = say(players[NAMES[want.at[0]]], Number(want.talk), said);
    if (!line || JSON.stringify(row(line)) !== JSON.stringify(row(want))) faults.push(`${want.at}: ${JSON.stringify(line && row(line))}, not ${JSON.stringify(row(want))}`);
  }
  Object.values(players).forEach((f) => f.leave());
  assert.deepEqual(faults, []);
});

test("every recorded line of the CommOrb's scenes: speaker, breaks and head", async () => {
  const lines = [], rows = ROWS.filter(({ talk }) => talk === "scan");
  const take = (f) => { lines.push(...heard(f).map((line) => ({ ...line, name: f.player.getDisplayName() }))); f.leave(); };
  for (const name of new Set(Object.values(NAMES))) {
    // The clues to the stops of both recordings: Brimhaven and Musa Point, McGrubor's Wood and the swamp caves, Castle Wars and the Slayer Tower.
    for (const [position, pending] of [[1, 13], [1, 5], [2], [3, 16], [3, 19], [4], [5, 14], [5, 17], [6]]) {
      const f = named(await scanned(position, pending), name);
      h.ticks(f, Scenes.POSITION_SCENES[position].lines.at(-1));
      if (position === 6) {
        await h.continueLine(f);
        h.ticks(f, 2);
        kill(f, owned(f, KNIGHT));
        h.ticks(f, Scenes.KNIGHT_DEAD.lines.at(-1) + 1);
      }
      take(f);
    }
    const f = named(finale(4), name);
    h.ticks(f, 116);
    kill(f, owned(f, 4962));
    h.ticks(f, 24);
    take(f);
  }
  const faults = [];
  assert.ok(rows.length > 130);
  for (const want of rows) {
    const same = lines.filter(({ speaker, text, name }) => name === NAMES[want.at[0]] && speaker === want.speaker && plain(text) === plain(want.text));
    if (!same.length) faults.push(`${want.at}: never said by ${want.speaker}: ${want.text}`);
    for (const line of same) if (JSON.stringify(row(line)) !== JSON.stringify(row(want))) faults.push(`${want.at}: ${JSON.stringify(row(line))}, not ${JSON.stringify(row(want))}`);
  }
  assert.deepEqual([...new Set(faults)], []);
});

test("the table has the recorded lines and no others", () => {
  const key = (talk, speaker, text, head, count) => [talk, speaker, plain(text).replaceAll("[player name]", "[name]"), count, head].join("|");
  const table = Object.entries(TABLE).flatMap(([talk, speakers]) => Object.entries(speakers).flatMap(([speaker, lines]) => Object.entries(lines).flatMap(([text, head]) =>
    typeof head === "number" ? [key(talk, speaker, text, head, text.split("<br>").length)] : Object.entries(head).map(([count, one]) => key(talk, speaker, text, one, count)))));
  assert.deepEqual(table.sort(), [...new Set(ROWS.map(({ talk, speaker, head, text }) => key(talk, speaker, text, head, text.split("<br>").length)))].sort());
});

test("a form of a line that no recording has keeps the default head: other pronouns, a wider name, another speaker, NPC or page", () => {
  const page = steps(), find = (text) => page.find(({ words }) => words.startsWith(text));
  const f = named(stand({ stage: 0 }), "Some Knight"), appearance = f.player.getAppearance();
  const bare = (npcId, { step, variant }, change = {}) => say(f, npcId, { variant, step: { ...step, ...change } });
  /** The same words where nothing of the quest's applies: the talk's own defaults. */
  const elsewhere = (npcId, { step }) => {
    const from = heard(f).length;
    h.PM.emitCustomEvent("npc-dialogue:start", { player: f.player, npcId, steps: [step] });
    for (let i = 0; i < 3 && heard(f).length === from; i++) h.tick(f);
    const line = heard(f)[from];
    f.player.getPacketSender().sendInterfaceRemoval();
    return line;
  };
  const old = find("Well old [boy/gal/bean], looking"), greeting = find("What ho, [sirrah/milady]");
  for (const [said, recorded] of [[old, 589], [greeting, 569]]) assert.equal(say(f, W.TIFFY, said).head, recorded);
  for (const pronouns of [1, 2]) {
    appearance.getPronouns = () => pronouns;
    for (const said of [old, greeting]) {
      const line = say(f, W.TIFFY, said);
      if (/sirrah/.test(line.text)) continue; // the page has two forms of the greeting, not three
      assert.doesNotMatch(line.text, /old boy/);
      assert.deepEqual(line, elsewhere(W.TIFFY, said), line.text);
    }
  }
  delete appearance.getPronouns;
  // Recorded on one row; a name that makes it fill two is in no recording.
  const strange = find("You are a strange one");
  assert.equal(say(f, W.AMIK, strange).head, 588);
  f.player.getDisplayName = () => "W".repeat(40);
  assert.deepEqual(say(f, W.AMIK, strange), elsewhere(W.AMIK, strange));
  f.player.getDisplayName = () => "Some Knight";
  // Daquarius has Savant's "Calm yourself" on one row, 588: said by himself, or by her in a talk with someone else, it is no recorded line.
  const calm = find("Calm yourself [player name], he is");
  assert.equal(say(f, W.DAQUARIUS, calm).head, 588);
  const threat = find("Is that a threat, whelp?");
  assert.equal(say(f, W.DAQUARIUS, threat).head, 557);
  assert.deepEqual(bare(W.DAQUARIUS, threat, { speaker: "Savant" }), elsewhere(W.DAQUARIUS, { step: { ...threat.step, speaker: "Savant" } }));
  assert.deepEqual(say(f, W.TIFFY, threat), elsewhere(W.TIFFY, threat));
  f.leave();
});

test("the quest done, Sir Tiffy and Sir Amik talk as they do without it: words, breaks and heads", async () => {
  // What plain main (before this quest's lines) sends the same player, by the client's own clicks.
  const f = await begin(TALKS["Amik, the hat"]);
  await W.until(f, "Well hand it over then");
  await h.continueLine(f);
  assert.equal(h.stage(f), S.COMPLETE);
  await W.packet(f, { type: "widget_action", widgetId: (153 << 16) | 16, groupId: 153, childId: 16, buttonNum: 1 });
  await W.until(f, "Okay Amik, thanks for explaining!");
  await h.continueLine(f);
  assert.equal(h.shown(f), null);
  for (const [npc, picks, rows] of FINISHED) {
    const from = heard(f).length, queue = [...picks], menus = [];
    await h.talk(f, W.partners.get(npc));
    for (let i = 0; i < 40 && h.shown(f); i++) {
      if (h.shown(f).who === "menu") { menus.push(h.shown(f).text); if (!queue.length) break; }
      await W.answer(f, h.shown(f).who === "menu" ? queue.shift() : undefined);
    }
    assert.deepEqual([...heard(f).slice(from).map(row), ...menus], rows, `${npc}`);
    f.player.getPacketSender().sendInterfaceRemoval();
    f.player.getDialogueManager().reset();
  }
  f.leave();
});

test("in the mine Solus's taunts are in the chatbox too, held, each with the first part of his overhead", async () => {
  // Ticks from the Curse (B 1456); "YOU DIE NOW!" (116) is overhead alone.
  const TAUNTS = [27, 37, 57, 60, 73, 76, 87];
  const f = finale(90), at = (text) => f.calls.filter(({ name, args }) => name === "sendString" && TEXT.includes(args[1]) && args[0] === text).map(({ tick }) => tick - f.from);
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), 231, "the last is still up");
  h.ticks(f, 28);
  const lines = heard(f), taunts = lines.filter(({ speaker }) => speaker === "Solus Dellagar");
  assert.deepEqual(taunts.flatMap(({ text }) => at(text)), TAUNTS);
  assert.ok(!lines.some(({ text }) => /YOU DIE NOW/.test(text)));
  assert.deepEqual(f.calls.filter(({ name, args }) => name === "sendString" && TEXT.includes(args[1])).map(({ tick }) => tick - f.from),
    [...Scenes.FINALE.lines, ...TAUNTS].sort((a, b) => a - b));
  assert.equal(f.calls.filter(({ name, args }) => name === "sendString" && args[0] === "Click here to continue").length,
    f.calls.filter(({ name, args }) => name === "sendString" && args[0] === "" && args[1] >>> 16 !== 229).length, "none can be continued");
  f.leave();
});
