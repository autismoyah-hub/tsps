// Run after `yarn build`: node --test tests/monkey-madness-i-chapter-3.test.cjs
// Monkey Madness I, chapter 3, as three recordings have it: rsprox.com 317dacf489ae4a2db13f59e894d3a491 (A),
// c083e0bca0444119b7e065a14d8b64d3 (B) and 3f908fd3c76e4d478418e3a62a74bd61 (C). Every talk is driven with real packets; each line the client is sent is
// checked for its speaker, its words and its chat head.
"use strict";
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
h.key = "monkey_madness_i";

const NPC_HEAD = (231 << 16) | 2, PLAYER_HEAD = (217 << 16) | 2;
const GREEGREE = 4031, GORILLA_GREEGREE = 4026, SPEAK_AMULET = 4021, MONKEY = 4033;
const GARKOR = 7158, ELDER_GUARD = 5278, KRUK = 5257, MINDER = 5235, ZOO_MONKEY = 5279, ZOOKNOCK = 7170, PASSENGER = 5279;
const THRONE = [4771, [2802, 2765]], GATE = [4788, [2721, 2766]];
const OOKS_SOUND = 1679, GATE_SOUND = 1684, SHAKES_HEAD = 856;
const OUTSIDE_PEN = [2611, 3283, 0], PEN = [2604, 3281, 0];
const MARIM = [2760, 2780, 0]; // Out of the archers' sight while the disguise goes on.
const quest = (name) => `quest.monkey_madness_i.${name}`;
const ORDERED = { [quest("garkor-asked")]: true, [quest("garkor-met")]: true, [quest("zooknock-met")]: true,
  "monkey-madness-i:garkor-progress": 2, "monkey-madness-i:zooknock-progress": 6 };

before(() => h.setup([[2802, 2762], [2802, 2702], [2604, 3281], [2720, 2763], [2802, 9145]]));
after(() => h.teardown());

async function wear(f, itemId, option) {
  await h.dispatch(f, { type: "inventory_action", widgetId: 3214, itemId, slot: f.player.getInventory().getSlotForItemId(itemId), option, optionIndex: 2 });
  h.ticks(f, 3);
}

/** A player in chapter 3, as a Karamjan monkey unless `worn` says otherwise; what the client is sent is kept by tick. */
async function envoy(t, at, { worn = GREEGREE, items = [], attributes = {} } = {}) {
  const f = h.actor(t, { at: MARIM, stage: 8, items: [...items, SPEAK_AMULET, ...(worn ? [worn] : [])], done: [], attributes: { ...ORDERED, ...attributes } });
  await wear(f, SPEAK_AMULET, "Wear");
  if (worn) await wear(f, worn, "Hold");
  f.player.setLocation(new h.core.Location(...at));
  f.heads = {};
  const sender = f.player.getPacketSender(), animate = sender.sendInterfaceAnimation;
  sender.sendInterfaceAnimation = function (uid, animation) { f.heads[uid] = animation; return animate.call(this, uid, animation); };
  h.ticks(f, 2);
  return f;
}

/** Plays what `start` opens to its end: each line as [chat head, speaker, words]. `each` sees the line while it is open. */
async function hear(f, start, { picks = [], quiet = 14, each, limit = Infinity } = {}) {
  const lines = [], queue = [...picks];
  await start();
  for (let idle = 0, i = 0; i < 400 && idle < quiet && lines.length < limit; i++) {
    const shown = h.shown(f);
    if (!shown) { idle++; h.tick(f); continue; }
    idle = 0;
    if (shown.who === "menu") {
      if (!queue.length) break;
      await h.choose(f, queue.shift());
      continue;
    }
    const player = shown.who === "PLAYER";
    lines.push([f.heads[player ? PLAYER_HEAD : NPC_HEAD], player ? "player" : shown.who, shown.text]);
    await each?.(shown);
    await h.continueLine(f);
  }
  return lines;
}

function beside(f, id) {
  const at = f.player.getLocation();
  return h.spawn(f, id, [at.getX(), at.getY() + 1, at.getZ()]);
}
const talk = (f, id, options) => hear(f, () => h.talk(f, beside(f, id)), options);
const throne = (f, options) => hear(f, () => h.clickObject(f, ...THRONE), options);
const tile = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY(), f.player.getLocation().getZ()];
const sounds = (f, id) => f.calls.filter(({ name, args }) => name === "sendSoundEffect" && args[0] === id).map(({ tick }) => tick);
const carried = (f) => f.player.getInventory().getAmount(MONKEY);

