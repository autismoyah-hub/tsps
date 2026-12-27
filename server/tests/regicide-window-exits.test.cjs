// Run after `yarn build`: node --test tests/regicide-window-exits.test.cjs
// Regicide's windows and boxes, left by every way out: the still, the message and item boxes, the book, the King's
// Messenger's coming and the ambush's talk (regicide-talk-exits has the letter and the end). What another feature opens stays, and each box closes itself alone. Ours: no
// public recording leaves one part-way. Real packets, plugins, cache and map.
const assert = require("node:assert/strict");
const { test, before, after, afterEach } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const h = require("./quest-capture-harness.cjs");
const { setup, AT, NPC, ITEM, HAD_TAR, DOWN_WELL, DEATH, STILL, LETTER, INDEXED_BOOK, actor, sender, slot, count, bits, tile, move, mine,
  login, logout, until, press, click, useOnLoc, LEAVE, STAY, COVER, forced, free } = require("./helpers/regicide-exits.cjs");

before(async (t) => {
  const Still = require("../plugins/quests/regicide/Still.Regicide");
  const { register } = Still;
  // Burn queued fuel without cooling so both full-bar cases reach the exit action.
  t.mock.method(Still, "register", (api, common) => register(api, common, { random: () => 0.3 }), { times: 1 });
  await setup();
});
after(() => h.teardown());
// The world frees the slots of NPCs gone at the end of its cycle, which the harness does not run: over this file they would run out.
afterEach(() => h.core.World.getNpcs().releaseHeldSlots());

const removals = (f) => f.calls.filter(({ name }) => name === "sendInterfaceRemoval").length;
const goOn = (f, group) => f.connection.dispatch([{ type: "dialogue_continue", widgetId: (group << 16) | (group === 193 ? 0 : 5), childIndex: -1 }]);
const shut = async (f) => { if (f.player.getDialogueManager().isActive() || f.player.getInterfaceId() > 0) await f.connection.dispatch([{ type: "interface_close" }]); h.ticks(f, 3); };
// ---- the still -------------------------------------------------------------------------------
const BUTTON = { COAL: 119, PRESSURE_UP: 129, TAR_UP: 131 };
const still = (f, child) => press(f, (STILL << 16) | child);
const varp = (f, id) => sender(f).varps.get(id);
async function atStill(t, { full }) {
  const f = actor(t, "still", { items: [ITEM.TAR, ...Array(12).fill(ITEM.COAL)] });
  await useOnLoc(f, ITEM.TAR, [4026, 2927, 3212]);
  until(f, () => f.player.getInterfaceId() === STILL);
  if (!full) {
    await still(f, BUTTON.TAR_UP);
    h.ticks(f, 4);
    return f;
  }
  await still(f, BUTTON.TAR_UP);
  await still(f, BUTTON.TAR_UP);
  for (let i = 0; i < 20 && (varp(f, 331) & 0x1fff) < 1 << 8; i++) h.tick(f);
  await still(f, BUTTON.PRESSURE_UP);
  for (let i = 0; i < 400 && varp(f, 330) !== 26; i++) {
    if (Math.log2((varp(f, 331) >>> 13) & 0x1fff) <= 5 && i % 8 === 0) await still(f, BUTTON.COAL);
    h.tick(f);
  }
  assert.equal(varp(f, 330), 26, "the bar is full");
  return f;
}
/** A cast or a tablet with a window up is refused ("You cannot do that right now."), and the still stays. */
const closesStill = new Set(["Escape", "moved far", "a death", "a one-tile walk", "the bank", "a main modal"]);

