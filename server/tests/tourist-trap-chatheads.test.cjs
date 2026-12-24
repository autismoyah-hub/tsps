// Run after `yarn build`: node --test tests/tourist-trap-chatheads.test.cjs
//
// The Tourist Trap's chat heads as six rsprox.com recordings (rev 243) show them; they agree on every line. The ticks
// are c4d5249a9b7c4705a3eb9f0c0816b148's. Real packets, every plugin, the real transcripts.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const CHATHEADS = require("../plugins/quests/data/tourist-trap-chatheads.json");
const { h, PASS, GATE, CAMP, BEDABIN, setup, enter, play, roll, useOnLoc, useOnNpc } = require("./tourist-trap-harness.cjs");
before(setup);
after(h.teardown);

const IRENA = 6233, HAPPY_IRENA = 6234, CAPTAIN = 4635, SLAVE = 4632, ESCAPING_SLAVE = 4633, CAVE_GUARD = 4663, AL_SHABIM = 4637, SIAD = 15049;
const BEDABIN_GUARD = 4638, ANA = 6230, DRIVER = 4653;
/** Only the guards the map puts at the cave opening take the pineapple. */
const CAVE_GUARD_TILE = [3279, 9416, 0];
const AT_CAVE = [3279, 9415, 0], OFFICE = [3291, 3031, 1], AT_CART = [3286, 3022, 0], BY_ANA = [3302, 9465, 0], AT_LIFT = [3292, 9424, 0], AT_WINCH = [3280, 3018, 0];
const CLOTHES = ["DESERT_SHIRT", "DESERT_ROBE", "DESERT_BOOTS"];
const MATERIALS = ["TECHNICAL_PLANS", "HAMMER", "BRONZE_BAR"];
const GO = "Yeah, okay, let's give it a go.";
const AT_TENT = [3169, 3045, 0], TENT_DOOR = [2700, [3169, 3046], 1];
const beside = ([x, y, z]) => [x + 1, y, z];

/** [talk, npc, options for the player, picks, the heads of its spoken lines in order]. */
const TALKS = [
  ["Irena, ticks 14487-14534", IRENA, { stage: 0, at: PASS }, ["What's the matter?", "Yes."], [610, 588, 612, 588, 611, 610, 567, 568, 554, 577]],
  ["the captain, ticks 14601-14667", CAPTAIN, { stage: 1, at: GATE },
    ["Wow! A real captain!", "I'd love to work for a tough guy like you!", "Can't I do something for a strong Captain like you?",
      "Sorry Sir, I don't think I can do that.", "It's a funny captain who can't fight his own battles!"],
    [588, 588, 588, 588, 588, 588, 591, 610, 590, 554, 614]],
  ["the slave, ticks 14855-14966 and 15266-15298", SLAVE, { stage: 5, at: CAMP, items: CLOTHES },
    ["I've just arrived.", "Oh yes, that sounds interesting.", "What's that then?", "I can try to undo them for you.", "It's funny you should say that...", GO, "Yes, I'll trade."],
    [589, 554, 570, 588, 568, 588, 591, 588, 556, 576, 588, 13967, 588, 555, 554, 567, 571, 555, 590, 554, 588, 588, 588, 588, 569, 588, 588]],
  ["the slave again, ticks 15181-15266", SLAVE, { stage: 6, at: CAMP, items: CLOTHES }, [GO], [555, 588, 588, 588]],
  ["the cave guard, ticks 15380-15427", CAVE_GUARD, { stage: 9, at: AT_CAVE, robes: true },
    ["I'd like to mine in a different area.", "Yes sir, you're quite right sir.", "Yes sir, we understand each other perfectly."],
    [614, 588, 570, 588, 569, 569, 588, 588, 589]],
  ["Al Shabim, ticks 15676-15730", AL_SHABIM, { stage: 10, at: BEDABIN }, ["I am looking for a pineapple.", "Yes, I'm interested."],
    [588, 568, 588, 556, 592, 591, 591, 592, 567, 589, 568]],
  ["Captain Siad, ticks 15844-15895", SIAD, { stage: 11, at: OFFICE, robes: true, attributes: { "the-tourist-trap:searched-bookcase": true } },
    ["I wanted to have a chat?", "You seem to have a lot of books!", "So, you're interested in sailing?", "I could tell by the cut of your jib."],
    [614, 567, 614, 567, 614, 588, 568, 588, 567, 567]],
  ["Al Shabim and the plans, ticks 16074-16115", AL_SHABIM, { stage: 12, at: BEDABIN, items: MATERIALS, feathers: 50 },
    ["Yes, I'm very interested.", "Yes, I'm kind of curious."], [588, 590, 590, 588, 569, 588, 591, 590]],
  ["Al Shabim and the dart, ticks 16246-16312", AL_SHABIM, { stage: 15, at: BEDABIN, items: ["PROTOTYPE_DART", "TECHNICAL_PLANS", "BEDABIN_KEY"] }, [],
    [588, 588, 588, 588, 589, 568, 589, 588]],
  ["the pineapple, ticks 16496-16514", CAVE_GUARD, { stage: 16, at: AT_CAVE, robes: true, items: ["TENTI_PINEAPPLE"] }, [], [592, 569, 554, 567]],
  ["the driver, ticks 17151-17253", DRIVER, { stage: 25, at: AT_CART, robes: true },
    ["Nice cart.", "One wagon wheel says to the other, 'I'll see you around'.", "'One good turn deserves another'", "Fired... no, shot perhaps!",
      "In for a penny in for a pound.", "Well, you see, it's like this...", "Prison riot in ten minutes, get your cart out of here!", "You can't leave me here, I'll get killed!"],
    [588, 554, 568, 567, 588, 567, 567, 568, 567, 567, 567, 592, 575, 588, 571, 588, 576]],
  ["Irena and Ana, ticks 17339-17392", IRENA, { stage: 26, at: PASS, items: ["ANA_IN_A_BARREL"] }, ["Fletching.", "Fletching."],
    [588, 13967, 569, 569, 569, 568, 567, 567]],
];