/** The recorded talks, in order: [chat head, speaker, words]. */
const RECORDED = {
  "another greegree, A 6687-6700": [
    [592, "player", "Can you make another monkey talisman?"],
    [554, "Zooknock", "Are you sure?"],
    [588, "player", "Yes."],
    [589, "Zooknock", "Very well. Bring me the required materials again and I will prepare for you another one."],
  ],
  "the making of a greegree, talisman first, A 6861-6899 and B 7108-7145": [
    [588, "Zooknock", "Excellent."],
    [588, "Zooknock", "We still need some kind of monkey remains."],
    [588, "Zooknock", "Well done, human."],
    [590, "Zooknock", "Bear with me human: I must now cast an extremely powerful spell. It is not often we are successful in investing shapeshifting powers within objects."],
    [590, "Zooknock", "I am afraid I have not been able to fully invest my powers in that talisman. You may use it, but it will continue to draw its energy directly from me."],
    [589, "Zooknock", "The range at which I will be able to sustain it is limited. I cannot ensure it will be effective off the atoll."],
    [590, "Zooknock", "Furthermore, you will not be able to attack whilst using this, so be careful. Perhaps when I refine my spells I could look into making this possible."],
  ],
  "the remains first, C 8184-8186": [
    [588, "Zooknock", "Excellent."],
    [588, "Zooknock", "We still need an authentic magical monkey talisman."],
  ],
  "a human and the Minder, C 8427-8464": [
    [588, "player", "Hello there."],
    [588, "player", "I haven't seen Monkey Minders here before..."],
    [589, "Monkey minder", "Yes, you wouldn't have. We have newly been posted here."],
    [554, "player", "But why do we need Monkey Minders?"],
    [589, "Monkey minder", "It's entirely necessary: just take a look at the monkeys. They've been multiplying out of control!"],
    [590, "Monkey minder", "Every time we turn our backs another one of them tries to break free. It's almost as if they're plotting to escape!"],
    [554, "player", "Why have the monkeys been multiplying?"],
    [590, "Monkey minder", "We just don't know. Perhaps it's the weather. Perhaps it's something in the food. Perhaps it's just that time of year."],
    [588, "Monkey minder", "Your guess is as good as ours."],
  ],
  "the Minder, A 7231-7254 and B 7640-7662": [
    [588, "player", "Ook Ook!"],
    [590, "Monkey minder", "Why do you monkeys keep trying to escape? Good thing I've caught you before you got away, you little scoundrel."],
    [588, "player", "Ook!"],
    [588, "Monkey minder", "Let's put you back in your cage where you belong..."],
    [588, "player", "Ok!"],
    [588, "Monkey minder", "What??"],
    [592, "player", "Err ... Ook?"],
    [588, "Monkey minder", "I must be imagining things ... monkeys can't talk."],
  ],
  "the zoo monkey, A 7269-7325 and B 7676-7730": [
    [588, "player", "Hello there, little monkey."],
    [554, "Monkey", "Hello there!"],
    [554, "player", "How would you like to get out of here?"],
    [588, "Monkey", "Escape!? It's all I ever think about!"],
    [588, "player", "That's convenient. When would you like to leave?"],
    [588, "Monkey", "Where will you be taking me?"],
    [592, "player", "Erm ... to the happy, sunny jungle of Karamja..."],
    [588, "Monkey", "Wowee! I was born there you know!"],
    [588, "player", "That's nice. Are you ready to go?"],
    [554, "Monkey", "Yes. Actually, can I bring some of my friends?"],
    [614, "player", "No, I only have space for one."],
    [588, "Monkey", "Pleeeeease?"],
    [614, "player", "No!"],
    [588, "Monkey", "Pretty pleeeeease?"],
    [614, "player", "No!!"],
    [588, "Monkey", "Pretty please with a banana on top?"],
    [589, "player", "Look, I already said no. If you want to come then jump into my backpack."],
    [588, "Monkey", "Ook!"],
  ],
  "let out, A 7334-7355 and B 7741-7749": [
    [588, "Monkey minder", "My word - what are you doing in there?"],
    [589, "player", "I ... er ... I don't know! One minute I was asleep, and the next minute I was here surrounded by monkeys!"],
    [588, "Monkey minder", "Well, don't worry. We'll have you out of there shortly."],
    [588, "player", "Thank you."],
  ],
  "Garkor and the disguise, A 7842-7857 and B 8261-8276": [
    [589, "Garkor", "My my, Zooknock has outdone himself this time. You do look very much like a monkey you know."],
    [588, "player", "I know."],
    [589, "Garkor", "And by happy coincidence you appear to be just the right sort of monkey."],
    [590, "Garkor", "I need you now to seek audience with Awowogei. Claim you are an envoy from the monkeys of Karamja and are seeking an alliance."],
    [588, "Garkor", "You must win his trust if we are to succeed."],
  ],
  "the Elder Guard, A 7870-7886 and B 8287-8302": [
    [554, "Elder Guard", "Grrr ... What do you want?"],
    [588, "player", "I'd like to speak with Awowogei, please."],
    [590, "Elder Guard", "Only the Captain of the Monkey Guard or those he authorises may enter this building. You will need his permission to enter."],
    [554, "player", "Who is the Captain of the Monkey Guard?"],
    [588, "Elder Guard", "He goes by the name of Kruk."],
  ],
  "Kruk, A 8054-8073 and B 8468-8486": [
    [554, "player", "Hello?"],
    [554, "Kruk", "What brings you up here, monkey?"],
    [589, "player", "I have come to seek audience with Awowogei. I am told I need your permission to do so."],
    [589, "Kruk", "That's right - you do. What business have you on our island?"],
    [589, "player", "I am envoy from the monkeys of Karamja. I have come to propose an alliance."],
    [588, "Kruk", "I see. Very well, you look genuine enough. Follow me."],
  ],
  "Awowogei, A 8095-8170 and B 8511-8584": [
    [588, "player", "Greetings, Awowogei."],
    [588, "Awowogei", "Greetings, visitor. What brings you to my island?"],
    [589, "player", "I am an envoy from the monkeys of Karamja. We wish to propose an alliance."],
    [590, "Awowogei", "I see. Ours is a strong and mighty lineage of monkey, visitor. We clearly do not need your offer of an alliance."],
    [588, "player", "Awowogei, please consider my offer carefully."],
    [590, "player", "We offer strength in numbers and our island would serve as a northern platform for defence. All that we ask for in return is peace."],
    [589, "Uwogo", "I don't believe him, Awowogei. Never trust a northern monkey."],
    [554, "Awowogei", "What is your opinion, Murowoi?"],
    [588, "Muruwoi", "I think he seems trustworthy, sir."],
    [589, "Awowogei", "I must admit, I have always regarded your kind as our inferior cousins, visitor."],
    [589, "Awowogei", "However, I am well aware that you may have a few things to offer."],
    [571, "Uwogo", "Don't listen to him, Awowogei!"],
    [614, "Awowogei", "Be silent, Uwogo."],
    [589, "Awowogei", "I have heard your kind are exceptionally resourceful. I wish to put this reputation to the test."],
    [589, "Awowogei", "You must be well aware your kind are hunted and trapped almost everywhere."],
    [589, "Awowogei", "In particular you may have heard of such activities in a city known to the humans as Ardougne."],
    [589, "Awowogei", "There are several of your kind kept captive there. I challenge you to free one and return it to me."],
    [554, "player", "How am I meant to free one of them?"],
    [588, "Awowogei", "This is for you to decide, visitor."],
    [588, "player", "Very well. I will be back later, with one of the captives."],
  ],
  "the hand-in, A 8184-8214 and B 8601-8631": [
    [554, "Awowogei", "Have you brought with you a captive?"],
    [588, "player", "Yes, I have."],
    [567, "Awowogei", "Well done!"],
    [590, "Awowogei", "You have shown yourself to be very resourceful. You have managed to complete an extremely long journey remarkably quickly."],
    [588, "player", "Thank you."],
    [589, "Awowogei", "You are clearly well acquainted with the ways of this world. We will talk more on this later."],
    [589, "Awowogei", "In the meantime, feel free to remain as long as you like on my island."],
    [588, "player", "What about the proposed alliance, Awowogei?"],
    [590, "Awowogei", "I must think upon it some more and discuss the matter with my advisers. We will contact you when we are ready."],
  ],
  "leaving the throne room, A 8225-8231 and B 8643-8650": [
    [554, "Elder Guard", "Grrr ... What do you want?"],
    [588, "player", "I would like to leave now."],
    [588, "Elder Guard", "As you wish."],
  ],
  "Garkor after the hand-in, A 8249-8268 and B 8666-8684": [
    [589, "Garkor", "Well done on winning Awowogei's trust. I overheard everything from here."],
    [588, "Garkor", "However, your efforts may be in vain..."],
    [588, "player", "What do you mean?"],
    [590, "Garkor", "Progress in the caves has been slow. Whilst you were in Ardougne, Bunkwicket and Waymottin overheard a slightly disturbing conversation."],
    [588, "player", "Who was speaking? What was said?"],
    [588, "Garkor", "Listen closely whilst I narrate the details..."],
  ],
};