test("the still left part-way: the tar stays in, nothing comes out and it falls quiet", async (t) => {
  for (const [how, act] of Object.entries({ ...LEAVE, "a forced move": forced, ...STAY, ...COVER })) {
    const f = await atStill(t, { full: false }), [does, up] = [act].flat();
    await does(f);
    h.ticks(f, 9);
    if (up) assert.ok(up(f), `${how}: still open`);
    if (up) sender(f).sendInterfaceRemoval();
    if (closesStill.has(how)) assert.notEqual(f.player.getInterfaceId(), STILL, how);
    else sender(f).sendInterfaceRemoval();
    h.tick(f);
    assert.notEqual(bits(f) & HAD_TAR, 0, `${how}: the tar is kept`);
    if (how !== "a death") assert.deepEqual([count(f, ITEM.NAPHTHA), count(f, ITEM.BARREL)], [0, 1], how);
    const sounds = () => f.calls.filter(({ name, args }) => name === "sendSoundEffect" && args[0] >= 1364 && args[0] <= 1367).length, quiet = sounds();
    h.ticks(f, 8);
    assert.equal(sounds(), quiet, `${how}: quiet`);
    if (how !== "a death") free(f, how);
  }
  const f = await atStill(t, { full: false });
  logout(f);
  assert.notEqual(bits(f) & HAD_TAR, 0);
  assert.equal(count(f, ITEM.NAPHTHA), 0);
});

test("the still left with the bar full: one barrel of naphtha for the empty one, whichever way", async (t) => {
  for (const [how, act] of Object.entries({ ...LEAVE, "a forced move": forced, ...STAY, ...COVER })) {
    const f = await atStill(t, { full: true }), [does, up] = [act].flat();
    await does(f);
    h.ticks(f, 3);
    if (up) assert.ok(up(f), `${how}: still open`);
    if (!closesStill.has(how) && f.player.getInterfaceId() === STILL) sender(f).sendInterfaceRemoval();
    h.ticks(f, 1);
    assert.equal(bits(f) & HAD_TAR, 0, `${how}: the tar is used`);
    if (how !== "a death") assert.deepEqual([count(f, ITEM.NAPHTHA), count(f, ITEM.BARREL)], [1, 0], how);
    h.ticks(f, 6);
    if (how === "a death") continue;
    assert.deepEqual([count(f, ITEM.NAPHTHA), count(f, ITEM.BARREL)], [1, 0], `${how}: once`);
    await shut(f);
    free(f, how);
  }
});


for (const full of [false, true]) test(`Close on the still preserves a covering window, full = ${full}`, async (t) => {
  for (const [name, [open, up]] of Object.entries(COVER)) {
    const f = await atStill(t, { full });
    await open(f);
    assert.ok(up(f), name);
    await still(f, 167);
    h.ticks(f, 3);
    assert.ok(up(f), name);
    assert.equal(sender(f).isSubInterfaceOpen(STILL), false, name);
    assert.equal(count(f, ITEM.NAPHTHA), Number(full), name);
    await still(f, 167);
    assert.ok(up(f), name);
    assert.equal(count(f, ITEM.NAPHTHA), Number(full), name);
  }
});

test("the cave arrival and its fade leave a replacement menu and overlay alone", async (t) => {
  const f = actor(t, "inCave", { stage: 2 });
  await click(f, [4007, 2312, 9623]);
  until(f, () => tile(f)[1] === 3216);
  const [open, up] = COVER["a make menu"];
  await open(f);
  h.ticks(f, 2);
  const target = (161 << 16) | 1;
  const other = sender(f).mountSubInterface(target, 94, 1);
  h.ticks(f, 5);
  assert.ok(up(f));
  assert.equal(sender(f).getSubInterfaceAt(target), other);
});

test("Idris waits for Continue on the cave exit box (8085242c t2140-2143)", async (t) => {
  const f = actor(t, "inCave", { stage: 2, bits: DOWN_WELL });
  await click(f, [4007, 2312, 9623]);
  until(f, () => h.shown(f)?.text === "You exit the cave...");
  h.ticks(f, 38);
  assert.equal(sender(f).getChatboxGroupId(), 229);
  assert.equal(h.shown(f)?.text, "You exit the cave...");
  assert.equal(mine(f, NPC.IDRIS).length, 1);
  await h.continueLine(f);
  until(f, () => h.shown(f)?.npcId === NPC.IDRIS);
  assert.equal(sender(f).getChatboxGroupId(), 231);
  assert.equal(mine(f, NPC.IDRIS).length, 1);
});

