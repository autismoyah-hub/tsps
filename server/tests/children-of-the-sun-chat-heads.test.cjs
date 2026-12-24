// Run after `yarn build`: node --test tests/children-of-the-sun-chat-heads.test.cjs
//
// The chat heads of Children of the Sun, as its public recordings (docs/quests/children-of-the-sun/README.md) show them. Every
// talk of the quest is driven with real packets, every plugin and the real transcripts, and each line the client is sent is
// checked against the recorded head; a recorded line that no talk sends any more fails too.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const CHATHEADS = require("../plugins/quests/data/children-of-the-sun-chatheads.json");

const NPC_HEAD = (231 << 16) | 2, PLAYER_HEAD = (217 << 16) | 2;
const DEFAULT_HEAD = 589;
const SQUARE = [3224, 3426, 0], POST = [3211, 3436, 0], ROOF = [3203, 3474, 2], HOUSE = [3259, 3400, 0];
const HOUSE_DOOR = 50048;
const FAILED = "quest.children_of_the_sun.tail-fail", GUARDS = "quest.children_of_the_sun.guards", MET = "quest.children_of_the_sun.met-alina";
/** Lines no public recording shows; both sites were searched for each. */
const UNRECORDED = [
  "What can you tell me about Varlamore?",
  "It's far across the western sea, over the mountains south of Great Kourend. Between the sea and the mountains, it's totally isolated! No one is allowed to come or go without good reason.",
  "Sounds like a prison.",
  "Quite the opposite! It's a beautiful and prosperous kingdom, ruled over by the Sun Queen!",
  "The Sun Queen?",
  "Yes! She rules from her palace in their capital, Civitas illa Fortis. The sun plays an important role in Varlamorian life. In fact, they worship it!",
  "What... the sun?",
  "That's right! They have their own religion over there dedicated to the sun and the moon. Isn't that fascinating?",
  "I don't know... It all sounds a bit odd to me.",
  "How come you know so much about Varlamore?",
  "A while back, a group of travellers came through here, on their way to the dark lands of Morytania. They said they were from the College of Bards!",
  "College of Bards?",
  "Yes! It's found in the floating city of Tempestus! Members of the College are some of the only people allowed to travel to and from Varlamore.",
  "They stayed the night in the Blue Moon Inn and spent hours telling us all about their homeland. I've been dying to visit ever since!",
  "Sorry, but I need to head off.", "Fair enough.",
  "I'm not sure. Doesn't really sound like my kind of thing.", "Well... suit yourself, I guess.",
  "Hello again! So what do you think? Reckon you'll be one of the first to head over to Varlamore?",
  "Get out there and point out the four bandits. They're in disguise, so be sure to keep a close eye out for any guard who looks or acts differently to the others.",
  "Remember, if they intend to attack the delegation, they'll either be here in the square or on the eastern road between the square and the bank.",
  "Alright, I'll be back soon.",
  "Are you sure? I definitely recognise at least one of them as one of my guards. Maybe you should try again.",
];
/** What an unrecorded line has instead of the default: another quest's recordings share its words. */
const SHARED_HEADS = { "Alright, I'll be back soon.": 567 };
let core, N;

before(async () => {
  h.key = "children_of_the_sun";
  await h.setup([SQUARE, ROOF, HOUSE], { definitions: true });
  ({ core } = h);
  N = core.NpcIdentifiers;
});
after(() => h.teardown());

const own = (f, id) => [...core.World.getNpcs()].find((npc) => npc && npc.isRegistered() && npc.getOwner?.() === f.player && npc.getId() === id);

function actor(t, stage, at, attributes = {}, name = null) {
  const f = h.actor(t, { stage, at, done: [], attributes: { "children-of-the-sun:schema": 2, ...attributes } });
  if (name) f.player.setUsername(name);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
  f.heads = {};
  const sender = f.player.getPacketSender();
  const animate = sender.sendInterfaceAnimation.bind(sender);
  sender.sendInterfaceAnimation = (uid, animation) => { f.heads[uid] = animation; return animate(uid, animation); };
  return f;
}

/** Reads the open talk and its scenes to the end, or to a menu without a pick; every spoken line as [head, speaker, transcript text]. */
async function read(f, picks = [], until = null) {
  const lines = [];
  for (let idle = 0, i = 0; i < 400 && idle < 25; i++) {
    const line = h.shown(f);
    if (!line || line.text === "") { idle++; h.tick(f); continue; }
    idle = 0;
    if (line.who === "menu") {
      if (!picks.length) break;
      await h.choose(f, picks.shift());
      continue;
    }
    if (!["StatementDialogue", "ActionDialogue"].includes(line.who)) {
      const who = line.who === "PLAYER" ? "player" : line.who;
      lines.push([f.heads[who === "player" ? PLAYER_HEAD : NPC_HEAD], who, line.text.replaceAll(f.player.getUsername(), "[player name]")]);
    }
    if (line.text === until) break;
    await h.continueLine(f);
  }
  return lines;
}

