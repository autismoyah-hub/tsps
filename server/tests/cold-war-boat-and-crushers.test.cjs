// Run after `yarn build`: node --test tests/cold-war-boat-and-crushers.test.cjs
// Cold War's boat, bird hide, blast door, pen door, chasm and crusher pool, tick by tick as public recordings of normal worlds
// have them (rsprox.com; the ids and ticks stand beside each expectation). Real packets, plugins, maps and ticks.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
require("./helpers/clean-hook-log.cjs");

const SHIP = 505, FADE = 174, FADE_SCRIPT = 948, MAIN_MODAL = (161 << 16) | 16, ATMOSPHERE = (161 << 16) | 1;
const PLANK = 8778, NAILS = 1539, HAMMER = 2347, SPADE = 952, SUIT = 10595;
const ICEBERG = "2660,3989,1", RELLEKKA = "2706,3735,0";
const STORIES = [/42 ways penguins can torture you/, /how I learned to teleport/, /how I got this great rucksack/];

before(async () => {
  h.key = "cold_war";
  h.tick = h.worldTick;
  await h.setup([[2660, 3989], [2706, 3735], [2595, 3266], [2655, 10408], [2645, 10424], [2656, 10423], [2630, 4013], [2635, 4055], [3222, 3218]], { definitions: true });
});
after(() => h.teardown());

const at = (f) => { const l = f.player.getLocation(); return `${l.getX()},${l.getY()},${l.getZ()}`; };
const held = (f) => f.player.getMovementQueue().isMovementBlocked();

/** An actor whose fades, sounds, jingles, animations and door leaves are noted with their ticks. */
function actor(t, { stage, tile, items = [], attributes = {}, suit = false }) {
  const f = h.actor(t, { stage, at: tile, done: [], attributes: { "cold-war:save-version": 2, ...attributes } });
  for (const [id, amount] of items) f.player.getInventory().adds(id, amount);
  if (suit) f.player.getEquipment().setItem(h.core.Equipment.CAPE_SLOT, new h.core.Item(SUIT, 1));
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  h.ticks(f, 3);
  const sender = f.player.getPacketSender(), seen = f.seen = [];
  const note = (what) => seen.push([f.tick, what]);
  const spy = (name, say) => {
    const real = sender[name].bind(sender);
    sender[name] = (...args) => { const what = say(...args); if (what) note(what); return real(...args); };
  };
  spy("mountSubInterface", (uid, group, type, options) => {
    const script = options?.postScripts?.find(({ scriptId }) => scriptId === FADE_SCRIPT);
    if (script) return script.args[3] === 0 ? "fade out" : "fade in";
    return group === SHIP ? "ship" : null;
  });
  spy("sendJingle", (id, ms, options) => `jingle ${id} ${ms}${options?.silenceFirst ? " over silence" : ""}`);
  spy("sendInterfaceAnimation", (uid, animation) => ((uid >> 16) === SHIP ? `ship model ${uid & 0xffff} ${animation}` : null));
  spy("sendSoundEffect", (id) => `sound ${id}`);
  spy("sendGlobalGraphic", (graphic, where) => `graphic ${graphic.getId()} ${where.getX()},${where.getY()}`);
  spy("sendObjectAnimation", (object, animation) => `object ${animation.getId()}`);
  return f;
}
/** Plays `ticks` ticks and returns what was seen and where the player was, in ticks since the first `from`. */
async function watch(f, ticks, from, start) {
  f.seen.length = 0;
  const tiles = new Map([[f.tick, at(f)]]), ship = [];
  await start();
  for (let i = 0; i < ticks; i++) {
    tiles.set(f.tick, at(f));
    ship.push([f.tick, f.player.getPacketSender().getSubInterfaceAt(MAIN_MODAL)?.groupId === SHIP]);
    h.tick(f);
  }
  const zero = f.seen.find(([, what]) => what === from)?.[0];
  assert.notEqual(zero, undefined, `${from} in ${JSON.stringify(f.seen)}`);
  const when = (what) => f.seen.filter(([, seen]) => seen === what).map(([tick]) => tick - zero);
  const shipGone = ship.find(([tick, up], i) => !up && i > 0 && ship[i - 1][1])?.[0];
  return { when, zero, tile: (tick) => tiles.get(zero + tick), shipGone: shipGone - zero, seen: f.seen.map(([tick, what]) => [tick - zero, what]) };
}
const click = (f, id, x, y) => () => h.dispatch(f, { type: "object_option", id, x, y, clickType: 1 });
const use = (f, itemId, objectId, x, y) => async () => {
  const slot = f.player.getInventory().getItems().findIndex((item) => item?.getId() === itemId);
  await h.dispatch(f, { type: "item_on_object", itemId, slot, widgetId: 149 << 16, objectId, x, y });
};

