// From server/: node --test tests/ides-of-milk-rev243-parity.test.cjs (after yarn build).
// The Ides of Milk against rsprox.com 1d928f8f: the fades into and out of the bull's field, the journal pages it opened and the
// scroll. The fight itself is in ides-of-milk-parity.test.cjs.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { ItemIdentifiers: I } = require("../dist/util/ItemIdentifiers");
const { NpcIdentifiers: N } = require("../dist/util/NpcIdentifiers");

const GATE = 60763, GATE_TILE = [3262, 3294], AT = [3261, 3294, 0];
const STAGE = { bullTask: 18, brutusDead: 20, complete: 22 };
const BUSY = 12393, MINIMAP = 6719;
const OVERLAY_UID = (161 << 16) | 1, FADE = 174;
const BOX_CONTINUE = (229 << 16) | 4;
const FADE_OUT = [0, 255, 0, 0, 50], FADE_IN = [0, 0, 0, 255, 50];
const TAG = "You notice a strange tag float to the ground as the bull falls. It reads 'Brutus'.";

before(() => { h.key = "the_ides_of_milk"; return h.setup([[3262, 3294], [3254, 3270], [3240, 3260]]); });
after(() => h.teardown());

function actor(t, stage, options = {}) {
  const f = h.actor(t, { done: [], stage, at: AT, attributes: { "ides-of-milk:stage-schema": 1 }, ...options });
  const sender = f.player.getPacketSender(), mount = sender.mountSubInterface.bind(sender);
  f.fades = [];
  t.mock.method(sender, "mountSubInterface", (uid, group, type, extra) => {
    if (uid === OVERLAY_UID && group === FADE) f.fades.push([f.tick, extra.postScripts[0].args]);
    return mount(uid, group, type, extra);
  });
  h.ticks(f, 3);
  return f;
}
const since = (f, start, list) => list.filter(([tick]) => tick >= start).map(([tick, value]) => [tick - start, value]);
const varbit = (f, id) => f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === id).map((c) => [c.tick, c.args[1]]);
const boxContinue = (f) => f.calls.filter((c) => c.name === "sendString" && c.args[1] === BOX_CONTINUE).map((c) => [c.tick, c.args[0]]);
const inField = (f) => f.player.getArea()?.constructor.name === "BullArena";
const bull = (f) => [...h.core.World.getNpcs()].find((npc) => npc?.getId() === N.BRUTUS && npc.getArea?.() === f.player.getArea());
const freed = (f) => {
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  assert.equal(f.player.isUntargetable(), false);
  assert.equal(f.player.getPacketSender().getVarbit(BUSY) || 0, 0);
  assert.equal(f.player.getPacketSender().getVarbit(MINIMAP) || 0, 0);
};

/** Opens the pen's gate; f.start is the tick of the Yes (1163, 1555). */
async function release(f, question) {
  await h.clickObject(f, GATE, GATE_TILE);
  assert.equal(h.shown(f)?.title, question);
  await h.choose(f, "Yes.");
  f.start = f.tick;
}

test("both entries fade out under a held box and fade in with it continuable, the bull waiting for it", async (t) => {
  for (const [stage, question, entry] of [
    [STAGE.bullTask, "Release the bull?", "The bull enters. The cows scatter."],
    [STAGE.complete, "Release Brutus?", "Brutus enters. The cows scatter."],
  ]) {
    const f = actor(t, stage);
    await release(f, question);
    await h.continueLine(f); // the box cannot be continued yet
    assert.equal(inField(f), false);
    h.tick(f);
    assert.equal(inField(f), true, "1165, 1557");
    h.ticks(f, 2);
    assert.deepEqual(since(f, f.start, f.fades), [[0, FADE_OUT], [4, FADE_IN]], entry);
    assert.deepEqual(since(f, f.start, boxContinue(f)), [[0, ""], [4, "Click here to continue"]]);
    assert.equal(h.shown(f)?.text, entry);
    assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
    assert.equal(f.player.isUntargetable(), true);
    await h.continueLine(f);
    assert.equal(h.shown(f), null);
    freed(f);
    h.ticks(f, 3);
    assert.ok(!f.player.getPacketSender().getSubInterfaceAt(OVERLAY_UID), "the overlay is gone");
  }
});

test("walking off without continuing the box starts the fight too", async (t) => {
  const f = actor(t, STAGE.bullTask);
  await release(f, "Release the bull?");
  h.ticks(f, 4);
  await f.connection.dispatch([{ type: "move", worldX: 3259, worldY: 3289, modifierFlags: 0 }]);
  h.ticks(f, 2);
  assert.equal(h.shown(f), null);
  freed(f);
});