function recordedHead(who, text) {
  const head = CHATHEADS[who]?.[text];
  return Array.isArray(head) ? head[0] : head; // the test's names fit on two rows
}

function check(lines, name) {
  assert.ok(lines.length, name);
  for (const [head, who, text] of lines) {
    const recorded = recordedHead(who, text);
    if (recorded === undefined) {
      assert.ok(UNRECORDED.includes(text), `${name}: no recording shows ${who}: ${text}`);
      assert.equal(head, SHARED_HEADS[text] ?? DEFAULT_HEAD, `${name}, ${who}: ${text}`);
    } else assert.equal(head, recorded, `${name}, ${who}: ${text}`);
  }
  return lines.map(([, who, text]) => `${who}|${text}`);
}

async function talk(t, name, stage, at, id, { picks = [], attributes = {} } = {}) {
  const f = actor(t, stage, at, attributes);
  await h.talk(f, own(f, id));
  return check(await read(f, picks), name);
}

/** Every talk of the quest, from its first line to its last. */
async function wholeQuest(t) {
  const heard = [];
  heard.push(...await talk(t, "the start and the delegation", 0, SQUARE, N.ALINA, { picks: ["Yes.", "When will this delegation arrive?"] }));
  heard.push(...await talk(t, "after a failed tail", 6, SQUARE, N.NOAH, { attributes: { [FAILED]: 1 } }));
  heard.push(...await talk(t, "Tobyn during the tail", 6, POST, N.SERGEANT_TOBYN));
  const house = actor(t, 8, HOUSE);
  await h.dispatch(house, { type: "object_option", id: HOUSE_DOOR, x: HOUSE[0], y: HOUSE[1], clickType: 1 });
  heard.push(...check(await read(house), "the eavesdrop"));
  heard.push(...await talk(t, "the report", 10, POST, N.SERGEANT_TOBYN));
  heard.push(...await talk(t, "the arrest, the roof and the cell", 12, POST, N.SERGEANT_TOBYN, { attributes: { [GUARDS]: 0b1111 } }));
  return heard;
}

test("every line from the start to the reward, and every recorded line is sent", async (t) => {
  const heard = new Set(await wholeQuest(t));
  const recorded = Object.entries(CHATHEADS).filter(([who]) => who !== "$comment").flatMap(([who, lines]) => Object.keys(lines).map((text) => `${who}|${text}`));
  assert.equal(recorded.length, 114);
  assert.deepEqual(recorded.filter((line) => !heard.has(line)), []);
});

test("the talks a player can have again carry the same heads, and the unrecorded lines the default", async (t) => {
  const heard = [];
  heard.push(...await talk(t, "No.", 0, SQUARE, N.NOAH, { picks: ["No."] }));
  heard.push(...await talk(t, "asked again", 0, SQUARE, N.ALINA, { attributes: { [MET]: true }, picks: ["No."] }));
  heard.push(...await talk(t, "about Varlamore", 2, SQUARE, N.ALINA, {
    picks: ["What can you tell me about Varlamore?", "How come you know so much about Varlamore?", "Sorry, but I need to head off."],
  }));
  heard.push(...await talk(t, "Tobyn's reminder", 12, POST, N.SERGEANT_TOBYN));
  heard.push(...await talk(t, "a wrong guard", 12, POST, N.SERGEANT_TOBYN, { attributes: { [GUARDS]: 0b10111 } }));
  heard.push(...await talk(t, "after the arrest", 14, POST, N.SERGEANT_TOBYN));
  heard.push(...await talk(t, "after the cell", 20, ROOF, N.PRINCE_ITZLA_ARKAN));
  heard.push(...await talk(t, "after Itzla", 22, ROOF, N.SERGEANT_TOBYN));
  const said = new Set(heard.map((line) => line.slice(line.indexOf("|") + 1)));
  assert.deepEqual(UNRECORDED.filter((text) => !said.has(text)), []);
});

test("Itzla's greeting has the two-row head for a short name (7c77a94f t8745)", async (t) => {
  const greeting = "[player name]? Kuaini! Pleased to meet you. Crown Prince Itzla Arkan, heir to the Sun Throne, at your service.";
  for (const [name, head] of [["ada", 568], ["wwwwwwwwwwww", 569]]) {
    const f = actor(t, 16, ROOF, {}, name);
    await h.talk(f, own(f, N.PRINCE_ITZLA_ARKAN));
    const lines = await read(f, [], greeting.replace("[player name]", name));
    assert.deepEqual(lines.at(-1), [head, "Prince Itzla Arkan", greeting]);
  }
});

test("a line this page shares with others keeps its head there", (t) => {
  const { player } = actor(t, 2, SQUARE);
  const head = (page) => {
    const step = { player: "What are you talking about?" };
    const request = { player, npcId: N.ALINA, step, text: step.player, pages: [{ page }], playing: { page } };
    h.PM.emitCustomEvent("npc-dialogue:line", request);
    return request.expression;
  };
  assert.equal(head("Children of the Sun"), 575);
  assert.equal(head("Another page"), 554);
});
