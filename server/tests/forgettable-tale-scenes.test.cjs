// Run after `yarn build`: node --test tests/forgettable-tale-scenes.test.cjs
//
// Forgettable Tale...'s held scenes on their recorded ticks: the opening (rsprox.com A 3038ef54154c46ea9989051591be23bb from t1497,
// B f0da29f3acf84751a16bf9cf54d3e906 from t10459), the toast (A t2566, B t11415), the drunken dwarf's tale (A t5950, C
// 327b24a21c014aa1ae5d4efdccc117b8 t228), the Red Axe's meeting (C t1527) and the end in the pub (B t16691). Then each left in
// every way at every few ticks. Real packets, every plugin, the client's messages read as it gets them.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/shadows-of-custodia.cjs"); // its ways out; nothing of that quest
const { h, AWAY, CLICKS, each, send } = X;
/** FORGETTABLE_TALE_EVERY=1 opens every kind of window and chat at each of the ticks, not a third of them. */
const EVERY = process.env.FORGETTABLE_TALE_EVERY === "1";

const KEY = "quest.forgettable_tale.";
const STAGE = 822, BOARDING = 825, REGION = 837, CUTSCENE = 542;
const LINES = { [(217 << 16) | 6]: "player", [(231 << 16) | 6]: "npc" }, BOX = (229 << 16) | 3;
/** The client's answer, dealt with on the tick after: a scene it starts is then at its first. */
const reply = async (f, packet = X.packetFor(f)) => { await send(f, packet); tick(f); };
const RED_AXE = "I need to know about the Red Axe...";
const SILENCE = 147;
let I, N, core;

before(async () => {
  ({ I, N, core } = await X.setup());
  for (const [x, y] of [[2826, 10214], [2913, 10218], [2876, 10180], [1861, 4955], [1884, 4935], [2917, 10163]]) core.RegionManager.loadMapFiles(x, y);
  h.key = "forgettable_tale";
});
after(h.teardown);

/** World ticks, with the scene's own people walking. */
function tick(f, count = 1) {
  for (let i = 0; i < count; i++) {
    h.tick(f);
    for (const npc of core.World.getNpcs()) {
      if (npc?.__questSceneOwner !== f.player) continue;
      npc.getMovementQueue().beginCycle();
      npc.getMovementQueue().process();
    }
  }
}
const varbit = (f, id) => Number(f.player.getPacketSender().getVarbit(id)) || 0;
const at = (f) => { const here = f.player.getLocation(); return [here.getX(), here.getY(), here.getZ()]; };
const clean = (text) => text.replaceAll("<br>", " ");

/** An actor whose view, sounds, chat and overhead words are noted by tick. */
function actor(t, { stage, tile, items = () => [], attributes = {} }) {
  const f = X.actor(t, { stage, at: tile, items, done: ["giant_dwarf", "fishing_contest"] });
  for (const [key, value] of Object.entries(attributes)) f.player.setAttribute(KEY + key, value);
  for (const skill of ["COOKING", "FARMING"]) f.player.getSkillManager().setMaxLevels(core.Skill[skill], 30);
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  f.seen = [];
  const sender = f.player.getPacketSender(), note = (kind, ...what) => f.seen.push([f.tick, kind, ...what]);
  const spy = (on, name, write) => { const real = on[name].bind(on); on[name] = (...args) => { write(...args); return real(...args); }; };
  const source = (x, y) => {
    const area = f.player.getPrivateArea();
    if (!area?.toSource) return [x, y];
    const place = area.toSource(new core.Location(x, y, 0));
    return [place.getX(), place.getY()];
  };
  spy(sender, "sendCameraMoveTo", (x, y, height, { rate, rate2 }) => note("move", ...source(x, y), height, rate, rate2));
  spy(sender, "sendCameraLookAt", (x, y, height, { rate, rate2 }) => note("look", ...source(x, y), height, rate, rate2));
  spy(sender, "sendJingle", (id, length) => note("jingle", id, length));
  spy(sender, "sendSong", (id) => note("song", id));
  spy(sender, "sendSoundEffect", (id, loops, delay) => note("sound", id, loops, delay));
  spy(sender, "sendString", (text, widget) => {
    if (LINES[widget]) note("line", clean(text));
    else if (widget === BOX && text === " ") note("blank");
  });
  spy(sender, "sendInterfaceAnimation", (widget, head) => note("head", head));
  spy(sender, "mountSubInterface", (uid, group, type, { postScripts = [] } = {}) => {
    if (group === 174) note(postScripts[0].args[3] === 0 ? "dark" : "light");
    else if (group === 152) note("titles");
  });
  spy(sender, "sendInterfaceDisplayState", (widget, hidden) => { if (widget >> 16 === 152) note(hidden ? "hide" : "show", widget & 0xffff); });
  spy(sender, "sendProjectile", (from, to, delay, speed, id, startHeight, endHeight) => note("bolt", id, startHeight, endHeight));
  spy(f.player, "forceChat", (words) => note("shout", words));
  return f;
}
/** What was noted from `start` on, of the given kinds, with ticks counted from it. */
const since = (f, start, ...kinds) => f.seen.filter(([when, kind]) => when >= start && kinds.includes(kind)).map(([when, ...what]) => [when - start, ...what]);
const first = (f, kind) => f.seen.find((entry) => entry[1] === kind)?.[0];
/** The scene's own people by id, as they stand now. */
function cast(f) {
  return [...core.World.getNpcs()].filter((npc) => npc?.__questSceneOwner === f.player)
    .map((npc) => { const spot = f.player.getPrivateArea().toSource(npc.getLocation()); return [npc.getId(), spot.getX(), spot.getY()]; }).sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
}
async function until(f, line, picks = []) {
  const queue = [...picks];
  for (let i = 0; i < 80 && !h.shown(f)?.text.includes(line); i++) {
    if (h.shown(f)?.who === "menu") await h.choose(f, queue.shift());
    else await h.continueLine(f);
  }
  assert.ok(h.shown(f)?.text.includes(line), `${line}: ${JSON.stringify(h.shown(f))}`);
}

