// From server/: node --test tests/prince-ali-rescue-rev243-parity.test.cjs (after yarn build).
// Prince Ali Rescue against two rev 243 recordings of a whole run, rsprox 011907e1 and 02f343d4 (ticks
// below; docs/quests/prince-ali-rescue/README.md). Talks, item uses and gate clicks are client packets.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const LEELA = 4274, NED = 4280, AGGIE = 4284, HASSAN = 4285, JOE = 11577, KELI = 11578, PRINCE = 11579;
const ROPE = 954, COINS = 995, SKIRT = 1013, BEER = 1917, FLOUR = 1933, WATER = 1929, BERRIES = 1951, WOOL = 1759, CLAY = 1761,
  BAR = 2349, ASHES = 592, KEY = 2418, WIG = 2419, GREY_WIG = 2421, PRINT = 2423, PASTE = 2424;
const DISGUISE = [WIG, SKIRT, PASTE];
const FURNACE = 24009, GATE = 2881, GATE_FRAME = 38848, GATE_LEAF = 1548;
const FURNACE_AT = [3226, 3256], GATE_AT = [3123, 3243];
const JAIL = [3126, 3245, 0];
const TIED = "You overpower Keli, tie her up, and put her in a cupboard.";
const ESCAPED = "Prince Ali puts on the disguise and uses it to escape.";
const EXTRA = ["mountSubInterface", "sendObject", "sendObjectRemoval", "sendJingle", "sendInterfacePosition"];

before(async () => {
  h.key = "prince_ali_rescue";
  await h.setup([[3123, 3243], [3099, 3258], [3226, 3256], [3300, 3164]]);
});
after(() => h.teardown());

function actor(t, options) {
  const f = h.actor(t, { done: [], ...options });
  const sender = f.player.getPacketSender();
  for (const name of EXTRA) {
    const original = sender[name].bind(sender);
    sender[name] = (...args) => { f.calls.push({ tick: f.tick, name, args }); return original(...args); };
  }
  return f;
}
const inv = (f, id) => f.player.getInventory().getAmount(id);
const slotOf = (f, id) => f.player.getInventory().getItems().findIndex((item) => item?.getId() === id);
const at = (f) => { const l = f.player.getLocation(); return [l.getX(), l.getY(), l.getZ()]; };
const sounds = (f, from = 0) => f.calls.filter((c) => c.name === "sendSoundEffect" && c.tick >= from).map((c) => [c.tick - from, c.args[0]]);
/** Interface 174's fades (script 948): [ticks after `from`, "out" or "in"]. */
const fades = (f, from) => f.calls.filter((c) => c.name === "mountSubInterface" && c.args[1] === 174 && c.tick >= from)
  .map((c) => [c.tick - from, c.args[3].postScripts[0].args[3] === 0 ? "out" : "in"]);
/** The box now open: its kind and the items it shows. */
function box(f) {
  const current = f.player.getDialogueManager().getCurrent();
  return { kind: current.constructor.name, items: current.getItemIds?.() ?? [current.getItemId?.()].filter(Boolean) };
}
const continuable = (f) => f.calls.filter((c) => c.name === "sendString" && c.args[1] === ((229 << 16) | 4)).at(-1)?.args[0] !== "";
/** Sends a click; it is acted on in the next tick, `f.tick + 1`, as a player's turn reads its input. */
async function send(f, packet) {
  for (let i = 0; i < 10 && f.player.busy(); i++) h.tick(f);
  await f.connection.dispatch([packet]);
}
const useOnObject = (f, itemId, objectId, [x, y]) =>
  send(f, { type: "item_on_object", itemId, slot: slotOf(f, itemId), widgetId: 149 << 16, objectId, x, y });
const useOnNpc = (f, itemId, npc) =>
  send(f, { type: "item_on_npc", targetIndex: npc.getIndex(), itemId, slot: slotOf(f, itemId), widgetId: 149 << 16 });
/** Continues the talk until its line starts with `text`. */
async function until(f, text) {
  for (let i = 0; i < 40; i++) {
    const line = h.shown(f);
    if (line?.text.startsWith(text)) return line;
    assert.ok(line && line.who !== "menu", `before "${text}": ${JSON.stringify(line)}`);
    await h.continueLine(f);
  }
  assert.fail(text);
}
async function talk(f, id, tile) {
  const npc = h.spawn(f, id, tile);
  await h.talk(f, npc);
  return npc;
}

