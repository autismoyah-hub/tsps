// Run after `yarn build`: node --test tests/cold-war-recordings.test.cjs
// Cold War's scenes and steps by tick against rsprox.com recordings (normal worlds, revision 243), and every way out of them.
// A: 300c2e36841f43ea9c1ae44288bc0a0e, B: 93016b8ba75f4a3390e0351f3ffc9e04, C: 6ea42b7da4a64bd783eba09f208e19a3.
// Real players, packets, dialogue, maps and plugins.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
require("./helpers/clean-hook-log.cjs");

const KGP = "cold-war:kgp", HIDE = "cold-war:hide", GREETING = "cold-war:greeting", VERSION = "cold-war:save-version";
const SUIT = 10595, PENGUIN = 846, COINS = 995;
const PEN = [2645, 10424, 0], ICEBERG = [2660, 3989, 1], RELLEKKA = [2706, 3735, 0], ZOO = [2595, 3266, 0], LUMBRIDGE = [3222, 3218, 0];
const ATMOSPHERE = (161 << 16) | 1, FADE = 174, EYES = 504, SHIP = 505;
const LARRY = { ZOO: 827, RELLEKKA: 828, ICEBERG: 829, FARM: 1980 };
let core;

before(async () => {
  h.key = "cold_war";
  h.tick = h.worldTick;
  await h.setup([[2660, 3989], [2706, 3735], [2595, 3266], [3205, 3265], [2660, 10397], [2645, 10424], [2675, 10418], [2656, 10423],
    [2643, 4033], [2635, 4055], [2630, 4013], [2650, 4040], LUMBRIDGE], { definitions: true });
  core = h.core;
});
after(() => h.teardown());

const at = (f) => { const l = f.player.getLocation(); return [l.getX(), l.getY(), l.getZ()]; };
const quests = (f) => h.stage(f);
const carried = (f, id) => f.player.getInventory().getAmount(id);
const worn = (f) => f.player.getEquipment().getItems()[core.Equipment.CAPE_SLOT]?.getId() ?? -1;
const inCopy = (f) => f.player.getPrivateArea() !== null;
const blocked = (f) => f.player.getMovementQueue().isMovementBlocked();
const CUTSCENE = 542;
const inScene = (f) => blocked(f) || f.player.getPacketSender().getVarbit(CUTSCENE) === 1;
const own = (f, id) => [...core.World.getNpcs()].filter((npc) => npc?.getOwner?.() === f.player && npc.getId() === id);
/** A copy's tile as the real map's, for `anchor` (a real tile) shown on the player's start in the copy. */
const items = (f, ids) => { for (const [id, amount] of ids) f.player.getInventory().adds(id, amount); };

/** A player with a log of what they are sent, each entry with its tick. */
function actor(t, { stage, tile, suit = false, attributes = {}, carry = [] }) {
  const f = h.actor(t, { stage, at: tile, done: [], items: [COINS], attributes: { [VERSION]: 2, [GREETING]: "4,1,5", ...attributes } });
  for (const [key, value] of Object.entries(attributes)) f.player.setAttribute(key, value);
  f.player.setAttribute("account:onboarded", true);
  items(f, carry);
  const skills = f.player.getSkillManager();
  for (const skill of [core.Skill.HUNTER, core.Skill.AGILITY, core.Skill.CRAFTING, core.Skill.CONSTRUCTION, core.Skill.THIEVING]) {
    skills.setMaxLevels(skill, 50);
    skills.setCurrentLevel(skill, 50, false);
  }
  if (suit) f.player.getEquipment().setItem(core.Equipment.CAPE_SLOT, new core.Item(SUIT, 1));
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  h.ticks(f, 2);
  f.log = [];
  const sender = f.player.getPacketSender();
  const note = (name, entry) => {
    const original = sender[name].bind(sender);
    sender[name] = (...args) => {
      const row = entry(...args);
      if (row) f.log.push([f.tick, ...row]);
      return original(...args);
    };
  };
  note("mountSubInterface", (uid, id, _type, options) => {
    if (uid !== ATMOSPHERE) return null;
    if (id !== FADE) return ["over", id];
    return [options.postScripts[0].args[1] === 255 && options.postScripts[0].args[3] === 0 ? "out" : "in"];
  });
  note("sendSoundEffect", (id, _loops, delay = 0) => ["sound", id, delay]);
  note("sendAreaSound", (id, x, y) => ["area sound", id, x, y]);
  note("sendSong", (id) => ["song", id]);
  note("sendJingle", (id, ms) => ["jingle", id, ms]);
  note("sendInterface", (id) => ["window", id]);
  note("sendInterfaceAnimation", (component, seq) => ["window seq", component, seq]);
  note("sendCameraMoveTo", (_x, _y, height, { rate, rate2 }) => ["camera", height, rate, rate2]);
  note("sendCameraLookAt", (_x, _y, height, { rate, rate2 }) => ["look", height, rate, rate2]);
  note("sendCameraReset", () => ["camera back"]);
  note("sendGlobalGraphic", (graphic, tile) => ["graphic", graphic.getId(), tile.getX(), tile.getY()]);
  note("sendObjectAnimation", (_object, animation) => ["loc seq", animation.getId()]);
  const move = f.player.moveTo.bind(f.player);
  f.player.moveTo = (tile, ...rest) => {
    f.log.push([f.tick, "moved", tile.getX(), tile.getY()]);
    return move(tile, ...rest);
  };
  return f;
}
/** What the log has since `from`, as [ticks after it, ...], of the kinds named. */
const since = (f, from, ...kinds) => f.log.filter(([tick, kind]) => tick >= from && kinds.includes(kind)).map(([tick, ...rest]) => [tick - from, ...rest]);
const first = (f, from, kind, ...values) => since(f, from, kind).find((row) => values.every((value, i) => row[i + 2] === value))?.[0];