const plain = (text) => text.replace("finishing them all off.", "finishing them all of.").replace(/<br>/g, " ").replace(/<[^>]*>/g, "").replace(/\s+/g, " ").trim();
const keyOf = (spoken, text) => `${spoken ? "player" : "npc"}: ${plain(text)}`;
/** Every line the talks below showed, so that the last test can tell whether one of the recorded lines was left out. */
const heard = new Set();
function headsOf(lines) {
  const spoken = lines.filter(({ who, npcId }) => who === "PLAYER" || npcId !== undefined);
  for (const { who, text } of spoken) heard.add(keyOf(who === "PLAYER", text));
  return spoken.map(({ head }) => head);
}
function player(t, { feathers = 0, ...options }) {
  const f = enter(t, { login: true, ...options });
  if (feathers) f.player.getInventory().adds(h.core.ItemIdentifiers.FEATHER, feathers);
  return f;
}

for (const [name, npc, options, picks, expected] of TALKS) {
  test(`${name}: every line has its recorded head`, async (t) => {
    const f = player(t, options);
    roll(t, 0);
    if (npc === IRENA) h.spawn(f, HAPPY_IRENA, beside(beside(options.at)));
    await h.talk(f, h.spawn(f, npc, npc === CAVE_GUARD ? CAVE_GUARD_TILE : beside(options.at)));
    const lines = await play(f, picks);
    assert.deepEqual(headsOf(lines), expected, JSON.stringify(lines.map(({ who, text, head }) => [who, head, text.slice(0, 50)])));
  });
}

test("Ana into her barrel, ticks 16724-16729", async (t) => {
  const f = player(t, { stage: 18, at: BY_ANA, robes: true, items: ["BARREL"] });
  await useOnNpc(f, "BARREL", h.spawn(f, ANA, beside(BY_ANA)));
  assert.deepEqual(headsOf(await play(f)), [614, 616]);
});

test("the guard at the lift, ticks 16906-16974", async (t) => {
  const f = player(t, { stage: 21, at: AT_LIFT, robes: true, items: ["ANA_IN_A_BARREL"] });
  await useOnLoc(f, "ANA_IN_A_BARREL", 18951, [3292, 9423]);
  assert.deepEqual(headsOf(await play(f, ["Yes please.", "I said you were very gregarious!"])), [554, 588, 588, 614, 573, 592, 575, 614, 614, 567, 614, 569, 589, 589]);
});

test("Ana in her barrel by the cart, up the winch and beside it, ticks 16877, 17097 and 17111", async (t) => {
  for (const [stage, at, id, tile] of [[20, [3302, 9417, 0], 2681, [3303, 9418]], [22, AT_WINCH, 18888, [3279, 3017]], [23, AT_WINCH, 18963, [3278, 3017]]]) {
    const f = player(t, { stage, at, robes: true });
    await h.clickObject(f, id, tile, 2);
    assert.deepEqual(headsOf(await play(f)), [614], `stage ${stage}`);
  }
});

test("the driver once he has agreed, 8292afa5a81342a999bd711229848baf tick 6928", async (t) => {
  const f = player(t, { stage: 25, at: AT_CART, robes: true, attributes: { "the-tourist-trap:driver-agreed": true } });
  await h.talk(f, h.spawn(f, DRIVER, beside(AT_CART)));
  assert.deepEqual(headsOf(await play(f)), [588]);
});

test("the Bedabin Nomad Guard at the tent, ticks 16152-16156", async (t) => {
  const f = player(t, { stage: 13, at: AT_TENT, items: MATERIALS, feathers: 50 });
  h.spawn(f, BEDABIN_GUARD, beside(AT_TENT));
  await h.clickObject(f, ...TENT_DOOR);
  assert.deepEqual(headsOf(await play(f)), [567, 567]);
});

test("the talks above show every line that has a recorded head", () => {
  const recorded = Object.entries(CHATHEADS).flatMap(([speaker, lines]) => Object.keys(lines).map((text) => keyOf(speaker === "player", text)));
  assert.deepEqual(recorded.filter((line) => !heard.has(line)), []);
});