const talkOf = (name) => RECORDED[Object.keys(RECORDED).find((key) => key.startsWith(name))];
/** "No problem." is the Wiki's: the recorded player walked off at "Thank you.". */
const NOT_RECORDED = [[589, "Monkey minder", "No problem."]];
/** The monkey in the backpack speaks up at random moments; "The what?" answers its bad dream. */
const withoutPassenger = (lines) => lines.filter(([, speaker, text]) => !speaker.startsWith("The monkey in your backpack") && text !== "The what?");

test("every recorded talk of the chapter, with its words and chat heads", async (t) => {
  const mage = await envoy(t, [2805, 9143, 0]);
  assert.deepEqual(await talk(mage, ZOOKNOCK, { picks: ["Can you make another monkey talisman?", "Yes"] }), talkOf("another greegree"));

  const f = await envoy(t, [2807, 2762, 0]);
  assert.deepEqual(await talk(f, GARKOR), talkOf("Garkor"));
  f.player.moveTo(new h.core.Location(2802, 2756, 0));
  assert.deepEqual(await talk(f, ELDER_GUARD), talkOf("the Elder Guard"));
  f.player.moveTo(new h.core.Location(2726, 2764, 0));
  assert.deepEqual(await talk(f, KRUK), talkOf("Kruk"));
  assert.deepEqual(tile(f), [2802, 2762, 0], "A 8081");
  assert.deepEqual(await throne(f), talkOf("Awowogei"));

  f.player.moveTo(new h.core.Location(...OUTSIDE_PEN));
  h.ticks(f, 2);
  assert.deepEqual(await talk(f, MINDER), talkOf("the Minder"));
  assert.deepEqual(tile(f), PEN);
  assert.deepEqual(await talk(f, ZOO_MONKEY), talkOf("the zoo monkey"));
  assert.equal(carried(f), 1);
  h.core.EquipPacketListener.unequip(f.player, h.core.Equipment.WEAPON_SLOT);
  h.ticks(f, 3);
  assert.deepEqual(withoutPassenger(await talk(f, MINDER)), [...talkOf("let out"), ...NOT_RECORDED]);
  f.player.setLocation(new h.core.Location(2802, 2763, 0)); // No teleport: the monkey doesn't survive one.
  await wear(f, GREEGREE, "Hold");
  assert.deepEqual(withoutPassenger(await throne(f)), talkOf("the hand-in"));
  f.player.setLocation(new h.core.Location(2802, 2759, 0));
  assert.deepEqual(withoutPassenger(await talk(f, ELDER_GUARD)), talkOf("leaving the throne room"));
  f.player.setLocation(new h.core.Location(2807, 2762, 0));
  const debrief = talkOf("Garkor after the hand-in");
  assert.deepEqual(await talk(f, GARKOR, { limit: debrief.length }), debrief);
});