/** Continues lines and answers menus until `done`; the packet of the last continue goes out on `f.tick`, answered on the next. */
async function until(f, done, picks = [], limit = 200) {
  const queue = [...picks];
  for (let i = 0; i < limit; i++) {
    if (done()) return;
    const line = h.shown(f);
    if (line?.who === "menu") await h.choose(f, queue.shift() ?? assert.fail(`no pick for ${line.text}`));
    else if (line) await h.continueLine(f);
    else h.tick(f);
  }
  assert.fail(`never: ${done}; said ${JSON.stringify(f.said.slice(-3))}`);
}
const says = (f, text) => () => h.shown(f)?.text?.startsWith(text) === true;
const larry = (f, id, tile) => h.talk(f, h.spawn(f, id, tile));
const click = (f, id, x, y) => h.dispatch(f, { type: "object_option", id, x, y, clickType: 1 });
const npcsAt = (f, id) => own(f, id).map((npc) => [npc.getLocation().getX() - f.player.getLocation().getX(), npc.getLocation().getY() - f.player.getLocation().getY()]);

// ------------------------------------------------------------------------------------------------- the boats

for (const [name, from, landing, seq, start] of [
  // A t1485-1503, C t4768-4786: from the zoo as well, with one of Larry's stories first.
  ["Larry at the zoo, with the suit", ZOO, ICEBERG, 5735, async (f) => {
    items(f, [[SUIT, 1]]);
    await larry(f, LARRY.ZOO, [2596, 3266, 0]);
    await until(f, says(f, "On the way I'll tell you"), ["Yes, I have it.", "Yes"]);
    await h.continueLine(f);
  }],
  // C t3729-3740.
  ["the boat on the iceberg", [2659, 3988, 1], RELLEKKA, 5736, (f) => click(f, 21175, 2654, 3985)],
]) {
  test(`${name}: the ship, its song and jingle, and the landing`, async (t) => {
    const f = actor(t, { stage: 25, tile: from });
    await start(f);
    await until(f, () => f.log.some(([, kind]) => kind === "out"));
    const left = f.log.find(([, kind]) => kind === "out")[0];
    h.ticks(f, 14);
    const model = core.CacheDefinitions.getComponentId("peng_ship_journey:misc_shipmodel");
    assert.deepEqual(since(f, left, "song", "jingle", "window", "window seq").slice(0, 4), [
      [2, "song", 147], [2, "jingle", 171, 4200], [2, "window", SHIP], [2, "window seq", model, seq],
    ]);
    assert.equal(first(f, left, "moved", landing[0], landing[1]), 9);
    assert.equal(first(f, left, "in"), 10);
    assert.deepEqual(at(f), landing);
    assert.equal(blocked(f), false);
  });
}

test("Larry's teleport lands with the fade in, three ticks after the fade out", async (t) => {
  // A t1556-1559, C t3569-3572.
  const f = actor(t, { stage: 5, tile: ZOO, carry: [[8778, 10], [1539, 10], [2347, 1]] });
  await larry(f, LARRY.ZOO, [2596, 3266, 0]);
  await until(f, () => f.log.some(([, kind]) => kind === "out"), ["Yes, I have all the materials.", "Yes"]);
  const left = f.log.find(([, kind]) => kind === "out")[0];
  h.ticks(f, 5);
  assert.deepEqual(since(f, left, "out", "in", "moved"), [[0, "out"], [3, "moved", 2660, 3989], [3, "in"]]);
  assert.equal(blocked(f), false);
});