const OFFICE = [2826, 10214, 0], BY_VELDABAN = [2826, 10215, 0];
async function startQuest(t) {
  const f = actor(t, { stage: 0, tile: OFFICE });
  await h.talk(f, h.spawn(f, N.COMMANDER_VELDABAN_2, BY_VELDABAN));
  await until(f, "Excellent, good luck to you in your quest!", ["Very interested!", "No.", "Yes."]);
  return f;
}
const HOUSE = [2913, 10218, 0];
async function tellTale(t) {
  const f = actor(t, { stage: 9, tile: [2913, 10221, 0], items: () => [I.KELDA_STOUT] });
  f.dwarf = h.spawn(f, N.DRUNKEN_DWARF_2, [2914, 10221, 0]);
  await h.talk(f, f.dwarf);
  await until(f, "First of all...", [RED_AXE]);
  return f;
}
const CART = 8924, BY_CART = [1861, 4955, 1], STATION = [2917, 10163, 0];
const rideOut = (f) => h.PM.emitObjectInteraction({
  player: f.player, objectId: CART, object: new core.GameObject(CART, new core.Location(1861, 4956, 1), 10, 0, null),
  definition: { getActions: () => ["Ride", "Return"], getName: () => "Train cart" }, location: { x: 1861, y: 4956, z: 1 }, clickType: 1, handled: false,
});
async function meet(t) {
  return actor(t, { stage: 15, tile: BY_CART, attributes: { "tunnel-room": 5, junctions: "1102010200100200200", boarding: true } });
}
const TABLE = [2914, 10193, 0], SEAT = [2916, 10191, 0];
async function drink(t) {
  const f = actor(t, { stage: 17, tile: TABLE, items: () => [I.BEER] });
  f.beer = f.player.getInventory().getItems().findIndex((item) => item?.getId() === I.BEER);
  return f;
}

const sipOf = (f) => ({ type: "inventory_action", slot: f.beer, itemId: I.BEER, widgetId: 149 << 16, option: "Drink" });