/** What the monkey in the backpack says, by the alternative drawn, and the player's answer. */
const CHATTER = [
  [[588, "I'm tired!"]], // A 8090
  [[588, "I'm hungry!"]], // A 7391
  [[571, "*snore* ... Ook? Argh!! It's the Shaihakan!"], [554, "The what?"], [592, "Oh, nothing - it was just a bad dream..."]], // A 7502-7509
  [[554, "Are we nearly there yet?"]], // A 7861
  [[567, "In the jungle, the mighty jungle..."]], // B 7791
  [[589, "It's really crowded in here!"]], // not recorded: the default head
];

test("Zooknock makes a greegree with his recorded heads, whichever item comes first", async (t) => {
  const TALISMAN = 4023, BONES = 3183;
  const hand = (f, itemId, options) => hear(f, () => h.dispatch(f, { type: "item_on_npc", targetIndex: f.zooknock.getIndex(), itemId,
    slot: f.player.getInventory().getSlotForItemId(itemId), widgetId: 149 << 16 }), options);
  const making = async (order) => {
    const f = await envoy(t, [2805, 9143, 0], { items: [TALISMAN, BONES] });
    f.zooknock = beside(f, ZOOKNOCK);
    await hear(f, () => h.talk(f, f.zooknock), { picks: ["Can you make another monkey talisman?", "Yes"] });
    const lines = [];
    for (const itemId of order) lines.push(...await hand(f, itemId));
    return lines.filter(([, speaker]) => speaker === "Zooknock");
  };
  const whole = talkOf("the making of a greegree");
  assert.deepEqual(await making([TALISMAN, BONES]), whole);
  assert.deepEqual(await making([BONES, TALISMAN]), [...talkOf("the remains first"), ...whole.slice(2)]);
});