/**
 * Landing and fade-in of every public boat, in ticks from its fade out. Out: 300c2e36 t1492, 6ea42b7d t4776, cb49e38e t615,
 * e3402f25 t166, 39bb598d t14384, 634c34be t168. Back: 6ea42b7d t3729, 759e19c9 t3110, e5bc92cb t24418, c0a924ce t5455,
 * cbfeddda t3955.
 */
const BOATS = {
  out: [[9, 11], [9, 10], [9, 10], [9, 12], [9, 11], [9, 12]],
  back: [[10, 11], [10, 12], [10, 12], [10, 13], [10, 11]],
};
const sailed = (way, run) => {
  const [land, shore, from] = way === "out" ? [9, ICEBERG, /./] : [10, RELLEKKA, /./];
  assert.ok(BOATS[way].every(([landing]) => landing === land));
  assert.deepEqual([run.when("ship"), run.when("jingle 171 4200 over silence"), run.when(`ship model 1 ${way === "out" ? 5735 : 5736}`)], [[2], [2], [2]]);
  assert.match(run.tile(land - 1), from);
  assert.notEqual(run.tile(land - 1), shore);
  assert.equal(run.tile(land), shore);
  const [fadeIn] = run.when("fade in");
  assert.equal(run.shipGone, fadeIn, "the journey closes as the screen comes back");
  for (const [, recorded] of BOATS[way]) assert.ok(Math.abs(recorded - fadeIn) <= 1, `${fadeIn} beside the recorded ${recorded}`);
};

test("the boat off the iceberg lands on the tenth tick, with its jingle and moving ship", async (t) => {
  const f = actor(t, { stage: 20, tile: [2657, 3988, 1] });
  const run = await watch(f, 24, "fade out", click(f, 21175, 2654, 3985));
  sailed("back", run);
  assert.equal(held(f), false);
  assert.equal(f.player.getInterfaceId() < 0, true);
});

test("with the suit shown at the zoo Larry tells a story and takes the boat, landing on the ninth tick", async (t) => {
  const f = actor(t, { stage: 25, tile: [2596, 3266, 0], items: [[SUIT, 1]] });
  await h.talk(f, h.spawn(f, 827, [2597, 3266, 0]));
  while (h.shown(f)?.who !== "menu") await h.continueLine(f);
  await h.choose(f, "Yes, I have it.");
  while (h.shown(f)?.who !== "menu") await h.continueLine(f);
  assert.equal(h.shown(f).text, "Yes|No");
  await h.choose(f, "Yes");
  assert.ok(STORIES.some((story) => story.test(h.shown(f).text)), h.shown(f).text);
  assert.equal(h.shown(f).npcId, 828);
  sailed("out", await watch(f, 22, "fade out", () => h.continueLine(f)));
  assert.equal(held(f), false);
});

test("Travel at Rellekka tells a story first, and each of the three can come", async (t) => {
  const heard = new Set();
  const draw = t.mock.method(Math, "random");
  for (const roll of [0, 0.4, 0.8]) {
    const f = actor(t, { stage: 85, tile: [2706, 3734, 0] });
    const larry = h.spawn(f, 828, [2707, 3734, 0]);
    draw.mock.mockImplementation(() => roll);
    await h.talk(f, larry, 4);
    draw.mock.restore();
    t.mock.method(Math, "random");
    heard.add(STORIES.findIndex((story) => story.test(h.shown(f)?.text)));
    assert.equal(at(f), "2706,3734,0", "not before the line is continued");
    await h.continueLine(f);
    h.ticks(f, 12);
    assert.equal(at(f), ICEBERG);
  }
  assert.ok(!heard.has(-1));
});

test("a window opened on the way is not closed by the landing, and a death on the way is the death's own", async (t) => {
  const f = actor(t, { stage: 20, tile: [2657, 3988, 1] });
  await click(f, 21175, 2654, 3985)();
  h.ticks(f, 6);
  f.player.getBank(0).open();
  h.ticks(f, 14);
  assert.equal(f.player.getInterfaceId(), 12);
  assert.deepEqual([at(f), held(f)], [RELLEKKA, false]);
  const g = actor(t, { stage: 20, tile: [2657, 3988, 1] });
  await click(g, 21175, 2654, 3985)();
  h.ticks(g, 6);
  g.player.setHitpoints(0);
  g.player.appendDeath();
  h.ticks(g, 25);
  assert.equal(held(g), false);
  assert.notEqual(at(g), RELLEKKA);
  assert.notEqual(g.player.getPacketSender().getSubInterfaceAt(MAIN_MODAL)?.groupId, SHIP);
});