test("the hand-over boxes show their items: Ned's wig, Aggie's ingredients (011907e1 t739, t799)", async (t) => {
  const f = actor(t, { stage: 20, at: [3099, 3258, 0], items: [WOOL, WOOL, WOOL] });
  await talk(f, NED, [3098, 3258, 0]);
  while (h.shown(f).who !== "menu") await h.continueLine(f);
  await h.choose(f, h.shown(f).text.split("|").find((option) => /other things/.test(option)));
  while (h.shown(f).who !== "menu") await h.continueLine(f);
  await h.choose(f, "How about some sort of wig?");
  while (h.shown(f).who !== "menu") await h.continueLine(f);
  await h.choose(f, "I have them here. Please make me a wig.");
  await until(f, "Ned gives you a pretty good wig.");
  assert.deepEqual(box(f), { kind: "ItemStatementDialogue", items: [GREY_WIG] });
  assert.equal(inv(f, GREY_WIG), 1);

  const g = actor(t, { stage: 20, at: [3087, 3259, 0], items: [ASHES, FLOUR, WATER, BERRIES] });
  await talk(g, AGGIE, [3086, 3259, 0]);
  while (h.shown(g).who !== "menu") await h.continueLine(g);
  await h.choose(g, "Can you make skin paste?");
  while (h.shown(g).who !== "menu") await h.continueLine(g);
  await h.choose(g, "Yes please. Mix me some skin paste.");
  await until(g, "You hand the ash, flour, water and redberries to Aggie.");
  assert.deepEqual(box(g), { kind: "DoubleItemStatementDialogue", items: [BERRIES, FLOUR] });
});

test("Keli's key and its imprint are item boxes (011907e1 t978, t991)", async (t) => {
  const f = actor(t, { stage: 20, at: JAIL, items: [CLAY] });
  await talk(f, KELI, [3127, 3245, 0]);
  for (const pick of ["Heard of you? You're famous in Gielinor!", "What's your latest plan then?",
    "How do you know someone won't try to free him?", "Could I see the key please?"]) {
    while (h.shown(f).who !== "menu") await h.continueLine(f);
    await h.choose(f, pick);
  }
  await until(f, "Keli shows you a small key on a strong looking chain.");
  assert.deepEqual(box(f), { kind: "ItemStatementDialogue", items: [KEY] });
  assert.equal(inv(f, KEY), 0, "only shown");
  await h.continueLine(f);
  await h.choose(f, "Could I touch the key for a moment please?");
  await until(f, "As you touch the key, you take an imprint");
  assert.deepEqual(box(f), { kind: "ItemStatementDialogue", items: [PRINT] });
  assert.equal(inv(f, PRINT), 1);
  assert.equal(inv(f, CLAY), 0);
});

test("Joe's beers are item boxes with synth 2401 (011907e1 t1195 and t1212, 02f343d4 t1366 and t1386)", async (t) => {
  const f = actor(t, { stage: 30, at: [3123, 3246, 0], items: [BEER, BEER, BEER] });
  await talk(f, JOE, [3122, 3246, 0]);
  while (h.shown(f).who !== "menu") await h.continueLine(f);
  await h.choose(f, "I have some beer here. Fancy one?");
  await until(f, "You hand a beer to the guard.");
  assert.deepEqual(box(f), { kind: "ItemStatementDialogue", items: [BEER] });
  assert.deepEqual(sounds(f).map(([, id]) => id), [2401]);
  assert.equal(h.stage(f), 31);
  await until(f, "You hand two more beers to the guard.");
  assert.deepEqual(box(f), { kind: "DoubleItemStatementDialogue", items: [BEER, BEER] });
  assert.deepEqual(sounds(f).map(([, id]) => id), [2401, 2401]);
  assert.equal(h.stage(f), 40);
});