test("the opening is the recorded one, and ends at the drunken dwarf's door (A t1497-1565, B t10459-10527)", async (t) => {
  const f = await startQuest(t);
  await reply(f);
  const zero = first(f, "dark");
  assert.equal(zero, f.tick, "the screen fades on the tick of the last Continue");
  assert.deepEqual([h.stage(f), varbit(f, STAGE)], [1, 10]);
  assert.ok(f.messages.some(({ text }) => text.startsWith("You've started a new quest: ") && text.includes("Forgettable Tale...")), JSON.stringify(f.messages));
  tick(f, 3);
  assert.equal(varbit(f, CUTSCENE), 0);
  tick(f, 1);
  assert.equal(varbit(f, CUTSCENE), 1);
  tick(f, 64);
  assert.deepEqual(since(f, zero, "dark", "light"), [[0, "dark"], [7, "light"], [60, "dark"], [65, "light"]]);
  assert.deepEqual(since(f, zero, "move", "look"), [
    [8, "move", 2888, 10176, 1200, 232, 232], [8, "look", 2880, 10178, 700, 232, 232], [16, "move", 2911, 10182, 1200, 2, 2],
    [25, "look", 2914, 10220, 700, 2, 2], [49, "move", 2909, 10214, 1200, 2, 2],
  ]);
  assert.deepEqual(since(f, zero, "titles", "show", "hide"), [[29, "titles"], [29, "show", 13], [39, "hide", 13], [43, "show", 16], [55, "hide", 16]]);
  assert.deepEqual(since(f, zero, "jingle", "song", "blank").slice(0, 3), [[7, "blank"], [7, "song", SILENCE], [7, "jingle", 106, 35572]]);
  assert.deepEqual([at(f), varbit(f, CUTSCENE), f.player.getPrivateArea()], [HOUSE, 0, null]);
  assert.match(h.shown(f)?.text ?? "", /^Well, here I am\.\.\. at the drunken dwarf's relative's residence/);
  await h.continueLine(f);
  assert.equal(h.shown(f), null);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
});

test("a player without the levels does not start, and hears nothing of the house", async (t) => {
  const f = await startQuest(t);
  f.player.getSkillManager().setMaxLevels(core.Skill.COOKING, 21);
  await h.continueLine(f);
  tick(f, 10);
  assert.deepEqual([h.stage(f), at(f), h.shown(f)], [0, OFFICE, null]);
  assert.ok(f.messages.some(({ text }) => /Cooking level of at least 22/.test(text)));
});

test("the toast takes three ticks, and the seed comes with Gauss's next line (A t2566-2572, B t11415-11420)", async (t) => {
  const f = actor(t, { stage: 3, tile: [2913, 10221, 0], items: () => [I.BEER_GLASS], attributes: { seeds: 1 } });
  const gauss = h.spawn(f, N.GAUSS, [2914, 10221, 0]);
  await h.talk(f, gauss);
  await until(f, "Hurrah for the human!");
  await h.continueLine(f);
  await h.continueLine(f);
  assert.deepEqual([h.shown(f).who, h.shown(f).text], ["Gauss", "Cheers!"]);
  const poses = [];
  const pose = gauss.performAnimation.bind(gauss);
  gauss.performAnimation = (animation) => { poses.push([f.tick, animation.getId(), animation.getDelay()]); return pose(animation); };
  await reply(f);
  const start = f.tick;
  assert.deepEqual([f.animations.at(-1), poses], [{ tick: start, id: 2343 }, [[start, 2342, 30]]]);
  assert.deepEqual(since(f, start, "sound"), [[0, "sound", 1115, 1, 30]]);
  tick(f, 2);
  assert.equal(h.shown(f), null);
  assert.equal(f.player.getInventory().getAmount(I.KELDA_SEED), 0);
  tick(f);
  assert.match(h.shown(f).text, /^That was fun!/);
  assert.equal(f.player.getInventory().getAmount(I.KELDA_SEED), 1);
});