test("a stop called off on each cave crossing tick leaves a usable arrival box and releases the fade on Continue", async (t) => {
  for (let tick = 0; tick <= 6; tick++) {
    const f = actor(t, "inCave", { stage: 2, bits: DOWN_WELL });
    await click(f, [4007, 2312, 9623]);
    h.ticks(f, tick);
    h.PM.emitServerShutdown({ timestamp: Date.now() });
    h.ticks(f, 12);
    assert.equal(tile(f)[1], 3216, `landing at ${tick}`);
    assert.equal(sender(f).getVarbit(12393), 1, "held through Continue");
    assert.equal(h.shown(f)?.text, "You exit the cave...");
    await h.continueLine(f);
    free(f, `arrival at ${tick}`);
    until(f, () => h.shown(f)?.npcId === NPC.IDRIS, 50);
    for (let i = 0; i < 30 && h.stage(f) === 2; i++) {
      if (h.shown(f)) await h.continueLine(f);
      else h.tick(f);
    }
    assert.equal(h.stage(f), 3);
    h.ticks(f, 12);
    assert.equal(mine(f, NPC.IDRIS, NPC.MORVRAN, NPC.ESSYLLT).length, 0);
    free(f, "after the scouts");
  }
});

// ---- message and item boxes ------------------------------------------------------------------
const BOXES = {
  "the coal tar": { text: "You fill the barrel with coal tar.", start: async (t) => {
    const f = actor(t, "swamp", { items: [ITEM.BARREL] });
    await click(f, [3975, 2263, 3127]);
    return f;
  } },
  "the sulphur": { text: "You break off a piece of the formation.", start: async (t) => {
    const f = actor(t, "swamp");
    await click(f, [3963, 2261, 3130]);
    return f;
  } },
  "the footprints": { text: "You find some fresh tracks", start: async (t) => {
    const f = actor(t, "footprints", { stage: 6 });
    const loc = findLoc(2004, AT.footprints);
    await click(f, loc);
    return f;
  } },
  "the way out of the cave": { text: "You exit the cave...", start: async (t) => {
    const f = actor(t, "inCave", { stage: 11 });
    await click(f, [4007, 2312, 9623]);
    until(f, () => tile(f)[1] < 9000);
    h.ticks(f, 3);
    return f;
  } },
};
function findLoc(id, [px, py]) {
  const { MapObjects, Location } = h.core;
  for (let x = px - 10; x <= px + 10; x++) for (let y = py - 10; y <= py + 10; y++) if (MapObjects.get(id, new Location(x, y, 0))) return [id, x, y];
  return assert.fail(`no loc ${id}`);
}
for (const [name, box] of Object.entries(BOXES)) {
  test(`${name}: its box closes itself alone, goes with the player and gives way to whatever opens`, async (t) => {
    const open = async () => {
      const f = await box.start(t);
      until(f, () => h.shown(f));
      f.group = sender(f).getChatboxGroupId();
      f.had = JSON.stringify([h.stage(f), bits(f)]);
      return f;
    };
    const f = await open(), from = removals(f);
    assert.ok(h.shown(f).text.startsWith(box.text) || name === "the footprints", h.shown(f).text);
    await h.continueLine(f);
    h.ticks(f, 3);
    assert.deepEqual([h.shown(f), sender(f).getChatboxGroupId(), removals(f) - from], [null, -1, 0], "its Continue");
    free(f, "continued");
    for (const [how, act] of Object.entries({ ...LEAVE, "a forced move": forced, ...STAY, ...COVER })) for (const later of [false, true]) {
      const g = await open(), [does, up] = [act].flat();
      await does(g);
      // Its Continue, on its way as that happened or a little after: a lone box of another's own group takes it for itself.
      if (later) h.ticks(g, 2);
      if (how !== "another's box") await goOn(g, g.group);
      h.ticks(g, 8);
      if (up) assert.ok(up(g), `${how}: still open`);
      assert.ok(!g.player.getDialogueManager().isActive() || h.shown(g)?.npcId === DEATH, `${how}: nothing is left behind`);
      if (how !== "a death") assert.equal(JSON.stringify([h.stage(g), bits(g)]), g.had, how);
      if (up) sender(g).sendInterfaceRemoval();
      h.ticks(g, 3);
      if (how !== "a death") free(g, how);
    }
  });
}