test("the Minder tells a human about the monkeys with the recorded heads", async (t) => {
  const f = await envoy(t, OUTSIDE_PEN, { worn: null });
  // Ours closes the talk after the introduction and opens his menu on the next; live goes straight on to it (C 8453).
  const lines = [...await talk(f, MINDER), ...await talk(f, MINDER, { picks: ["Why have the monkeys been multiplying?"] })];
  // Live says "Hello." (C 8430), the Wiki's transcript "Hello, sir.": not the recorded words, so the default head.
  assert.deepEqual(lines.filter(([, , text]) => text !== "Hello, sir."), talkOf("a human and the Minder"));
});

test("the monkey in the backpack speaks with its recorded heads", async (t) => {
  const { startTranscript } = require("../plugins/quests/QuestRuntime");
  const api = h.PM.getPluginApi?.() ?? { core: h.core, emitCustomEvent: h.PM.emitCustomEvent.bind(h.PM) };
  for (const [index, expected] of CHATTER.entries()) {
    const f = await envoy(t, [2807, 2762, 0]);
    const random = Math.random;
    Math.random = () => (index + 0.5) / CHATTER.length;
    let lines;
    try {
      lines = await hear(f, () => startTranscript(api, f.player, PASSENGER, "Monkey (Monkey Madness I)", "random-dialogue"), { quiet: 3 });
    } finally {
      Math.random = random;
    }
    assert.deepEqual(lines.map(([head, , text]) => [head, text]), expected);
  }
});

test("every head in the data is one of those above", () => {
  const data = require("../plugins/quests/data/monkey-madness-i-chatheads.json"), heard = {};
  const hears = (speaker, head, text) => { (heard[speaker] ??= {})[text] = head; };
  for (const lines of Object.values(RECORDED)) for (const [head, speaker, text] of lines) hears(speaker, head, text);
  for (const lines of CHATTER) for (const [head, text] of lines) if (head !== 589) hears(text === "The what?" ? "player" : "The monkey in your backpack...", head, text);
  assert.deepEqual(data, heard);
});

test("a line of another chapter keeps its head", async (t) => {
  // "Thank you." is 588 to the Minder and Awowogei; elsewhere the quests' general 567 stands.
  const event = async (page, variant) => {
    const line = { player: null, step: { player: "Thank you." }, text: "Thank you.", playing: { page, variant }, npcId: -1, skip: false };
    line.player = (await envoy(t, [2807, 2762, 0])).player;
    h.PM.emitCustomEvent("npc-dialogue:line", line);
    return line.expression;
  };
  assert.equal(await event("Monkey Madness I", "chapter-3-escaping-the-cage"), 588);
  assert.equal(await event("Monkey Madness I", "chapter-1-talking-to-king-narnode"), 567);
  assert.equal(await event("Cook's Assistant", "chapter-3-escaping-the-cage"), 567);
});