test("the key print on a furnace asks, then seq 899 with synth 2725 and the key a tick later (02f343d4 t1232-1239)", async (t) => {
  const f = actor(t, { stage: 20, at: [3227, 3255, 0], items: [PRINT, BAR] });
  await useOnObject(f, PRINT, FURNACE, FURNACE_AT);
  for (let i = 0; i < 10 && !h.shown(f); i++) h.tick(f);
  assert.equal(h.shown(f)?.title, "Create a key using the key print?");
  assert.equal(h.shown(f).text, "Yes|No");
  await h.choose(f, "No");
  h.ticks(f, 3);
  assert.deepEqual([inv(f, PRINT), inv(f, BAR), inv(f, KEY)], [1, 1, 0]);
  assert.deepEqual(sounds(f), []);

  await useOnObject(f, PRINT, FURNACE, FURNACE_AT);
  for (let i = 0; i < 10 && !h.shown(f); i++) h.tick(f);
  await h.choose(f, "Yes");
  const yes = f.tick;
  assert.deepEqual(f.animations.filter((a) => a.id === 899).map((a) => a.tick - yes), [0]);
  assert.deepEqual(sounds(f, yes), [[0, 2725]]);
  assert.equal(inv(f, KEY), 0);
  h.tick(f);
  assert.deepEqual([inv(f, PRINT), inv(f, BAR), inv(f, KEY)], [0, 0, 1]);

  // Yes after the bar has gone makes nothing.
  const g = actor(t, { stage: 20, at: [3227, 3255, 0], items: [PRINT, BAR] });
  await useOnObject(g, PRINT, FURNACE, FURNACE_AT);
  for (let i = 0; i < 10 && !h.shown(g); i++) h.tick(g);
  g.player.getInventory().deleteNumber(BAR, 1);
  await h.choose(g, "Yes");
  h.ticks(g, 3);
  assert.deepEqual([inv(g, PRINT), inv(g, KEY)], [1, 0]);
  assert.deepEqual(sounds(g), []);
});

/** From the box's tick: no continue and the fade-out at once, the change at +3, the fade-in and the continue at +4. */
function assertScene(f, start, text, before, after, changed) {
  assert.deepEqual(fades(f, start), [[0, "out"]]);
  assert.equal(continuable(f), false);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), true);
  h.ticks(f, 2);
  assert.equal(h.stage(f), before);
  h.tick(f);
  assert.equal(h.stage(f), after);
  changed();
  assert.equal(continuable(f), false);
  h.tick(f);
  assert.deepEqual(fades(f, start), [[0, "out"], [4, "in"]]);
  assert.equal(h.shown(f).text, text);
  assert.equal(continuable(f), true);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
}
const sceneStart = (f) => f.calls.find((c) => c.name === "mountSubInterface" && c.args[1] === 174)?.tick;

test("the rope on Keli plays the four-tick fade (011907e1 t1229-1233, 02f343d4 t1399-1403)", async (t) => {
  const f = actor(t, { stage: 40, at: JAIL, items: [ROPE] });
  const keli = h.spawn(f, KELI, [3127, 3245, 0]);
  await useOnNpc(f, ROPE, keli);
  for (let i = 0; i < 10 && sceneStart(f) === undefined; i++) h.tick(f);
  assertScene(f, sceneStart(f), TIED, 40, 50, () => assert.equal(inv(f, ROPE), 0));
  await h.continueLine(f);
  assert.equal(h.shown(f), null);
});

test("telling Keli she'll be tied up plays the same fade", async (t) => {
  const f = actor(t, { stage: 40, at: JAIL, items: [ROPE] });
  await talk(f, KELI, [3127, 3245, 0]);
  await until(f, "What?");
  await h.continueLine(f);
  assertScene(f, f.tick, TIED, 40, 50, () => assert.equal(inv(f, ROPE), 0));
});

test("the Prince's escape plays the four-tick fade (011907e1 t1262-1266, 02f343d4 t1427-1431)", async (t) => {
  const f = actor(t, { stage: 50, at: [3123, 3243, 0], items: [...DISGUISE, KEY] });
  await talk(f, PRINCE, [3123, 3242, 0]);
  await until(f, "Thank you, my friend.");
  await h.continueLine(f);
  assertScene(f, f.tick, ESCAPED, 50, 100, () => {
    for (const id of DISGUISE) assert.equal(inv(f, id), 0);
    assert.equal(inv(f, KEY), 1);
  });
});