/** In the field with the bull dead; f.dead is the tick he goes (1236). */
async function killed(t) {
  const f = actor(t, STAGE.bullTask);
  await release(f, "Release the bull?");
  h.ticks(f, 4);
  await h.continueLine(f);
  h.ticks(f, 3);
  const npc = bull(f);
  assert.ok(npc);
  npc.getCombat().addDamage(f.player, npc.getMaxHitpoints());
  npc.setHitpoints(0);
  if (!npc.isDyingReturn?.()) npc.appendDeath();
  for (let i = 0; i < 12 && h.stage(f) !== STAGE.brutusDead; i++) h.tick(f);
  assert.equal(h.stage(f), STAGE.brutusDead);
  f.dead = f.tick;
  assert.equal(bull(f), undefined);
  assert.deepEqual(f.messages.filter((m) => m.text === TAG).length, 1);
  assert.equal(h.shown(f), null, "the box follows a tick later");
  h.tick(f);
  assert.equal(h.shown(f)?.text, TAG, "1237");
  f.fades.length = 0;
  return f;
}

test("the tag's box is read in the field, then the player fades out to the same tile outside it", async (t) => {
  const f = await killed(t);
  h.ticks(f, 6);
  assert.equal(inField(f), true, "nothing happens while the box is up");
  const tile = f.player.getLocation().clone();
  await h.continueLine(f);
  const start = f.tick; // 1240
  assert.equal(h.shown(f), null);
  h.ticks(f, 2);
  assert.equal(inField(f), true);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), true);
  h.tick(f);
  assert.equal(inField(f), false, "1243");
  assert.ok(f.player.getLocation().equals(tile));
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), true, "still dark");
  h.ticks(f, 2);
  assert.deepEqual(since(f, start, f.fades), [[1, FADE_OUT], [5, FADE_IN]], "1241, 1245");
  assert.deepEqual(since(f, start, varbit(f, MINIMAP)), [[2, 2], [5, 0]], "1242, 1245");
  assert.deepEqual(since(f, start, varbit(f, BUSY)), [[2, 1], [5, 0]]);
  freed(f);
  h.ticks(f, 3);
  assert.ok(!f.player.getPacketSender().getSubInterfaceAt(OVERLAY_UID));
});

test("walking off with the tag's box up leaves the field the same way", async (t) => {
  const f = await killed(t);
  await f.connection.dispatch([{ type: "move", worldX: 3259, worldY: 3289, modifierFlags: 0 }]);
  h.ticks(f, 8);
  assert.equal(inField(f), false);
  assert.deepEqual(f.fades.map(([, args]) => args), [FADE_OUT, FADE_IN]);
  freed(f);
});

test("a teleport or logout at any tick of the way out leaves nothing dark or held", async (t) => {
  for (let after = 0; after < 5; after++) for (const how of ["teleport", "logout"]) {
    const f = await killed(t);
    await h.continueLine(f);
    h.ticks(f, after);
    if (how === "teleport") f.player.moveTo(new h.core.Location(3222, 3218, 0));
    else h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    h.ticks(f, 9);
    const label = `${how} ${after} ticks on`;
    assert.equal(inField(f), false, label);
    assert.ok(!f.player.getPacketSender().getSubInterfaceAt(OVERLAY_UID), label);
    freed(f);
    assert.equal(h.stage(f), STAGE.brutusDead, label);
    if (how === "teleport") assert.equal(f.player.getLocation().getX(), 3222, label);
  }
});

test("a logout at any tick of the way in leaves nothing dark or held", async (t) => {
  for (let after = 0; after < 5; after++) {
    const f = actor(t, STAGE.bullTask);
    await release(f, "Release the bull?");
    h.ticks(f, after);
    h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    h.ticks(f, 6);
    assert.equal(inField(f), false);
    assert.ok(!f.player.getPacketSender().getSubInterfaceAt(OVERLAY_UID), `${after} ticks on`);
    freed(f);
    assert.equal(h.stage(f), STAGE.bullTask);
  }
});

const MET = ["<str>I have met an enigmatic man by the name of Cassius lurking", "<str>around Farmer Fred's farm in Lumbridge.",
  "<str>Cassius has offered me the chance to share the profits of", "<str>his upcoming milk business, in exchange for a bit of help", "<str>setting it up."];
const BOOK = ["<str>Having spoken to Seth and Gillie Groats, I found that they", "<str>raise their animals following a set of principles that Seth",
  "<str>keeps in a book. I took that book to Cassius as it may have", "<str>been useful to his budding milk business."];
const SAMPLE = ["<str>Having returned Seth's book to Cassius, he then offered me", "<str>a sample of the milk we will be selling. It wasn't the most",
  "<str>pleasant thing to drink, but I managed to finish it."];