// ------------------------------------------------------------------------------------------------- the hide

const useOnHide = (f, itemId, objectId) => h.PM.emitItemOnObject({ player: f.player, itemId, item: new core.Item(itemId, 1), slot: 0, objectId,
  location: { x: 2664, y: 3990, z: 1 }, handled: false,
  object: { getId: () => objectId, getDefinition: () => core.ObjectDefinition.forId(objectId), getLocation: () => new core.Location(2664, 3990, 1) } });

test("the bird hide goes up in four ticks and is covered in six, with their sounds", (t) => {
  // C t3588-3592 and t3601-3607.
  const f = actor(t, { stage: 5, tile: [2667, 3993, 1], carry: [[8778, 10], [1539, 10], [2347, 1], [952, 1]] });
  let from = f.tick;
  useOnHide(f, 8778, 21179);
  h.ticks(f, 3);
  assert.ok(!f.player.getAttribute(HIDE));
  h.tick(f);
  assert.equal(f.player.getAttribute(HIDE), 1);
  assert.deepEqual(since(f, from, "out", "in", "sound"), [[0, "out"], [0, "sound", 2104, 0], [4, "in"]]);
  h.ticks(f, 3);
  from = f.tick;
  useOnHide(f, 952, 21180);
  h.ticks(f, 5);
  assert.equal(quests(f), 5);
  h.tick(f);
  assert.equal(quests(f), 10);
  assert.deepEqual(since(f, from, "out", "in", "sound", "graphic"), [[0, "graphic", 1018, 2668, 3993], [2, "out"], [2, "sound", 1470, 0], [6, "in"]]);
  assert.equal(blocked(f), false);
});

// ------------------------------------------------------------------------------------------------- the scenes

test("the observation: the camera a tick after the copy, the eyes, the song and Larry two ticks on", async (t) => {
  // C t3634-3666.
  const f = actor(t, { stage: 10, tile: [2666, 3985, 1], attributes: { [HIDE]: 2 } });
  await larry(f, LARRY.ICEBERG, [2667, 3985, 1]);
  await until(f, says(f, "Look, here come two penguins now."));
  const from = f.log.find(([, kind]) => kind === "out")[0];
  assert.deepEqual(since(f, from, "out", "in", "camera", "look", "over", "song"), [
    [0, "out"], [4, "camera", 275, 90, 90], [4, "look", 225, 90, 90], [6, "over", EYES], [6, "song", 219],
  ]);
  assert.equal(f.said.at(-1).tick - from, 6);
  await until(f, says(f, "EVIL."));
  await h.continueLine(f);
  const greeted = f.tick;
  await until(f, () => quests(f) === 15);
  assert.equal(f.tick - greeted, 13);
  assert.deepEqual(at(f), [2666, 3985, 1]);
  h.ticks(f, 3);
  assert.equal(inScene(f), false);
});

const bards = (t, more = {}) => actor(t, { stage: 115, tile: [2667, 10397, 0], suit: true, attributes: { [KGP]: 1 }, carry: [[10592, 1], [10593, 1]], ...more });

test("the bards' song: its shots, the guard's walk and shouts, and the player slipping out", async (t) => {
  // B t3588-3663, A t3869-3940.
  const f = bards(t);
  await larry(f, 840, [2668, 10397, 0]);
  await until(f, says(f, "And a 1 and a 2"), ["Yes."]);
  const from = f.log.find(([, kind]) => kind === "out")[0];
  assert.equal(quests(f), 120);
  assert.deepEqual(since(f, from, "out", "in", "camera", "look", "song"), [
    [0, "out"], [3, "song", 218], [4, "camera", 300, 90, 90], [4, "look", 300, 90, 90], [4, "in"],
  ]);
  assert.equal(f.said.at(-1).tick - from, 8);
  await h.continueLine(f);
  const ready = f.tick;
  await until(f, says(f, "Wait, wait."));
  assert.equal(f.said.at(-1).tick - ready, 4);
  await until(f, says(f, "There once was a Pescallion"));
  assert.deepEqual([own(f, 835).length, own(f, 837).length, own(f, 836).length], [1, 1, 0]);
  await until(f, says(f, "But shed a small tear"));
  await h.continueLine(f);
  const entered = f.tick, [guard] = own(f, 833);
  assert.ok(guard);
  await until(f, says(f, "Now might be a good time"));
  assert.equal(f.said.at(-1).tick - entered, 7);
  await h.continueLine(f);
  const out = f.tick;
  assert.equal(first(f, out, "out"), 0);
  h.ticks(f, 3);
  assert.deepEqual(since(f, out, "moved").at(-1), [3, "moved", 2662, 10396]);
  assert.equal(f.player.getAttribute(KGP), 2);
  h.ticks(f, 3);
  assert.equal(inScene(f), false);
});