// ---- the book ----------------------------------------------------------------
test("the Big Book of Bangs lets go however it is closed", async (t) => {
  const read = async () => {
    const f = actor(t, "road", { items: [ITEM.BOOK] });
    await h.dispatch(f, { type: "inventory_action", widgetId: 149 << 16, slot: slot(f, ITEM.BOOK), itemId: ITEM.BOOK, option: "Read" });
    assert.equal(f.player.getInterfaceId(), INDEXED_BOOK);
    return f;
  };
  for (const [how, act] of Object.entries({ ...LEAVE, "a forced move": forced, ...STAY, ...COVER })) {
    const f = await read(), [does, up] = [act].flat();
    await does(f);
    h.ticks(f, 8);
    if (up) assert.ok(up(f), `${how}: still open`);
    if (how === "a death") continue;
    sender(f).sendInterfaceRemoval();
    h.ticks(f, 2);
    free(f, how);
  }
});

// ---- the King's Messenger ----------------------------------------------------------------------
test("the King's Messenger speaks to nobody who has left, and over nothing they have open; he comes again", async (t) => {
  t.mock.method(Math, "random", () => 0);
  for (const [how, act] of Object.entries({ ...LEAVE, ...COVER })) {
    const f = actor(t, "road", { stage: 0 }), [does, up] = [act].flat();
    login(f);
    until(f, () => mine(f, NPC.MESSENGER).length, 420);
    await does(f);
    h.ticks(f, 6);
    if (how === "a death") {
      h.ticks(f, 12);
      assert.ok(f.said.every(({ npcId }) => npcId === DEATH), `${how}: he says nothing`);
      continue;
    }
    assert.equal(h.shown(f)?.npcId, undefined, `${how}: he says nothing`);
    if (up) {
      h.ticks(f, 6);
      assert.ok(up(f), `${how}: still open`);
      sender(f).sendInterfaceRemoval();
    }
    until(f, () => h.shown(f), 80);
    for (let i = 0; i < 20 && h.shown(f); i++) await h.continueLine(f);
    assert.deepEqual([h.stage(f), count(f, ITEM.KINGS_MESSAGE), mine(f, NPC.MESSENGER).length], [1, 1, 0], how);
  }
});

test("the King's Messenger's box: left before it, no letter and no stage; he comes again", async (t) => {
  t.mock.method(Math, "random", () => 0);
  for (const [how, act] of Object.entries({ ...LEAVE, "a forced move": forced, Escape: STAY.Escape, "a one-tile walk": STAY["a one-tile walk"], ...COVER })) {
    const f = actor(t, "road", { stage: 0 }), [does, up] = [act].flat();
    login(f);
    until(f, () => h.shown(f), 420);
    await does(f);
    if (how !== "another's box") await goOn(f, 231);
    h.ticks(f, 6);
    assert.deepEqual([h.stage(f), count(f, ITEM.KINGS_MESSAGE)], [0, 0], how);
    if (up) assert.ok(up(f), `${how}: still open`);
    if (how === "a death") continue;
    if (up) sender(f).sendInterfaceRemoval();
    until(f, () => mine(f, NPC.MESSENGER).length && h.shown(f), 80);
  }
});