const PERMIT = ["<str>The next step in getting our business set up was to get a", "<str>business permit. To that end, Cassius sent me to the Duke of",
  "<str>Lumbridge with another milk sample, aiming to convince him to", "<str>let us begin trading.",
  "<str>I spoke to the Duke of Lumbridge about getting a business", "<str>permit for Cassius' future milk empire, but unfortunately the",
  "<str>Duke couldn't grant us one without us speaking to the Groats", "<str>family first.",
  "<str>I spoke to Gillie at the Duke of Lumbridge's request, and she", "<str>asked me to drink the milk sample so that she could get a",
  "<str>sense of the quality of the milk. It wasn't pleasant, but", "<str>seemed to bring her around to my cause."];
const GROATS = { "quest.the_ides_of_milk.seth": 1, "quest.the_ides_of_milk.gillie": 1 };
const PAGES = [
  [612, 3, {}, [], [...MET, "<col=000080>I need to go and speak to <col=800000>Gillie and Seth Groats<col=000080> to research",
    "<col=000080>their <col=800000>animal husbandry<col=000080> techniques. Apparently <col=800000>Cassius<col=000080>",
    "<col=000080>already has an inside man in the Groats operation, <col=800000>Brutus<col=000080>."]],
  [764, 4, GROATS, [], [...MET, "<col=000080>Having spoken to the Groats family, it seems they follow a",
    "<col=000080>number of principles with their animal care. <col=800000>Seth<col=000080> mentioned he",
    "<col=000080>had a book on a shelf in his house. <col=800000>Cassius<col=000080> might want to read", "<col=000080>it."]],
  [779, 4, GROATS, [I.THE_GROATS_PRINCIPLES], [...MET, "<col=000080>Having spoken to the Groats family, it seems they follow a",
    "<col=000080>number of principles with their animal care. I should take", "<col=000080><col=800000>Seth's book<col=000080> back to <col=800000>Cassius<col=000080>."]],
  [897, 8, GROATS, [], [...MET, ...BOOK, "<col=000080>I've tried <col=800000>Cassius's<col=000080> milk sample. I should let him know my", "<col=000080>thoughts."]],
  [917, 10, GROATS, [I.MILK_SAMPLE_3], [...MET, ...BOOK, ...SAMPLE, "<col=800000>Cassius<col=000080> has asked me to take a second sample of milk to the",
    "<col=000080><col=800000>Duke of Lumbridge<col=000080>, so that we can convince him to grant us", "<col=000080>our <col=800000>business permit<col=000080>."]],
  [1173, 18, GROATS, [], [...MET, ...BOOK, ...SAMPLE, ...PERMIT, "<col=800000>Gillie<col=000080> does need another favour. There is a rather <col=800000>aggressive",
    "<col=800000>bull<col=000080> that she has penned in her field that she has asked me to", "<col=000080><col=800000>deal with<col=000080>."]],
  [1249, 20, GROATS, [], [...MET, ...BOOK, ...SAMPLE, ...PERMIT, "<str>Gillie sent me to deal with the aggressive bull that she had",
    "<str>fenced in her field. It was a tough fight but I brought the", "<str>beast down. Unfortunately it turned out the the bull was",
    "<str>Brutus, who I believed to be Cassius business partner.",
    "<col=000080>I have killed <col=800000>Brutus<col=000080>, the aggressive bull. I should return to",
    "<col=000080><col=800000>Gillie<col=000080> and ask her again about the <col=800000>permit<col=000080>."]],
];
const journal = (f) => h.QuestRuntime.journalWidgets(h.quest(), f.player)[1].staticChildren.map((line) => line.text);

test("the journal is the recorded one at every stage it was opened", (t) => {
  for (const [at, stage, attributes, items, lines] of PAGES) {
    assert.deepEqual(journal(actor(t, stage, { attributes: { "ides-of-milk:stage-schema": 1, ...attributes }, items })), lines, `tick ${at}`);
  }
});

test("a stage the recording never opened it at keeps its own words, one navy tag a line", (t) => {
  const lines = journal(actor(t, 3, { attributes: { "ides-of-milk:stage-schema": 1, "quest.the_ides_of_milk.seth": 1 } }));
  assert.deepEqual(lines, ["<col=000080>Cassius wants me to learn how the <col=800000>Groats<col=000080> family", "<col=000080>make their animals so productive.", "",
    "<str>I spoke to Seth Groats about his principles.</str>", "<col=000080>I should speak to <col=800000>Gillie Groats<col=000080> in the cow field."]);
});

test("the scroll shows the sample at zoom 400", (t) => {
  const f = actor(t, 21);
  h.quest().complete(f.player);
  h.tick(f);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendItemOnInterfaces" && c.args[0] === ((153 << 16) | 5)).map((c) => c.args.slice(1, 3)), [[I.MILK_SAMPLE_3, 400]], "tick 1392");
});