test("Pong, asked about the doors, leaves Ping his own lines; Ping says them all", async (t) => {
  // A t3672-3745, B t3387-3468.
  for (const [clicked, others] of [[840, ["Ping", "Pong"]], [839, ["Ping"]]]) {
    const f = actor(t, { stage: 110, tile: [2667, 10396, 0], suit: true, attributes: { [KGP]: 1 } });
    const said = await h.converse(f, () => larry(f, clicked, [2667, 10397, 0]));
    assert.deepEqual([...new Set(said.map((line) => line.split(":")[0]).filter((who) => who !== "PLAYER"))].sort(), others);
    assert.equal(quests(f), 115);
  }
});

const caught = (f) => f.player.moveTo(new core.Location(2673, 10418, 0));
const atDoor = (t) => actor(t, { stage: 120, tile: [2671, 10418, 0], suit: true, attributes: { [KGP]: 2 } });

test("Pescaling Pax: two shots, the suit gone at the anti-magic, and he comes over", async (t) => {
  // B t3702-3733, A t3978-4010.
  const f = atDoor(t);
  const from = f.tick;
  caught(f);
  await until(f, says(f, "And we'll move this little penguin"));
  assert.deepEqual(since(f, from, "out", "in", "camera", "look", "song"), [
    [0, "out"], [3, "song", 219], [4, "camera", 300, 1, 90], [4, "look", 300, 50, 50], [4, "in"], [7, "camera", 225, 5, 5], [7, "look", 150, 5, 5],
  ]);
  assert.equal(f.said.at(-1).tick - from, 7);
  assert.deepEqual(npcsAt(f, 834), [[5, 2]]);
  assert.equal(own(f, 833).length, 0);
  await until(f, says(f, "It appears we have a visitor!"));
  assert.equal(f.player.getNpcTransformationId(), PENGUIN);
  await until(f, says(f, "Haa haa!"));
  assert.notEqual(f.player.getNpcTransformationId(), PENGUIN);
  assert.deepEqual(npcsAt(f, 833), [[0, -1], [1, 1]]);
  assert.deepEqual(since(f, f.tick, "camera", "look"), [[0, "camera", 300, 3, 3], [0, "look", 300, 5, 5]]);
  await until(f, () => quests(f) === 125);
  assert.deepEqual(at(f), PEN);
  assert.equal(carried(f, SUIT), 0);
  h.ticks(f, 3);
  assert.equal(inScene(f), false);
});

test("the war plans: the song, the sweep, the quest done, and back where the player stood", async (t) => {
  // B t3899-3919, A t4157-4177.
  const f = actor(t, { stage: 130, tile: [2668, 3989, 1], attributes: { [KGP]: 2 } });
  await larry(f, LARRY.ICEBERG, [2669, 3989, 1]);
  await until(f, () => f.log.some(([, kind]) => kind === "out"));
  const from = f.log.find(([, kind]) => kind === "out")[0];
  h.ticks(f, 15);
  assert.equal(quests(f), 130);
  h.tick(f);
  assert.equal(quests(f), 135);
  h.ticks(f, 6);
  assert.deepEqual(since(f, from, "camera").map(([tick, , height]) => [tick, height]),
    [[4, 300], [7, 325], [8, 325], [9, 325], [10, 375], [11, 375], [12, 400], [13, 425]]);
  assert.equal(first(f, from, "song", 219), 3);
  assert.deepEqual(since(f, from, "out", "in"), [[0, "out"], [4, "in"], [16, "out"], [20, "in"]]);
  assert.equal(first(f, from, "moved", 2668, 3989), 19);
  assert.deepEqual(at(f), [2668, 3989, 1]);
  assert.equal(inScene(f), false);
});

// ------------------------------------------------------------------------------------------------- the outpost and the course