// ---- the rest of the ways out --------------------------------------------------------------------
test("a logout with a box, the book or the King's Messenger's talk up: nothing given, nobody left behind", async (t) => {
  for (const [name, box] of Object.entries(BOXES)) {
    const f = await box.start(t);
    until(f, () => h.shown(f));
    const had = JSON.stringify([h.stage(f), bits(f), f.player.getInventory().getFreeSlots()]);
    logout(f);
    assert.equal(JSON.stringify([h.stage(f), bits(f), f.player.getInventory().getFreeSlots()]), had, name);
    assert.equal(f.player.getMovementQueue().isMovementBlocked(), false, name);
  }
  const reader = actor(t, "road", { items: [ITEM.BOOK] });
  await h.dispatch(reader, { type: "inventory_action", widgetId: 149 << 16, slot: slot(reader, ITEM.BOOK), itemId: ITEM.BOOK, option: "Read" });
  assert.equal(reader.player.getInterfaceId(), INDEXED_BOOK);
  logout(reader);
  assert.deepEqual([count(reader, ITEM.BOOK), reader.player.getMovementQueue().isMovementBlocked()], [1, false]);
  t.mock.method(Math, "random", () => 0);
  const f = actor(t, "road", { stage: 0 });
  login(f);
  until(f, () => h.shown(f), 420);
  logout(f);
  assert.deepEqual([h.stage(f), count(f, ITEM.KINGS_MESSAGE), mine(f, NPC.MESSENGER).length], [0, 0, 0]);
});

test("the run orb, an emote and a side tab at the King's Messenger's box: no letter without his talk, and he can be heard out", async (t) => {
  t.mock.method(Math, "random", () => 0);
  for (const how of ["the run orb", "an emote", "a side tab"]) {
    const f = actor(t, "road", { stage: 0 });
    login(f);
    until(f, () => h.shown(f), 420);
    const owner = sender(f).getChatboxOwner();
    if (how === "a side tab") assert.ok(slot(f, ITEM.LAW) >= 0);
    await STAY[how](f);
    if (how === "a side tab") {
      h.tick(f);
      assert.equal(sender(f).getChatboxOwner(), owner);
      assert.equal(h.shown(f)?.npcId, NPC.MESSENGER);
    }
    h.ticks(f, 3);
    assert.deepEqual([h.stage(f), count(f, ITEM.KINGS_MESSAGE)], [0, 0], how);
    until(f, () => h.shown(f), 80);
    for (let i = 0; i < 20 && h.shown(f); i++) await h.continueLine(f);
    assert.deepEqual([h.stage(f), count(f, ITEM.KINGS_MESSAGE)], [1, 1], how);
  }
});

test("a forced move with Iorwerth's letter open: no stage, and a fresh encounter on returning to the road", async (t) => {
  const f = actor(t, "road", { stage: 13, items: [ITEM.IORWERTHS_MESSAGE] });
  h.tick(f);
  await f.connection.dispatch([{ type: "move", worldX: 2575, worldY: 3297, modifierFlags: 0, run: false }]);
  until(f, () => h.shown(f));
  for (let i = 0; i < 20 && f.player.getInterfaceId() !== LETTER; i++) await h.continueLine(f);
  await forced(f);
  h.ticks(f, 6);
  if (f.player.getInterfaceId() === LETTER) await f.connection.dispatch([{ type: "interface_close" }]);
  h.ticks(f, 3);
  assert.deepEqual([h.stage(f), count(f, ITEM.IORWERTHS_MESSAGE)], [13, 1]);
  assert.equal(mine(f, NPC.ARIANWYN).length, 0);
  move(f, AT.road);
  h.ticks(f, 2);
  await f.connection.dispatch([{ type: "move", worldX: 2599, worldY: 3297, modifierFlags: 0, run: false }]);
  until(f, () => h.shown(f)?.npcId === NPC.ARIANWYN);
  assert.match(h.shown(f)?.text ?? "", /^Are you the human/);
  await shut(f);
  free(f, "forced");
});