test("a logout during the fade keeps the rope and the stage together", async (t) => {
  const f = actor(t, { stage: 40, at: JAIL, items: [ROPE] });
  const keli = h.spawn(f, KELI, [3127, 3245, 0]);
  await useOnNpc(f, ROPE, keli);
  for (let i = 0; i < 10 && sceneStart(f) === undefined; i++) h.tick(f);
  h.tick(f);
  f.player.setRegistered(false);
  h.ticks(f, 6);
  assert.equal(h.stage(f), 40);
  assert.equal(inv(f, ROPE), 1);
});

test("a second rope during the fade ties Keli once, and a hold taken in the fade is not let go", async (t) => {
  const f = actor(t, { stage: 40, at: JAIL, items: [ROPE, ROPE] });
  const keli = h.spawn(f, KELI, [3127, 3245, 0]);
  await useOnNpc(f, ROPE, keli);
  for (let i = 0; i < 10 && sceneStart(f) === undefined; i++) h.tick(f);
  const start = sceneStart(f);
  await useOnNpc(f, ROPE, keli);
  h.tick(f);
  f.player.getMovementQueue().setBlockMovement(true); // a death's or a teleport's
  h.ticks(f, 8);
  assert.equal(h.stage(f), 50);
  assert.equal(inv(f, ROPE), 1);
  assert.deepEqual(fades(f, start), [[0, "out"], [4, "in"]]);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), true);
});

const objects = (f, from) => f.calls.filter((c) => c.tick >= from && ["sendObject", "sendObjectRemoval"].includes(c.name))
  .map((c) => [c.tick - from, c.name === "sendObject" ? "add" : "del", c.args[0].getId(), c.args[0].getLocation().getY(), c.args[0].getFace()]);

/** A tick in the player's own order (Player.process): the clicks, the movement, then what the step reached. */
function turn(f) {
  f.tick++;
  h.core.World.processCycle++;
  h.core.TaskManager.process();
  f.connection.processTurnPackets();
  f.player.getMovementQueue().process();
  h.core.TaskManager.processWalkTo(f.player.getIndex());
}
const clickGate = (f) => send(f, { type: "object_option", id: GATE, x: GATE_AT[0], y: GATE_AT[1], clickType: 1 });

/** Crosses, and returns the tick the player steps through on. */
function crossed(f, y) {
  for (let i = 0; i < 12; i++) { if (at(f)[1] === y) return f.tick; turn(f); }
  assert.fail(`still at ${at(f)}`);
}

test("the cell gate is walked through: 38848/1548 and synths 2419 and 71 on the step, shut 2 ticks later (011907e1 t1243-1247)", async (t) => {
  const f = actor(t, { stage: 50, at: [3123, 3244, 0], items: [KEY] });
  await useOnObject(f, KEY, GATE, GATE_AT);
  turn(f);
  const from = f.tick;
  assert.deepEqual(at(f), [3123, 3244, 0], "not moved by the click");
  const step = crossed(f, 3243);
  assert.equal(step, from + 1, "live: at the gate t1244, through it t1245");
  assert.deepEqual(objects(f, step), [[0, "add", GATE_FRAME, 3243, 1], [0, "add", GATE_LEAF, 3244, 2]]);
  assert.deepEqual(sounds(f, from), [[step - from, 2419], [step - from, 71]]);
  turn(f); turn(f);
  assert.deepEqual(objects(f, step).slice(2), [[2, "del", GATE_LEAF, 3244, 2], [2, "add", GATE, 3243, 1]]);

  // Opened from inside without using the key, from beside the gate: 71 alone (t1279-1283).
  f.player.moveTo(new h.core.Location(3122, 3243, 0));
  turn(f);
  const out = f.tick;
  await clickGate(f);
  const back = crossed(f, 3244);
  assert.deepEqual(at(f), [3123, 3244, 0]);
  assert.deepEqual(sounds(f, out), [[back - out, 71]]);
});