test("the KGP's breach: the guard's puff, his call with the flap, and the second fall after the move", (t) => {
  // B t3209-3224; A t3509-3525 and t3755-3771 load the iceberg a tick longer.
  const f = actor(t, { stage: 110, tile: [2653, 4037, 1] });
  const from = f.tick;
  h.PM.emitObjectInteraction({ player: f.player, objectId: 21158, option: "Enter", clickType: 1, location: { x: 2638, y: 4011, z: 1 }, handled: false,
    object: { getId: () => 21158, getDefinition: () => undefined, getLocation: () => new core.Location(2638, 4011, 1) } });
  h.ticks(f, 16);
  assert.deepEqual(since(f, from, "sound", "area sound", "out", "in", "moved"), [
    [0, "area sound", 1930, 2653, 4036], [3, "sound", 3362, 0], [4, "out"], [8, "moved", 2660, 3989], [12, "sound", 2727, 0], [12, "in"],
  ]);
  assert.deepEqual(f.animations.filter(({ id }) => id === 836).map(({ tick }) => tick - from), [4, 9]);
  assert.equal(own(f, 841).length, 0);
  assert.equal(blocked(f), false);
});

test("the booth: the blast door's sounds and the player's walk through it", (t) => {
  // B t3674-3680, A t3951-3957.
  const f = actor(t, { stage: 120, tile: [2655, 10408, 0], suit: true, attributes: { [KGP]: 2 } });
  const from = f.tick, tiles = [];
  h.PM.emitObjectInteraction({ player: f.player, objectId: 21055, option: "Operate", clickType: 1, location: { x: 2655, y: 10407, z: 0 }, handled: false,
    object: { getId: () => 21055, getDefinition: () => undefined, getLocation: () => new core.Location(2655, 10407, 0) } });
  for (let i = 1; i <= 8; i++) {
    h.tick(f);
    tiles.push(at(f).slice(0, 2).join());
  }
  assert.deepEqual(since(f, from, "loc seq", "sound"), [[0, "loc seq", 5731], [0, "sound", 71, 0], [6, "loc seq", 5733], [6, "sound", 70, 0]]);
  assert.deepEqual(tiles.slice(0, 6), ["2655,10408", "2655,10408", "2656,10408", "2657,10408", "2658,10408", "2658,10410"]);
});

test("the chasm fades on the click and lands three ticks later", (t) => {
  // A t4069-4072, B t3809-3812.
  const f = actor(t, { stage: 130, tile: [2656, 10423, 0] });
  const from = f.tick;
  h.PM.emitObjectInteraction({ player: f.player, objectId: 21035, option: "Climb", clickType: 1, location: { x: 2657, y: 10423, z: 0 }, handled: false,
    object: { getId: () => 21035, getDefinition: () => undefined, getLocation: () => new core.Location(2657, 10423, 0) } });
  h.ticks(f, 4);
  assert.deepEqual(since(f, from, "out", "in", "moved"), [[0, "out"], [3, "moved", 2630, 4013], [3, "in"]]);
});

test("a crusher sounds as it leaves its row and is back in silence two ticks later", (t) => {
  // A t3281-3287, B t2971-2979.
  const f = actor(t, { stage: 100, tile: [2635, 4055, 0], suit: true });
  const npcs = [[856, 2633, 4053], [859, 2634, 4056], [857, 2632, 4056], [858, 2631, 4053]].map(([id, x, y]) => h.spawn(f, id, [x, y, 0]));
  t.mock.method(Math, "random", () => 0.9);
  f.player.moveTo(new core.Location(2637, 4053, 1));
  assert.deepEqual(at(f), [2635, 4055, 0]);
  const rows = () => npcs.map((npc) => npc.getLocation().getY()).join();
  const seen = [];
  for (let i = 0; i < 6; i++) {
    const from = f.tick + 1;
    h.tick(f);
    seen.push([rows(), since(f, from, "area sound").filter(([, , id]) => id === 3356).map(([, , , x, y]) => `${x},${y}`).filter((tile) => tile !== "2630,4056" && tile !== "2629,4053").sort().join(" ")]);
  }
  const moves = seen.filter(([now, sounds], i) => i === 0 || now !== seen[i - 1][0] || sounds);
  const OUT = ["4054,4055,4055,4054", "2631,4053 2632,4056 2633,4053 2634,4056"], HOME = ["4053,4056,4056,4053", ""];
  assert.deepEqual(moves.slice(-3).map((move) => move.join("|")).sort(), [OUT, HOME, OUT].map((move) => move.join("|")).sort());
});