test("the Minder shakes his head as his last line opens, and the player doesn't (A 7254, B 7662)", async (t) => {
  const f = await envoy(t, OUTSIDE_PEN);
  const minder = beside(f, MINDER), shakes = [];
  const animate = minder.performAnimation;
  minder.performAnimation = function (animation) { shakes.push([animation.getId(), h.shown(f)?.text]); return animate.call(this, animation); };
  let open = null;
  await hear(f, () => h.talk(f, minder), { each: ({ text }) => { open = text; if (text.startsWith("I must be")) assert.equal(shakes.length, 1, "as the line opens"); else assert.equal(shakes.length, 0, text); } });
  assert.equal(open, talkOf("the Minder").at(-1)[2]);
  assert.deepEqual(shakes.map(([id]) => id), [SHAKES_HEAD]);
  assert.ok(!f.animations.some(({ id }) => id === SHAKES_HEAD), "the player's own animation");
});

test("Awowogei takes the monkey with its ook as his thanks open (A 8193, B 8609)", async (t) => {
  const f = await envoy(t, [2802, 2763, 0], { items: [MONKEY], attributes: { [quest("awowogei-met")]: true } });
  let taken = null;
  await hear(f, () => h.clickObject(f, ...THRONE), { each: ({ text }) => {
    if (text === "Well done!") taken = [carried(f), sounds(f, OOKS_SOUND).length, sounds(f, OOKS_SOUND)[0] === f.tick];
    else if (taken === null) assert.deepEqual([carried(f), sounds(f, OOKS_SOUND).length], [1, 0], text);
  } });
  assert.deepEqual(taken, [0, 1, true]);
  assert.equal(sounds(f, OOKS_SOUND).length, 1, "once");
});

test("Kruk's gate opens on the tick his line closes (A 7761-7768, B 8178-8184)", async (t) => {
  const f = await envoy(t, [2721, 2765, 0]);
  await h.clickObject(f, ...GATE);
  assert.deepEqual([f.heads[NPC_HEAD], h.shown(f).who, h.shown(f).text], [614, "Kruk", "Open the gates! A monkey wishes to pass!"]);
  assert.deepEqual(sounds(f, GATE_SOUND), []);
  await h.continueLine(f);
  assert.equal(h.shown(f), null);
  assert.deepEqual(sounds(f, GATE_SOUND), [f.tick]);
  h.ticks(f, 4);
  assert.deepEqual(tile(f), [2721, 2768, 0]);
});

test("Kruk is greeted only when he is asked for the audience, and the wrong monkey is still turned away", async (t) => {
  const ordered = { [quest("garkor-disguised")]: true };
  const wrong = await talk(await envoy(t, [2726, 2764, 0], { worn: GORILLA_GREEGREE, attributes: ordered }), KRUK);
  assert.deepEqual(wrong.map(([, , text]) => text).filter((text) => text === "Hello?" || text === "Stop wasting my time."), ["Hello?", "Stop wasting my time."]);
  const early = await talk(await envoy(t, [2726, 2764, 0]), KRUK);
  assert.deepEqual(early.map(([, , text]) => text).filter((text) => text === "Hello?").length, 1);
  assert.ok(early.at(-1)[2].startsWith("You would do better to explore elsewhere"));
});

test("two Continues in one tick: one ook and one monkey, one opening of the gate", async (t) => {
  const twice = async (f) => {
    const packet = { type: "dialogue_continue", widgetId: (f.player.getPacketSender().getChatboxGroupId() << 16) | 5, childIndex: -1 };
    await f.connection.dispatch([packet, { ...packet }]);
    h.tick(f);
  };
  const f = await envoy(t, [2802, 2763, 0], { items: [MONKEY, MONKEY], attributes: { [quest("awowogei-met")]: true } });
  await h.clickObject(f, ...THRONE);
  while (h.shown(f)?.text !== "Yes, I have.") await h.continueLine(f);
  await twice(f);
  h.ticks(f, 3);
  assert.deepEqual([carried(f), sounds(f, OOKS_SOUND).length], [1, 1]);
  const gate = await envoy(t, [2721, 2765, 0]);
  await h.clickObject(gate, ...GATE);
  await twice(gate);
  h.ticks(gate, 6);
  assert.equal(sounds(gate, GATE_SOUND).length, 1);
  assert.deepEqual(tile(gate), [2721, 2768, 0]);
});