test("the cell gate stays locked without the key or before Keli is tied", async (t) => {
  for (const options of [{ stage: 50, items: [] }, { stage: 40, items: [KEY] }]) {
    const f = actor(t, { at: [3123, 3244, 0], ...options });
    await clickGate(f);
    for (let i = 0; i < 5; i++) turn(f);
    assert.deepEqual(at(f), [3123, 3244, 0]);
    assert.ok(f.messages.some((m) => m.text === "The gate is locked."));
    assert.deepEqual(sounds(f), []);
  }
});

test("the completion scroll: skin paste 2424 at zoom 400 and 75, 128, jingle 153, the toll gate lines (011907e1 t1419, 02f343d4 t1606)", async (t) => {
  const f = actor(t, { stage: 100, at: [3301, 3165, 0], items: [KEY] });
  await talk(f, HASSAN, [3300, 3164, 0]);
  await until(f, "Prince Ali is home safe.");
  await h.continueLine(f);
  h.ticks(f, 2);
  assert.equal(h.stage(f), 110);
  assert.equal(inv(f, COINS), 700);
  const model = (153 << 16) | 5;
  assert.deepEqual(f.calls.find((c) => /^sendItemOnInterfaces?$/.test(c.name) && c.args[0] === model)?.args, [model, PASTE, 400]);
  assert.deepEqual(f.calls.find((c) => c.name === "sendInterfacePosition")?.args, [model, 75, 128]);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendJingle").map((c) => c.args[0]), [153]);
  const lines = f.calls.filter((c) => c.name === "sendString" && (c.args[1] >> 16) === 153).map((c) => c.args[0]);
  const first = lines.indexOf("3 Quest Points");
  assert.deepEqual(lines.slice(first, first + 6),
    ["3 Quest Points", "500 Smithing XP", "500 Crafting XP", "700 Coins", "Free use of the", "Al Kharid Toll Gate"]);
});

test("the journal before and after meeting Leela, as captured (02f343d4 t951 and t1027, 011907e1 t817 and t883)", async (t) => {
  const f = actor(t, { stage: 20, at: [3112, 3261, 0], items: DISGUISE });
  const journal = () => h.quest().buildJournal(f.player, h.quest());
  const bare = () => journal().map((line) => line.replace(/<col=[0-9a-f]{6}>/g, ""));
  const hassan = [
    "<str>I spoke to Hassan, the Chancellor to the Emir of Al Kharid, in",
    "<str>the Al Kharid Palace. He asked for my help with an urgent",
    "<str>matter, and directed me to speak to Osman, Al Kharid's",
    "<str>Spymaster.",
  ];
  assert.deepEqual(bare(), [...hassan,
    "I spoke to Osman outside the Al Kharid Palace. He informed me",
    "that Prince Ali, the Emir's heir, was captured by a group of",
    "Bandits and taken to an Abandoned Jail east of Draynor",
    "Village. Osman asked for my help in rescuing Prince Ali, and",
    "suggested I speak with Leela, who I can find spying on the",
    "Jail.",
  ]);
  assert.ok(journal()[4].startsWith("<col=000080>I spoke to <col=800000>Osman<col=000080> outside"));

  await talk(f, LEELA, [3112, 3260, 0]);
  await until(f, "I'd say that's a good summary.");
  await h.continueLine(f);
  assert.deepEqual(bare(), [...hassan,
    "<str>I spoke to Osman outside the Al Kharid Palace. He informed me",
    "<str>that Prince Ali, the Emir's heir, was captured by a group of",
    "<str>Bandits and taken to an Abandoned Jail east of Draynor",
    "<str>Village. Osman asked for my help in rescuing Prince Ali, and",
    "<str>suggested I speak with Leela in Draynor Village.",
    "To free Prince Ali, I need to create him a disguise to make him",
    "look like Lady Keli, the leader of the Bandits. I also need to",
    "make a copy of the key to his cell.",
    "",
    "I need a Blonde Wig, a Pink Skirt and some Skin Paste for the",
    "disguise. I have all of these with me.",
    "",
    "According to Leela, Lady Keli has the only Cell Key. However, if",
    "I can convince her to show it to me, I might be able to use",
    "some Soft Clay to make an Imprint of it. If I then take this",
    "Imprint and a Bronze Bar to Osman he will tell me what I need",
    "to do with them.",
  ]);
});