test("the zoo penguin's mission report opens as a scroll", (t) => {
  // A t1721, B t1372, C t5016.
  const f = actor(t, { stage: 45, tile: ZOO, carry: [[10597, 1]] });
  h.PM.emitItemAction({ player: f.player, itemId: 10597, item: new core.Item(10597, 1), slot: 1, option: "Read", clickType: 1, handled: false });
  assert.equal(f.player.getInterfaceId(), 220);
  const line = (n) => core.CacheDefinitions.getComponentId(`messagescroll:messcroll${n}`);
  const sent = new Map(f.calls.filter(({ name }) => name === "sendString").map(({ args: [text, component] }) => [component, text]));
  assert.equal(sent.get(line(6)), "<col=000000>Codename:<col=800000> Pop");
  assert.equal(sent.get(line(10)), "<col=000000>suggested.");
  assert.equal(sent.get(line(11)), "");
});

// ------------------------------------------------------------------------------------------------- the greeting

const GREETING_ON = 3308, EMOTE_CHAT = 3303;
const varbit = (f, id) => f.player.getPacketSender().getVarbit(id);
const emote = (f, child) => h.dispatch(f, { type: "widget_action", widgetId: (223 << 16) | child, groupId: 223, childId: child, buttonNum: 1, opId: 1, slot: -1 });

test("a greeting ends once the sheep is five tiles off, and the opening is said again", async (t) => {
  // C t5182-5203.
  const f = actor(t, { stage: 45, tile: [3197, 3264, 0], carry: [[SUIT, 1]] });
  const farmer = h.spawn(f, LARRY.FARM, [3198, 3263, 0]);
  await h.talk(f, farmer, 3);
  await until(f, () => f.player.getNpcTransformationId() === PENGUIN);
  const sheep = h.spawn(f, 731, [3198, 3265, 0]);
  const opening = "I should probably do the secret handshake";
  await h.talk(f, sheep, 3);
  assert.ok(says(f, opening)());
  await h.continueLine(f);
  assert.equal(varbit(f, GREETING_ON), 1);
  sheep.moveTo(f.player.getLocation().clone().add(4, 0));
  h.ticks(f, 2);
  assert.equal(varbit(f, GREETING_ON), 1);
  sheep.moveTo(f.player.getLocation().clone().add(5, 0));
  h.ticks(f, 2);
  assert.equal(varbit(f, GREETING_ON), 0);
  assert.equal(varbit(f, EMOTE_CHAT), 1, "kept, as live keeps it");
  sheep.moveTo(f.player.getLocation().clone().add(1, 0));
  await h.talk(f, sheep, 3);
  assert.ok(says(f, opening)());
});

test("the spell fades over three held ticks, and a logout beside Larry keeps the suit on", async (t) => {
  // rsprox.com 14ba9173e24f45968c4b0b0e266bf08c t35-38; C t5212 and 14ba9173 t0.
  const f = actor(t, { stage: 45, tile: [3211, 3263, 0], carry: [[SUIT, 1]] });
  await h.talk(f, h.spawn(f, LARRY.FARM, [3212, 3263, 0]), 3);
  await until(f, () => f.player.getNpcTransformationId() === PENGUIN);
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  assert.equal(worn(f), SUIT);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  assert.equal(f.player.getNpcTransformationId(), PENGUIN);
  const from = f.tick;
  f.player.moveTo(new core.Location(3211, 3230, 0));
  assert.equal(blocked(f), true);
  assert.equal(varbit(f, 3306), 0);
  h.ticks(f, 2);
  assert.equal(f.player.getNpcTransformationId(), PENGUIN);
  h.tick(f);
  assert.equal(h.shown(f).text, "The spell fades and you quickly climb out of the penguin suit.");
  assert.deepEqual([f.player.getNpcTransformationId(), carried(f, SUIT), blocked(f)], [-1, 1, false]);
  assert.deepEqual(since(f, from, "sound", "graphic"), [[0, "sound", 3372, 10]]);
});

// ------------------------------------------------------------------------------------------------- ways out