// 6ea42b7d t3588 and t3601, 759e19c9 t2997 and t3008, e5bc92cb t24191 and t24205, c0a924ce t5290 and t5303, cbfeddda t3830 and t3844.
test("the bird hide's frame is up four ticks after the fade, and the snow on six after the spade", async (t) => {
  const f = actor(t, { stage: 5, tile: [2667, 3993, 1], items: [[PLANK, 10], [NAILS, 10], [HAMMER, 1], [SPADE, 1]] });
  const built = [];
  const say = f.player.sendMessage;
  f.player.sendMessage = (text, ...rest) => { built.push([f.tick, text]); return say(text, ...rest); };
  const frame = await watch(f, 12, "fade out", use(f, PLANK, 21246, 2664, 3990));
  assert.deepEqual([frame.when("sound 2104"), frame.when("fade in")], [[0], [4]]);
  assert.deepEqual(built.splice(0).map(([tick, text]) => [tick - frame.zero, text]), [[4, "You create the bird hide structure."]]);
  assert.equal(held(f), false);
  const snow = await watch(f, 14, "graphic 1018 2668,3993", use(f, SPADE, 21246, 2664, 3990));
  assert.deepEqual([snow.when("fade out"), snow.when("sound 1470"), snow.when("fade in")], [[2], [2], [6]]);
  assert.deepEqual(built.map(([tick, text]) => [tick - snow.zero, text]), [[6, "You finish the bird hide."]]);
  assert.deepEqual([h.stage(f), held(f)], [10, false]);
});

// 300c2e36 t3951-3957, 93016b8b t3674-3680, cb49e38e t1379-1385, e11421ff t3353-3359.
test("from the booth the player is through the blast door on the sixth tick, as it closes", async (t) => {
  const f = actor(t, { stage: 120, tile: [2655, 10406, 0], attributes: { "cold-war:kgp": 2 } });
  const run = await watch(f, 18, "object 5731", click(f, 21055, 2655, 10407));
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6].map(run.tile),
    ["2655,10408,0", "2655,10408,0", "2655,10408,0", "2656,10408,0", "2657,10408,0", "2658,10408,0", "2658,10410,0"]);
  assert.deepEqual([run.when("sound 71"), run.when("object 5733"), run.when("sound 70")], [[0], [6], [6]]);
  assert.equal(held(f), false);
});

// 300c2e36 t4050-4052, 93016b8b t3789-3791, cb49e38e t1616-1618, e11421ff t3480-3482.
test("the pen door swings open for the player once an Icelord is dead, both ways, and stays shut before", async (t) => {
  const leaf = () => h.core.MapObjects.get(21168, new h.core.Location(2638, 10424, 0), null) != null;
  const f = actor(t, { stage: 125, tile: [2640, 10424, 0] });
  await click(f, 21167, 2639, 10424)();
  h.ticks(f, 4);
  assert.deepEqual([at(f).split(",")[0] >= "2639", leaf()], [true, false]);
  assert.ok(f.messages.some(({ text }) => text === "The Ice Lords prevent your escape."));
  for (const [from, over, back] of [[[2640, 10424, 0], "2638,10424,0", false], [[2637, 10424, 0], "2639,10424,0", true]]) {
    const g = actor(t, { stage: 130, tile: from });
    await click(g, 21167, 2639, 10424)();
    let opened = null, shut = null;
    for (let i = 0; i < 12; i++) {
      if (leaf()) opened ??= g.tick;
      else if (opened !== null) shut ??= g.tick;
      h.tick(g);
    }
    assert.equal(shut - opened, 2, `back: ${back}`);
    assert.equal(at(g), over);
    assert.equal(g.seen.filter(([, what]) => what === "sound 62").length, 1);
    assert.equal(held(g), false);
  }
});

// 300c2e36 t4069-4072, 93016b8b t3809-3812, cb49e38e t1635-1638, e11421ff t3502-3505.
test("the chasm fades on arrival and comes out three ticks later", async (t) => {
  const f = actor(t, { stage: 130, tile: [2655, 10422, 0] });
  const run = await watch(f, 12, "fade out", click(f, 21035, 2657, 10423));
  assert.match(run.tile(2), /,10423,0$/);
  assert.equal(run.tile(3), "2630,4013,1");
  assert.deepEqual(run.when("fade in"), [3]);
  assert.equal(held(f), false);
});