test("the tale comes in three glimpses, and goes on with a Continue (A t5950-5995, C t228-273)", async (t) => {
  const f = await tellTale(t);
  await reply(f);
  const zero = first(f, "dark");
  tick(f, 45);
  assert.deepEqual(since(f, zero, "dark", "light"),
    [[0, "dark"], [4, "light"], [14, "dark"], [18, "light"], [26, "dark"], [30, "light"], [38, "dark"], [42, "light"]]);
  assert.deepEqual(since(f, zero, "line").slice(0, 3),
    [[7, "line", "...and then I nearly fell into the Abyss! But I..."], [21, "line", "...so I had to run for my life, but then..."], [33, "line", "...pink dragons..."]]);
  assert.deepEqual(since(f, zero, "head").slice(0, 3), [[7, "head", 571], [21, "head", 567], [33, "head", 571]]);
  assert.match(h.shown(f)?.text ?? "", /^\.\.\.and I don't really remember anything after that/);
  assert.equal(varbit(f, STAGE), 65);
  await until(f, "If you shay sho...");
  assert.equal(varbit(f, STAGE), 70);
});

test("the Red Axe's meeting plays as recorded (C t1527-1718, B t16283-16476)", async (t) => {
  const f = await meet(t);
  rideOut(f);
  const zero = first(f, "dark");
  tick(f, 2);
  assert.deepEqual([h.stage(f), varbit(f, BOARDING)], [15, 1]);
  tick(f);
  assert.deepEqual([h.stage(f), varbit(f, STAGE), varbit(f, BOARDING)], [16, 120, 0], "t1530");
  tick(f, 8);
  assert.deepEqual(cast(f), [[2410, 1878, 4945], [2415, 1878, 4947], [2420, 1872, 4949], [2421, 1871, 4948], [2422, 1871, 4950]]);
  const mine = () => { const spot = f.player.getPrivateArea().toSource(f.player.getLocation()); return [spot.getX(), spot.getY()]; };
  tick(f, 13);
  assert.deepEqual(mine(), [1872, 4935], "along the ledge by t1548");
  tick(f, 74);
  assert.deepEqual(mine(), [1884, 4935], "t1625");
  tick(f, 11);
  const rows = (x, y) => cast(f).filter(([id, cx, cy]) => id === 2423 && cx === x && cy === y).length;
  for (const y of [4943, 4944, 4945, 4946, 4947]) assert.deepEqual([rows(1889, y), rows(1890, y)], [1, 1], `t1636, y ${y}`);
  assert.deepEqual(cast(f).filter(([id]) => id < 2421).map(([id, x, y]) => [id, x, y]), [[2410, 1881, 4945], [2415, 1880, 4947], [2420, 1880, 4949]]);
  tick(f, 8);
  for (const y of [4943, 4944, 4945, 4946, 4947]) assert.deepEqual([rows(1883, y), rows(1884, y)], [1, 1], `t1644, y ${y}`);
  tick(f, 33);
  assert.deepEqual(cast(f).find(([id]) => id === 2419), [2419, 1889, 4934], "Grunsh, by t1676");
  tick(f, 30);
  assert.deepEqual([at(f), f.player.getPrivateArea(), varbit(f, CUTSCENE)], [STATION, null, 0]);
  assert.equal(varbit(f, REGION), 1);
  tick(f, 11);
  assert.deepEqual([varbit(f, REGION), h.shown(f), f.player.getPacketSender().getChatboxGroupId(), f.player.getMovementQueue().isMovementBlocked()], [0, null, -1, false]);
  assert.deepEqual(since(f, zero, "dark", "light"), [[0, "dark"], [10, "light"], [164, "dark"], [175, "light"]]);
  assert.deepEqual(since(f, zero, "line"), [
    [14, "line", "There's the Red Axe director again!"], [26, "line", "How did the experiment go?"],
    [36, "line", "The test subjects are still alive, director. They will suffice as soldiers."], [49, "line", "Excellent! We are improving. Laneel!"],
    [63, "line", "Return to Arposandra and tell your superiors we've had a partial success."],
    [76, "line", "I will tell them, but I'd like to see some of your test subjects first, if I may."], [89, "line", "Look, here comes the first group!"],
    [119, "line", "Behold the power of Zamorak!"], [133, "line", "Chaos dwarves!!!"], [141, "line", "I must tell Veldaban!!!"],
    [151, "line", "Lookings likes we's finding da spying creatures'ies!"], [161, "line", "Nooooooo!"],
    [179, "line", "Er, what? Where am I? Errrrr... I must tell Veldaban... something. Yes... ehm. I don't remember what though. Errr..."],
  ]);
  assert.deepEqual(since(f, zero, "head").map(([when, , head]) => [when, head]),
    [[14, 588], [26, 555], [36, 569], [49, 568], [63, 590], [76, 590], [89, 589], [119, 615], [133, 571], [141, 571], [151, 568], [161, 571], [179, 590]]);
  assert.deepEqual(since(f, zero, "blank").map(([when]) => when), [7, 20, 59, 102, 132, 168]);
  assert.deepEqual(since(f, zero, "sound").filter(([, , id]) => id >= 1114 && id <= 1117), [[103, "sound", 1114, 10, 0], [110, "sound", 1114, 7, 10], [161, "sound", 1117, 1, 0]]);
  assert.deepEqual(since(f, zero, "move", "look"), [
    [10, "move", 1883, 4945, 1000, 232, 232], [10, "look", 1867, 4934, 500, 232, 232], [18, "move", 1885, 4945, 450, 3, 3], [18, "look", 1867, 4950, 300, 3, 3],
    [98, "move", 1881, 4938, 800, 5, 5], [98, "look", 1884, 4941, 675, 5, 5], [112, "look", 1882, 4941, 675, 1, 1],
    [133, "move", 1887, 4946, 1000, 232, 232], [133, "look", 1887, 4935, 500, 232, 232],
  ]);
  assert.deepEqual(since(f, zero, "bolt"), [[161, "bolt", 174, 36, 31]], "Grunsh's spell");
  assert.deepEqual(since(f, zero, "jingle"), [[6, "jingle", 105, 102070]]);
  assert.deepEqual(since(f, zero, "song").map(([when]) => when), [6, 191], "silence, and Keldagrim's music as he comes to");
  assert.deepEqual(since(f, zero, "shout").map(([when, , words]) => [when, words]), [[133, "Chaos dwarves!!!"], [141, "I must tell Veldaban!!!"], [161, "Nooooooo!"]]);
});

const PIECES = [
  [12, "I knew it were you matey!"], [15, "'Ere, have some of the"], [18, "good stuff!"], [67, "Right, these kebabsh, right?"], [70, "*hic* A whole g-g-group of"],
  [73, "kebabs came marching in!"], [76, "I'm telling you! Marching"], [79, "in line!"], [92, "And then, I'll tell you..."], [95, "Then! Ehm..."],
  [101, "Then I'll have another"], [104, "drink!"],
];
test("the end in the pub plays as recorded from the beer, and then the quest is over (B t16691-16859)", async (t) => {
  const f = await drink(t);
  await reply(f, sipOf(f));
  const zero = first(f, "dark"), name = f.player.getDisplayName();
  assert.ok(zero !== undefined, JSON.stringify(f.messages));
  assert.equal(f.player.getInventory().getAmount(I.BEER_GLASS), 1);
  assert.ok(f.messages.some(({ text }) => text === "You drink the beer. You feel slightly reinvigorated..."), "a real beer");
  tick(f, 12);
  assert.deepEqual(cast(f), [[2424, 2914, 10192], [2425, 2917, 10191], [2426, 2916, 10192], [2427, 2915, 10193], [2428, 2914, 10189], [2429, 2915, 10191], [2431, 2913, 10190]]);
  assert.equal(f.player.getRenderAnimations()?.[0], 2339, "seated");
  tick(f, 115);
  assert.deepEqual(cast(f).find(([id]) => id === 2415), [2415, 2914, 10198], "outside, t16818");
  tick(f, 22);
  assert.deepEqual(cast(f).find(([id]) => id === 2416), [2416, 2914, 10205], "gone north, t16838");
  tick(f, 18);
  assert.equal(h.stage(f), 17);
  assert.deepEqual([at(f), f.player.getPrivateArea(), varbit(f, CUTSCENE)], [SEAT, null, 0]);
  tick(f, 1);
  assert.deepEqual([h.stage(f), varbit(f, STAGE), f.player.getInterfaceId()], [18, 140, 153]);
  assert.equal(f.player.getInventory().getAmount(I.DWARVEN_STOUT_M_), 2);
  assert.equal(f.player.getRenderAnimations(), null);
  assert.deepEqual(since(f, zero, "dark", "light"), [[0, "dark"], [10, "light"], [157, "dark"], [164, "light"]]);
  assert.deepEqual(since(f, zero, "line").map(([when, , words]) => [when, words]), [
    [12, "I knew it were you matey! 'Ere, have some of the good stuff!"], [27, `Very kind of you, ${name}!`], [39, `Tell us another tale, ${name}!`],
    [49, "Tell us more about your kebabs!"], [59, "Haha, kebabs!"],
    [67, "Right, these kebabsh, right? *hic* A whole g-g-group of kebabs came marching in! I'm telling you! Marching in line!"],
    [92, "And then, I'll tell you... Then! Ehm..."], [101, "Then I'll have another drink!"],
    [127, "Ha, the spell has worked its magic again."], [141, "No one will believe that drunken fool now!"],
  ]);
  assert.deepEqual(since(f, zero, "head").slice(0, 10).map(([when, , head]) => [when, head]),
    [[12, 602], [27, 601], [39, 568], [49, 568], [59, 605], [67, 603], [92, 601], [101, 601], [127, 589], [141, 606]]);
  assert.deepEqual(since(f, zero, "blank").map(([when]) => when), [4, 91, 112, 136, 151]);
  assert.deepEqual(since(f, zero, "shout").map(([when, , words]) => [when, words]), PIECES);
  assert.deepEqual(since(f, zero, "move", "look"), [
    [7, "move", 2919, 10185, 330, 232, 232], [7, "look", 2915, 10189, 230, 232, 232], [12, "move", 2914, 10185, 330, 1, 0],
    [114, "move", 2913, 10201, 300, 232, 232], [114, "look", 2915, 10192, 175, 232, 232], [115, "move", 2913, 10204, 450, 1, 0], [139, "move", 2913, 10207, 450, 1, 0],
  ]);
  assert.deepEqual(since(f, zero, "sound").filter(([when]) => when > 0),
    [[7, "sound", 70, 1, 0], [110, "sound", 1110, 1, 30], [120, "sound", 71, 1, 0], [137, "sound", 2234, 1, 0], [156, "sound", 70, 1, 0]]);
  assert.deepEqual(since(f, zero, "jingle"), [[10, "jingle", 104, 95689], [168, "jingle", 152, 6325]]);
});

test("a kebab does as well, and a beer elsewhere or another day is only a beer", async (t) => {
  const kebab = actor(t, { stage: 17, tile: TABLE, items: () => [I.KEBAB] });
  const eat = (f, item, option) => reply(f, { type: "inventory_action", slot: f.player.getInventory().getItems().findIndex((entry) => entry?.getId() === item), itemId: item, widgetId: 149 << 16, option });
  await eat(kebab, I.KEBAB, "Eat");
  assert.ok(first(kebab, "dark") !== undefined);
  for (const [stage, tile] of [[17, [2826, 10214, 0]], [16, TABLE], [18, TABLE]]) {
    const f = actor(t, { stage, tile, items: () => [I.BEER] });
    await eat(f, I.BEER, "Drink");
    tick(f, 5);
    assert.equal(first(f, "dark"), undefined);
    assert.equal(f.player.getInventory().getAmount(I.BEER), 0);
  }
});

/** Scene -> [how it is reached, how it starts, its length, the stage once it is cut short from tick `from` on, where it leaves them]. */
const SCENES = {
  "the opening": [startQuest, (f) => reply(f), 68, () => 1, HOUSE, 4],
  "the tale": [tellTale, (f) => reply(f), 45, () => 9, null, 99],
  "the meeting": [meet, rideOut, 191, (when) => (when >= 3 ? 16 : 15), STATION, 8],
  "the pub": [drink, (f) => reply(f, sipOf(f)), 168, () => 17, SEAT, 5],
};
/** Nothing of a scene is left on its player. */
function letGo(f, what) {
  const { player } = f;
  assert.deepEqual([player.getMovementQueue().isMovementBlocked(), player.isUntargetable(), varbit(f, CUTSCENE), varbit(f, X.MINIMAP), f.dark()], [false, false, 0, 0, false], what);
  assert.deepEqual([player.getPrivateArea(), player.getRenderAnimations(), player.getAttribute("music:hold") === true], [null, null, false], what);
  assert.equal([...core.World.getNpcs()].filter((npc) => npc?.__questSceneOwner === player).length, 0, `${what}: its people`);
  assert.equal(player.getPacketSender().getSubInterfaceAt((161 << 16) | 8), undefined, `${what}: the titles`);
}
for (const [name, [reach, start, length, stageAt, exit, copied]] of Object.entries(SCENES)) {
  const ticks = [...new Set([0, 1, 3, 4, 5, 7, 8, 9, 10, 13, 17, 30, 44, 62, 64, 66, 100, 121, 140, 160, 163, 166, 175, 185, length - 1])].filter((when) => when < length);
  test(`${name}: a player who dies, teleports, is moved or logs out is let go at any tick, and it does not go on`, async () => {
    for (const when of ticks) for (const [out, leave] of Object.entries({ ...AWAY, "a logout": X.logout, "a shove": (f) => X.force(f) })) await each(async (t) => {
      const f = await reach(t), what = `${out} at tick ${when} of ${name}`;
      await start(f);
      tick(f, when);
      const said = f.said.length, inCopy = !!f.player.getPrivateArea();
      leave(f);
      if (out === "a death" && exit && when >= copied && at(f).join() !== exit.join()) {
        tick(f);
        assert.deepEqual(at(f), exit, `${what}: they fall, and leave their grave, on the real map`);
      }
      tick(f, 14);
      assert.equal(h.stage(f), stageAt(when), what);
      assert.deepEqual(f.said.slice(said).filter(({ text }) => text?.trim()), [], what);
      if (out === "a logout") {
        if (exit && when >= copied) assert.ok(!f.player.getPrivateArea(), what);
        assert.ok(at(f)[0] < 6400, `${what}: saved on the real map, at ${at(f)}`);
        return;
      }
      letGo(f, what);
      if (out === "a shove" && inCopy) assert.deepEqual(at(f), exit, `${what}: not where it would have landed in the copy`);
      if (out === "a move by the server") assert.ok(X.near(f, X.LUMBRIDGE) || (exit && at(f).join() === exit.join()), `${what}: at ${at(f)}`);
      assert.ok(at(f)[0] < 6400, `${what}: at ${at(f)}`);
    });
  });

  test(`${name}: the player's own clicks change nothing`, async () => {
    for (const [out, press] of Object.entries(CLICKS)) await each(async (t) => {
      const f = await reach(t);
      await start(f);
      for (let when = 0; when < length; when += 5) {
        const here = at(f).join();
        await press(f);
        tick(f, 0);
        assert.equal(at(f).join(), here);
        tick(f, Math.min(5, length - when));
      }
      const done = { "the opening": () => /^Well, here I am/.test(h.shown(f)?.text), "the tale": () => /^\.\.\.and I don't really/.test(h.shown(f)?.text),
        "the meeting": () => varbit(f, REGION) === 0, "the pub": () => h.stage(f) === 18 }[name];
      assert.ok(done(), `${out}: it is played to its end`);
    });
  });

  test(`${name}: a window, a prompt or another chat over it ends it, and stays`, async () => {
    const kinds = [...Object.keys(X.WINDOWS), ...X.KINDS];
    for (const when of ticks) for (const [index, kind] of kinds.entries()) {
      if (!EVERY && ticks.indexOf(when) % 3 !== index % 3) continue;
      await each(async (t) => {
        const f = await reach(t), what = `${kind} at tick ${when} of ${name}`;
        await start(f);
        tick(f, when);
        const other = X.WINDOWS[kind] ? null : X.replaceTalk(f, kind);
        if (!other) X.WINDOWS[kind][0](f);
        tick(f, 6);
        if (other) X.stillUp(f, other, what);
        else assert.ok(X.WINDOWS[kind][1](f), `${what}: still up`);
        assert.equal(h.stage(f), stageAt(when), what);
        letGo(f, what);
        if (exit && when >= copied) assert.deepEqual(at(f), exit, what);
      });
    }
  });
}

test("two players in the opening: one leaves, the other's goes on to its end", async (t) => {
  const stays = await startQuest(t), goes = await startQuest(t);
  await reply(stays);
  await reply(goes);
  tick(stays, 20);
  AWAY["a move by the server"](goes);
  tick(stays, 50);
  assert.match(h.shown(stays)?.text ?? "", /^Well, here I am/);
  assert.deepEqual(at(stays), HOUSE);
  letGo(stays, "the one who stays");
  letGo(goes, "the one who goes");
});

test("a tale cut short is told again without another stout, and the end waits for the next beer or kebab", async (t) => {
  const f = await tellTale(t);
  await reply(f);
  tick(f, 10);
  X.replaceTalk(f, X.KINDS[1]);
  tick(f, 3);
  await reply(f, { type: "interface_close" });
  tick(f, 2);
  await h.talk(f, f.dwarf);
  assert.match(h.shown(f)?.text ?? "", /^The Red Axe\? You want to know about them/);

  const g = await drink(t);
  g.player.getInventory().add(new core.Item(I.KEBAB, 1), false);
  await reply(g, sipOf(g));
  tick(g, 20);
  g.player.moveTo(new core.Location(...TABLE));
  for (let i = 0; i < 3; i++) {
    tick(g);
    g.player.getTimers().process(); // the time before the next bite, which this harness does not count
  }
  assert.equal(h.stage(g), 17);
  const slot = g.player.getInventory().getItems().findIndex((item) => item?.getId() === I.KEBAB);
  await reply(g, { type: "inventory_action", slot, itemId: I.KEBAB, widgetId: 149 << 16, option: "Eat" });
  tick(g, 168);
  assert.equal(h.stage(g), 18);
});