const WIDGET = (group, child, op, extra = {}) => ({ type: "widget_action", widgetId: (group << 16) | child, groupId: group, childId: child, buttonNum: op, opId: op, slot: 0, ...extra });
const CLICKS = {
  Escape: () => ({ type: "interface_close" }),
  "the run orb": (f) => ({ type: "varp_transmit", varpId: 173, value: f.player.isRunningReturn() ? 0 : 1 }),
  "a side tab": () => WIDGET(216, 2, 1),
  "a walk": (f) => ({ type: "move", worldX: f.player.getLocation().getX() + 1, worldY: f.player.getLocation().getY(), modifierFlags: 0, run: false }),
  "an emote": () => ({ type: "emote", index: 0, loop: false }),
};
async function send(f, packet) {
  await f.connection.dispatch([packet]);
  f.connection.processTurnPackets();
}
/** `line`: one the scene waits on inside its copy; `left`: the stage a player taken out of it has. */
const SCENES = [
  { name: "the observation", make: (t) => actor(t, { stage: 10, tile: [2666, 3985, 1], attributes: { [HIDE]: 2 } }), start: (f) => larry(f, LARRY.ICEBERG, [2667, 3985, 1]),
    line: "Aww", left: 10, done: 15 },
  { name: "the bards", make: bards, start: (f) => larry(f, 840, [2668, 10397, 0]), pick: "Yes.", line: "There once", left: 120, done: 120, kgp: 2 },
  { name: "Pescaling Pax", make: atDoor, start: caught, line: "It appears", left: 125, done: 125 },
];
const reach = async (f, scene) => {
  await scene.start(f);
  await until(f, () => inCopy(f) && says(f, scene.line)(), scene.pick ? [scene.pick] : []);
};
async function assertFree(f, what) {
  assert.equal(inScene(f), false, `${what}: the controls are back`);
  assert.equal(inCopy(f), false, `${what}: out of the copy`);
  f.player.getDialogueManager().startDialogues(new core.DialogueChainBuilder().add(new core.StatementDialogue(0, "A line.")));
  await send(f, CLICKS.Escape());
  assert.equal(f.player.getDialogueManager().isActive(), false, `${what}: Escape closes a chat`);
}

for (const scene of SCENES) {
  test(`${scene.name}: no click closes the line it waits on`, async (t) => {
    const f = scene.make(t);
    await reach(f, scene);
    const line = f.player.getDialogueManager().getCurrent();
    for (const [name, packet] of Object.entries(CLICKS)) {
      await send(f, packet(f));
      assert.ok(f.player.getDialogueManager().getCurrent() === line && f.player.getPacketSender().getChatboxGroupId() !== -1, name);
    }
    await until(f, () => !inScene(f) && quests(f) === scene.done);
  });

  test(`${scene.name}: a move out, a real death and a logout leave nothing of it on the player`, async (t) => {
    for (const [way, leave] of [["a move out", (f) => f.player.moveTo(new core.Location(...LUMBRIDGE))],
      ["a death", (f) => { f.player.setHitpoints(0); f.player.appendDeath(); }]]) {
      const f = scene.make(t);
      await reach(f, scene);
      leave(f);
      h.ticks(f, 20);
      assert.equal(quests(f), scene.left, way);
      if (scene.kgp) assert.equal(f.player.getAttribute(KGP), scene.kgp, way);
      if (scene.left !== 125) await assertFree(f, way);
      else assert.equal(inScene(f), false, way);
    }
    const f = scene.make(t);
    await reach(f, scene);
    h.PM.callArea(f.player.getArea(), "leave", f.player, true); // as Player.onLogout does, before the hooks
    h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    assert.equal(inCopy(f), false);
    assert.equal(quests(f), scene.left);
  });

  test(`${scene.name}: another box over its line ends it, and stays`, async (t) => {
    const f = scene.make(t);
    await reach(f, scene);
    core.StatementDialogue.send(f.player, "A lone box.");
    const sender = f.player.getPacketSender();
    h.ticks(f, 6);
    assert.equal(inScene(f), false);
    assert.equal(inCopy(f), false);
    assert.equal(sender.getChatboxGroupId(), 229, "the box is still up");
    assert.equal(quests(f), scene.left);
    h.ticks(f, 25);
    assert.equal(quests(f), scene.left);
  });

  test(`${scene.name}: a move or a box in its first fade opens no copy`, async (t) => {
    for (const cut of [(f) => f.player.moveTo(new core.Location(...LUMBRIDGE)), (f) => core.StatementDialogue.send(f.player, "A lone box.")]) {
      const f = scene.make(t);
      await scene.start(f);
      await until(f, () => blocked(f), scene.pick ? [scene.pick] : []);
      if (inCopy(f)) assert.fail("already in it");
      const boxed = scene.name === "Pescaling Pax" && cut.length && String(cut).includes("lone box");
      if (boxed) continue; // No talk is on yet: his scene plays, and its own first line comes in the box's place.
      cut(f);
      h.ticks(f, 8);
      assert.equal(inCopy(f), false);
      assert.equal(inScene(f), false);
    }
  });
}