/**
 * The pool, recording by recording: the game's clock (map_clock) as the player drops in, the ticks until they climb out, and the
 * ticks each kind of crusher went out and home in between. cb49e38e shows no clock; 826 is one that fits it.
 */
const POOLS = [
  { clock: 570055, ticks: 11, jumps: { 856: [[3], [5]], 857: [[3, 9], [5]], 858: [[3, 7], [1, 5, 9]], 859: [[7], [1, 9]] } }, // 300c2e36 t3278
  { clock: 465397, ticks: 11, jumps: { 856: [[1], [3]], 857: [[3, 9], [5]], 858: [[1, 5, 9], [3, 7]], 859: [[1, 9], [3]] } }, // 93016b8b t2970
  { clock: 826, ticks: 14, jumps: { 856: [[2, 12], [4]], 857: [[6, 12], [2, 8]], 858: [[4, 8, 12], [2, 6, 10]], 859: [[4, 12], [6]] } }, // cb49e38e t787
  { clock: 644705, ticks: 17, jumps: { 856: [[3, 13], [5, 15]], 857: [[5, 11], [1, 7, 13]], 858: [[1, 5, 9, 13], [3, 7, 11, 15]], 859: [[5, 13], [7, 15]] } }, // e11421ff t2402
];
const HOME = { 856: 4053, 857: 4056, 858: 4053, 859: 4056 };
const crushers = () => {
  const found = [];
  for (const npc of h.core.World.getNpcs()) if (npc && HOME[npc.getId()]) found.push(npc);
  return found;
};

test("the crushers jump on the recorded ticks of all four pools, with a sound on the way out only", async (t) => {
  const { World } = h.core, clock = World.processCycle;
  t.after(() => { World.processCycle = clock; });
  const standing = crushers();
  const own = standing.length ? [] : [[856, 2629, 4053], [857, 2630, 4056], [858, 2631, 4053], [857, 2632, 4056], [856, 2633, 4053], [859, 2634, 4056]]
    .map(([id, x, y]) => { const npc = h.core.NPC.create(id, new h.core.Location(x, y, 0)); World.getNpcs().add(npc); return npc; });
  t.after(() => { for (const npc of own) World.getNpcs().remove(npc); });
  for (const pool of POOLS) {
    const f = actor(t, { stage: 100, tile: [2637, 4051, 1], suit: true });
    const sounds = [];
    const { Sounds } = h.core, play = Sounds.playAreaSound;
    Sounds.playAreaSound = (options) => { if (options.soundId === 3356) sounds.push([f.tick, options.x, options.y, options.radius]); return play.call(Sounds, options); };
    try {
      // Off the ledge with the recording's clock, into the water where no crusher comes.
      World.processCycle = pool.clock - 2;
      await h.dispatch(f, { type: "move", worldX: 2637, worldY: 4053, modifierFlags: 0, run: false });
      while (at(f) !== "2635,4055,0" && World.processCycle < pool.clock) h.tick(f);
      assert.deepEqual([at(f), World.processCycle], ["2635,4055,0", pool.clock]);
      const rows = new Map(crushers().map((npc) => [npc, npc.getLocation().getY()]));
      const jumps = {};
      for (let n = 1; n <= pool.ticks - 1; n++) {
        h.tick(f);
        for (const npc of crushers()) {
          const y = npc.getLocation().getY();
          if (y === rows.get(npc)) continue;
          rows.set(npc, y);
          const out = y !== HOME[npc.getId()], list = (jumps[npc.getId()] ??= [new Set(), new Set()])[out ? 0 : 1];
          list.add(n);
          assert.equal(sounds.some(([tick, x, from]) => tick === f.tick && x === npc.getLocation().getX() && from === HOME[npc.getId()]), out, `${npc.getId()} at ${n}`);
        }
      }
      assert.deepEqual(Object.fromEntries(Object.entries(jumps).map(([id, [out, home]]) => [id, [[...out], [...home]]])), pool.jumps, `clock ${pool.clock}`);
      assert.ok(sounds.every(([, , , radius]) => radius === 5));
    } finally {
      Sounds.playAreaSound = play;
    }
    f.player.moveTo(new h.core.Location(3222, 3218, 0));
    h.ticks(f, 3);
    assert.ok(crushers().every((npc) => npc.getLocation().getY() === HOME[npc.getId()]), "home once nobody swims");
    const still = crushers().map((npc) => npc.getLocation().getY());
    h.ticks(f, 12);
    assert.deepEqual(crushers().map((npc) => npc.getLocation().getY()), still, "and at rest");
  }
});