test("a trip or a step cut short by a move lets the player go where they are", (t) => {
  const f = actor(t, { stage: 130, tile: [2656, 10423, 0] });
  h.PM.emitObjectInteraction({ player: f.player, objectId: 21035, option: "Climb", clickType: 1, location: { x: 2657, y: 10423, z: 0 }, handled: false,
    object: { getId: () => 21035, getDefinition: () => undefined, getLocation: () => new core.Location(2657, 10423, 0) } });
  assert.equal(blocked(f), true);
  f.player.moveTo(new core.Location(...LUMBRIDGE));
  h.ticks(f, 6);
  assert.deepEqual(at(f), LUMBRIDGE);
  assert.equal(blocked(f), false);
});

// ------------------------------------------------------------------------------------------------- stale talks

/** Each talk that moves the quest on, up to the line before it does. */
const TALKS = [
  { name: "the start", stage: 0, npc: 827, tile: ZOO, line: "Okay, why not! But first", pick: ["Yes."], from: 5 },
  { name: "the plan", stage: 15, npc: 829, tile: [2666, 3985, 1], line: "We can't discuss it here", pick: ["That's crazy!"] },
  { name: "the book", stage: 20, npc: 828, tile: [2706, 3734, 0], line: "Here's the book." },
  { name: "the suit shown", stage: 25, npc: 827, tile: ZOO, carry: [[SUIT, 1]], line: "Yes, I have it.", pick: ["Yes, I have it."] },
  { name: "the destroyed hide", stage: 30, npc: 829, tile: [2666, 3985, 1], line: "Boat rides lower my stress level.", pick: ["I don't think it was the penguins."] },
  { name: "Fred", stage: 60, npc: 732, tile: [3189, 3274, 0], line: "Don't play neutral", pick: ["I need to talk to you about penguins.", "Bully Fred"] },
  { name: "the army", stage: 105, npc: 829, tile: [2666, 3985, 1], line: "That's a pretty tall order." },
  { name: "Noodle", stage: 75, npc: 844, tile: [2648, 4003, 1], suit: true, line: "Yea, begreat." },
  { name: "Noodle's trade", stage: 80, npc: 844, tile: [2648, 4003, 1], suit: true, carry: [[1939, 1], [314, 5]], line: "Yeah, I got it.", pick: ["Yeah, I got it."] },
  { name: "the debriefing", stage: 90, npc: 841, tile: [2650, 10384, 0], suit: true, carry: [[10597, 1], [10598, 1], [10599, 1]], line: "How very industrious" },
  { name: "the instructor", stage: 100, npc: 847, tile: [2652, 4037, 1], suit: true, attributes: { "cold-war:penguin-lap-state": 3 }, line: "Just go through the gate" },
  { name: "the bards' errand", stage: 110, npc: 840, tile: [2667, 10397, 0], suit: true, line: "Because your aura" },
];
const TAKEN = {
  "moved away": (f) => f.player.moveTo(new core.Location(...(at(f)[1] > 3900 ? [2655, 3995, 1] : LUMBRIDGE))),
  "dead": (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
};
for (const talk of TALKS) {
  test(`${talk.name}: its last line does nothing for a player taken away, nor under another's window`, async (t) => {
    for (const [how, take] of [...Object.entries(TAKEN), ["the bank", (f) => f.player.getBank(0).open()]]) {
      const f = actor(t, talk);
      await larry(f, talk.npc, [talk.tile[0] + 1, talk.tile[1], talk.tile[2]]);
      await until(f, says(f, talk.line), talk.pick);
      const before = [quests(f), f.player.getInventory().getValidItems().map((item) => `${item.getId()}x${item.getAmount()}`).join()];
      take(f);
      const group = f.player.getPacketSender().getChatboxGroupId();
      if (group >= 0) await f.connection.dispatch([{ type: "dialogue_continue", widgetId: (group << 16) | 5, childIndex: -1 }]);
      const window = f.player.getInterfaceId();
      h.ticks(f, 3);
      if (how !== "dead") assert.equal(f.player.getInventory().getValidItems().map((item) => `${item.getId()}x${item.getAmount()}`).join(), before[1], how);
      assert.equal(quests(f), before[0], how);
      assert.equal(h.shown(f), null, how);
      if (how === "the bank") assert.equal(f.player.getInterfaceId(), window, "the bank stays");
    }
  });
}
