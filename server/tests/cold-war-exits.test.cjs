// Run after `yarn build`: node --test tests/cold-war-exits.test.cjs
// Every way out of Cold War's talks and timed steps: a real death, a teleport by spell and by tablet, a move, a forced move, a
// logout, each click that closes a chat, and another feature's box or window. Ours but where a recording is named in
// cold-war-recordings.test.cjs: no public recording breaks one off. Real players, packets, maps and plugins.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const { stopCalledOff, dress, h, SUIT, ZOO, ICEBERG, setup, ready, WINDOWS, force, play, PLAYED } = require("./helpers/cold-war.cjs");
const { AWAY, CLICKS, OTHER_BOXES, readyToTeleport, logout, each, box } = require("./helpers/tears-of-guthix-interrupts.cjs");

before(async () => {
  h.key = "cold_war";
  await setup();
});
after(() => h.teardown());

const ATMOSPHERE = (161 << 16) | 1, SETTLE = 24;
const STAGES = ["quest.cold_war.stage", "cold-war:hide", "cold-war:farmer", "cold-war:kgp", "cold-war:pong-chat", "cold-war:flights", "cold-war:phrase-asked"];
const progress = (f) => STAGES.map((key) => Number(f.player.getAttribute(key)) || 0);
const TRACKED = [SUIT, 10592, 10593, 10594, 10596, 10597, 10598, 10599, 10600, 341, 1939, 314, 8778, 1539];
const worn = (f) => f.player.getEquipment().getItems()[h.core.Equipment.CAPE_SLOT]?.getId() ?? -1;
const items = (f) => TRACKED.map((id) => f.player.getInventory().getAmount(id) + (worn(f) === id ? 1 : 0));
const blocked = (f) => f.player.getMovementQueue().isMovementBlocked();

// ------------------------------------------------------------------------------------------------- the talks

/** The suit's own box, for a penguin taken out of Larry's reach. */
const FADED = "The spell fades and you quickly climb out of the penguin suit.";
const EMOTES = [4, 1, 6];
/** The client's answer to what is up. */
function answer(f) {
  const menu = h.MultiChatboxPrompt.getPending(f.player);
  if (menu) return { type: "dialogue_continue", widgetId: h.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: menu.options.indexOf(f.picks[0]) + 1 };
  const group = box(f)[0];
  return { type: "dialogue_continue", widgetId: (group << 16) | ([231, 217].includes(group) ? 5 : group === 229 ? 4 : 0), childIndex: -1 };
}
/** The next box, through a greeting's emotes; false once the talk is over or in a scene's copy. */
async function step(f) {
  const line = h.shown(f);
  if (line?.who === "menu") await h.choose(f, f.picks.shift());
  else if (line) await h.continueLine(f);
  for (let i = 0; i < 6 && !h.shown(f); i++) {
    if (f.player.getPacketSender().getVarbit(3308) === 1) {
      const child = f.moves.shift();
      await h.dispatch(f, { type: "widget_action", widgetId: (223 << 16) | child, groupId: 223, childId: child, buttonNum: 1, opId: 1, slot: -1 });
    } else h.tick(f);
  }
  return h.shown(f) !== null && !f.player.getPrivateArea() && !blocked(f);
}
async function begin(t, talk) {
  const f = await ready(t, talk);
  readyToTeleport(f);
  f.picks = [...(talk.picks ?? [])];
  f.moves = [...EMOTES];
  await talk.start(f);
  return f;
}
async function atBox(t, talk, index) {
  const f = await begin(t, talk);
  for (let i = 0; i < index; i++) assert.ok(await step(f));
  return f;
}
for (const next of ["line", "option", "option widget"]) {
  test(`Larry ignores a batched answer to the next ${next}`, async (t) => {
    const talk = PLAYED["the start"], reference = await begin(t, talk);
    for (let index = 0; index < 50; index++) {
      const first = answer(reference);
      if (!await step(reference)) break;
      const expected = h.shown(reference);
      if ((expected.who === "menu") !== (next !== "line")) continue;
      const f = await atBox(t, talk, index);
      const reply = answer(reference);
      const second = next === "option widget" ? {
        type: "widget_action", groupId: reply.widgetId >>> 16, childId: reply.widgetId & 65535,
        widgetId: reply.widgetId, buttonNum: 1, opId: 1, slot: reply.childIndex,
      } : reply;
      await f.connection.dispatch([first, second]);
      h.tick(f);
      assert.deepEqual(h.shown(f), expected);
      assert.equal(h.stage(f), h.stage(reference));
      await step(f);
      assert.notDeepEqual(h.shown(f), expected);
      return;
    }
    assert.fail(`no ${next} found`);
  });
}

for (const amount of [true, false]) {
  test(`Larry yields to a ${amount ? "dialogue_amount" : "dialogue_input"} reply before or after a tick`, async () => {
    for (const held of [false, true]) await each(async (t) => {
      const talk = PLAYED["the start"], f = await begin(t, talk), stale = answer(f);
      const sender = f.player.getPacketSender(), replies = [];
      const action = { execute(value) { replies.push(value); } };
      if (amount) {
        f.player.setEnteredAmountAction(action);
        sender.sendEnterAmountPrompt("How many?");
      } else {
        f.player.setEnteredSyntaxAction(action);
        sender.sendEnterInputPrompt("What name?");
      }
      if (held) h.tick(f);
      assert.ok(sender.hasInputPrompt());
      await f.connection.dispatch([amount ? { type: "dialogue_amount", amount: 5 } : { type: "dialogue_input", value: "abc" }]);
      f.connection.processTurnPackets();
      assert.deepEqual(replies, [amount ? 5 : "abc"]);
      assert.equal(sender.getChatboxGroupId(), -1);
      await h.dispatch(f, stale);
      assert.equal(h.shown(f), null);
      assert.equal(h.stage(f), 0);
      await play(f, talk.start, talk.picks);
      assert.equal(h.stage(f), 5);
    });
  });
}

test("Inventory with an occupied slot keeps Larry's line usable after a tick", async (t) => {
  const f = await begin(t, PLAYED["the start"]), first = h.shown(f);
  assert.ok(first);
  assert.ok(f.player.getInventory().getItems()[0]?.getId() > 0);
  await f.connection.dispatch([{ type: "widget_action", widgetId: (161 << 16) | 62, groupId: 161, childId: 62, slot: -1, buttonNum: 1, opId: 1 }]);
  h.tick(f);
  assert.deepEqual(h.shown(f), first);
  assert.ok(await step(f));
  assert.notDeepEqual(h.shown(f), first);
});

test("a replacement mount of Larry's own group survives a stale Continue", async (t) => {
  const f = await begin(t, PLAYED["the start"]), stale = answer(f);
  const sender = f.player.getPacketSender(), target = (162 << 16) | 568;
  const original = sender.getSubInterfaceAt(target);
  assert.ok(original);
  sender.mountSubInterface(target, original.groupId, 0);
  const replacement = sender.getSubInterfaceAt(target);
  assert.ok(replacement && replacement !== original);
  await h.dispatch(f, stale);
  h.ticks(f, 2);
  assert.equal(sender.getSubInterfaceAt(target), replacement);
  assert.equal(f.player.getDialogueManager().getOwner(), undefined);
});

/** The boxes worth breaking off: the first, the last, each menu, and each whose answer changes the quest or the pack. */
async function breaks(talk) {
  return each(async (t) => {
    const f = await begin(t, talk), chosen = new Set([0]);
    let was = JSON.stringify([progress(f), items(f)]), i = 0;
    for (;; i++) {
      if (h.shown(f)?.who === "menu") {
        chosen.add(i);
        if (!f.picks.length) break;
      }
      const on = await step(f), now = JSON.stringify([progress(f), items(f)]);
      if (now !== was) chosen.add(i);
      was = now;
      if (!on) break;
    }
    return [...chosen.add(i)];
  });
}

const TALKS = Object.entries(PLAYED).filter(([name]) => name !== "Pescaling Pax");
for (const [name, talk] of TALKS) {
  test(`${name}: broken off, it does nothing more`, async () => {
    const boxes = await breaks(talk);
    const cases = [
      ...Object.entries(AWAY).flatMap(([way, leave]) => [[way, leave, 0], [`${way}, settled`, leave, 8]]),
      ["a forced move", force, 0], ["a forced move, landed", force, 6],
      ...Object.entries(CLICKS).map(([way, click]) => [way, click, 0]),
      ...Object.entries(OTHER_BOXES).map(([what, open]) => [what, open, 0]),
      ...Object.entries(WINDOWS).map(([what, [open, isUp]]) => [what, open, 0, isUp]),
      ["a logout", (f) => { logout(f); f.player.setRegistered(false); }, 0],
    ];
    for (const i of boxes) for (const [how, act, wait, isUp] of cases) await each(async (t) => {
      const label = `${how}, box ${i + 1}`;
      const f = await atBox(t, talk, i), reply = answer(f), had = items(f), was = progress(f);
      // The suit's own rules (it comes off on a death or out of reach) are not the talk's.
      const kept = () => items(f).slice(1);
      await act(f);
      if (wait) h.ticks(f, wait);
      if (how in OTHER_BOXES) {
        assert.notEqual(box(f)[0], -1, `${label}: it stays`);
      } else if (how !== "the run orb" && how !== "a logout") {
        await f.connection.dispatch([reply]);
        f.connection.processTurnPackets();
      }
      h.ticks(f, 4);
      assert.deepEqual(progress(f), was, label);
      if (!how.includes("death")) assert.deepEqual(kept(), had.slice(1), label);
      if (isUp) assert.ok(isUp(f), `${label}: it stays`);
      if (how in OTHER_BOXES) assert.notEqual(box(f)[0], -1, `${label}: still there`);
      else if (how !== "the run orb" && how !== "a logout") {
        const left = h.shown(f);
        assert.ok(left === null || left.text === FADED, `${label}: nothing of the talk is left`);
      }
    });
  });
}

/** Stages set inside a talk that goes on: a player broken off there must be able to have the rest of it, with no login. */
const MIDWAY = { 40: "the zoo greeting", 95: "the debriefing" };
for (const [midway, name] of Object.entries(MIDWAY)) {
  test(`${name} broken off at stage ${midway} is had again from there, with no login`, async () => {
    const talk = PLAYED[name];
    for (const [how, act] of [["Escape", CLICKS.Escape], ["another talk", OTHER_BOXES["another talk"]], ["the bank", WINDOWS["the bank"][0]]]) {
      let seen = 0;
      for (let i = 0, on = true; on; i++) await each(async (t) => {
        const f = await begin(t, talk);
        for (let n = 0; on && n < i; n++) on = await step(f);
        if (!on || progress(f)[0] !== Number(midway)) return;
        seen++;
        await act(f);
        h.ticks(f, 4);
        f.player.getPacketSender().sendInterfaceRemoval();
        h.ticks(f, 2);
        assert.equal(progress(f)[0], Number(midway), `${how}, box ${i + 1}: broken off`);
        await play(f, talk.start, talk.picks);
        assert.equal(progress(f)[0], Number(midway) + 5, `${how}, box ${i + 1}: goes on`);
      });
      assert.ok(seen > 0, how);
    }
  });
}

test("no other talk sets a stage it goes on from", async () => {
  const found = new Set();
  for (const [name, talk] of TALKS) await each(async (t) => {
    const f = await begin(t, talk), stages = [];
    for (let on = true; on;) {
      stages.push(progress(f)[0]);
      on = h.shown(f)?.who === "menu" && !f.picks.length ? false : await step(f);
    }
    h.ticks(f, 4);
    const last = progress(f)[0];
    for (const stage of stages) if (stage !== talk.stage && stage !== last) found.add(`${stage} ${name}`);
  });
  assert.deepEqual([...found].sort(), Object.entries(MIDWAY).map((entry) => entry.join(" ")).sort());
});

test("an item gone while its box is up gives nothing and moves nothing on", async () => {
  for (const [name, gone] of [["the phrase", [341]], ["Noodle's trade", [1939]], ["Noodle's trade", [314]], ["the debriefing", [10598]], ["the song, of Ping", [10593]]]) {
    await each(async (t) => {
      const talk = PLAYED[name], boxes = await breaks(talk), last = name === "the phrase" ? boxes.at(-2) : boxes.find((i) => i > 0 && i !== boxes.at(-1)) ?? boxes.at(-1);
      const f = await atBox(t, talk, 0), was = progress(f)[0];
      for (const id of gone) f.taken = id;
      // Taken away behind the talk's back at every box from the first: whichever step wants it finds it gone.
      let on = true;
      for (let i = 0; on && i < 40; i++) {
        if (i === 1 || i === last) for (const id of gone) f.player.getInventory().deleteNumber(id, 99);
        if (h.shown(f)?.who === "menu" && (!f.picks.length || !h.shown(f).text.split("|").includes(f.picks[0]))) break;
        on = await step(f);
      }
      h.ticks(f, 4);
      assert.equal(progress(f)[0], was, `${name} without ${gone}`);
      for (const id of [10599, 10600]) if (name === "Noodle's trade") assert.equal(f.player.getInventory().getAmount(id), 0, name);
    });
  }
});

// ------------------------------------------------------------------------------------------------- the timed steps

const object = (id, x, y, z) => (f) => h.PM.emitObjectInteraction({ player: f.player, objectId: id, option: "Open", clickType: 1, location: { x, y, z }, handled: false,
  object: { getId: () => id, getDefinition: () => undefined, getLocation: () => new h.core.Location(x, y, z) } });
const useOn = (itemId, objectId) => (f) => h.PM.emitItemOnObject({ player: f.player, itemId, item: new h.core.Item(itemId, 1), slot: 0, objectId,
  location: { x: 2664, y: 3990, z: 1 }, handled: false,
  object: { getId: () => objectId, getDefinition: () => h.core.ObjectDefinition.forId(objectId), getLocation: () => new h.core.Location(2664, 3990, 1) } });
const HIDE = [2667, 3993, 1];
/** Each step: the player, how it starts, the ticks it takes and, per tick, whether what it gives is already given. */
const STEPS = {
  "the hide's frame": { stage: 5, tile: HIDE, carry: [[8778, 10], [1539, 10], [2347, 1]], start: useOn(8778, 21179), ticks: 4 },
  "the hide's snow": { stage: 5, tile: HIDE, carry: [[952, 1]], attributes: { "cold-war:hide": 1 }, start: useOn(952, 21180), ticks: 6 },
  "into the outpost": { stage: 90, tile: ICEBERG, suit: true, start: object(21158, 2638, 4011, 1), ticks: 3 },
  "out of the outpost": { stage: 90, tile: ICEBERG, suit: true, move: [2658, 10371, 0], start: object(21171, 2658, 10370, 0), ticks: 3 },
  "onto the course": { stage: 100, tile: ICEBERG, suit: true, move: [2633, 10403, 0], start: object(21169, 2633, 10404, 0), ticks: 3 },
  "off the course": { stage: 100, tile: ICEBERG, suit: true, move: [2643, 4033, 1], start: object(21170, 2643, 4032, 1), ticks: 3 },
  "the breach": { stage: 110, tile: ICEBERG, move: [2638, 4010, 1], start: object(21158, 2638, 4011, 1), ticks: 15 },
  "the blast door": { stage: 120, tile: ICEBERG, suit: true, move: [2655, 10408, 0], attributes: { "cold-war:kgp": 2 }, start: object(21055, 2655, 10407, 0), ticks: 7 },
  "the pen door": { stage: 130, tile: [2640, 10424, 0], start: object(21167, 2639, 10424, 0), ticks: 3 },
  "the chasm": { stage: 130, tile: [2656, 10423, 0], start: object(21035, 2657, 10423, 0), ticks: 3 },
  "the boat": { stage: 25, tile: ICEBERG, start: object(21175, 2654, 3985, 1), ticks: 11 },
  "Larry's teleport": { stage: 5, tile: ZOO, carry: [[8778, 10], [1539, 10], [2347, 1]], ticks: 3, start: async (f) => {
    await h.talk(f, h.spawn(f, 827, [2596, 3266, 0]));
    for (let i = 0; i < 12 && !blocked(f); i++) h.shown(f)?.who === "menu" ? await h.choose(f, h.shown(f).text.startsWith("Yes, I have") ? "Yes, I have all the materials." : "Yes") : await h.continueLine(f);
  } },
  "the first fade to Pax": { stage: 120, tile: ICEBERG, suit: true, move: [2671, 10418, 0], attributes: { "cold-war:kgp": 2 }, ticks: 3,
    start: (f) => f.player.moveTo(new h.core.Location(2673, 10418, 0)) },
  "the first fade to the plans": { stage: 130, tile: ICEBERG, ticks: 3, start: async (f) => {
    await h.talk(f, h.spawn(f, 829, [2667, 3985, 1]));
    for (let i = 0; i < 30 && !blocked(f); i++) await h.continueLine(f);
  } },
};
const suits = (f) => f.player.getInventory().getAmount(SUIT) + (worn(f) === SUIT ? 1 : 0);

/** A scene that has begun plays on to its end. */
async function playOut(f) {
  for (let i = 0; i < 80 && f.player.getPrivateArea(); i++) h.shown(f) ? await h.continueLine(f) : h.tick(f);
  h.ticks(f, 4);
}
function assertFree(f, label) {
  assert.equal(blocked(f), false, `${label}: free to walk`);
  assert.equal(f.player.getPacketSender().getSubInterfaceAt(ATMOSPHERE) ?? null, null, `${label}: nothing over the screen`);
  assert.equal(f.player.heldPose ?? null, null, `${label}: on their feet`);
  assert.equal(f.player.getPrivateArea() === null, true, `${label}: on the real map`);
}

for (const [name, how] of Object.entries(STEPS)) {
  test(`${name}: taken away on any of its ticks, the player is let go where they are`, async () => {
    for (const [way, leave] of Object.entries(AWAY)) for (let tick = 0; tick < how.ticks; tick++) await each(async (t) => {
      const label = `${way}, ${tick} ticks in`;
      const f = await ready(t, how);
      readyToTeleport(f);
      f.player.setAttribute("account:onboarded", true);
      await how.start(f);
      h.ticks(f, tick);
      const was = progress(f)[0];
      await leave(f);
      h.ticks(f, SETTLE);
      if (way !== "a move" && way !== "a death") await playOut(f);
      const { player } = f, at = player.getLocation();
      if (way === "a move" || way === "a death") {
        assert.ok(Math.abs(at.getX() - 3222) < 12 && Math.abs(at.getY() - 3218) < 12, `${label}: in Lumbridge, not carried on (${at.getX()},${at.getY()})`);
        if (how.ticks > 0) assert.equal(progress(f)[0], was, `${label}: no stage`);
      }
      assertFree(f, label);
    });
  });

  test(`${name}: clicks, boxes and windows on its ticks leave it to run and stay up`, async () => {
    const cases = [...Object.entries(CLICKS), ["a forced move", force], ...Object.entries(OTHER_BOXES), ...Object.entries(WINDOWS).map(([what, [open]]) => [what, open])];
    for (const [what, act] of cases) for (const tick of [0, 1, how.ticks - 1]) await each(async (t) => {
      const label = `${what}, ${tick} ticks in`;
      const f = await ready(t, how);
      await how.start(f);
      h.ticks(f, tick);
      const had = suits(f);
      await act(f);
      h.ticks(f, SETTLE + 20);
      await playOut(f);
      assertFree(f, label);
      if (name !== "the first fade to Pax") assert.equal(suits(f), had, `${label}: one suit`);
    });
  });

  test(`${name}: a logout on any of its ticks saves a player who can play on`, async () => {
    for (let tick = 0; tick < how.ticks; tick++) await each(async (t) => {
      const f = await ready(t, how);
      await how.start(f);
      h.ticks(f, tick);
      const had = suits(f);
      const back = reload(t, save(f));
      assert.equal(f.player.getPrivateArea() === null, true);
      if (name !== "the first fade to Pax") assert.equal(suits(back), had, `${tick} ticks in: one suit`);
      const at = back.player.getLocation();
      assert.ok(at.getX() < 6400, `${tick} ticks in: a real tile`);
    });
  });
}

const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");
let codec;
require("../plugins/persistence/JsonPlayerPersistence.plugin").register({
  getSkillManager: () => require("../dist/game/content/skill/SkillManager").SkillManager,
  setPlayerPersistence: (backend) => { codec = backend; }, log() {},
});

function save(f) {
  logout(f);
  h.core.World.getPlayers().remove(f.player);
  return JSON.stringify(PlayerSave.fromPlayer(f.player), codec.replacer.bind(codec));
}

function reload(t, data, settle = 3) {
  const g = h.actor(t, { at: ZOO });
  codec.hydratePlayerSave(JSON.parse(data, codec.reviver.bind(codec))).applyToPlayer(g.player);
  h.PM.emitPlayerLogin({ player: g.player, username: g.player.getUsername(), isNewAccount: false });
  h.ticks(g, settle);
  assertFree(g, "after login");
  return g;
}

// Optional two-pass compatibility run. Write with the base quest installed, read with the candidate installed.
const { COLD_WAR_WRITE, COLD_WAR_READ } = process.env;
const fs = require("node:fs");
const saves = COLD_WAR_READ ? JSON.parse(fs.readFileSync(COLD_WAR_READ, "utf8")) : [];
for (let stage = 0; stage <= 135; stage += 5) {
  test(`save compatibility at stage ${stage}`, async (t) => {
    const talk = PLAYED[MIDWAY[stage]];
    if (!COLD_WAR_READ) {
      const f = await ready(t, { stage, tile: ZOO, carry: talk ? [[SUIT, 1]] : [] });
      saves[stage / 5] = save(f);
    }
    if (COLD_WAR_WRITE) {
      if (stage === 135) fs.writeFileSync(COLD_WAR_WRITE, JSON.stringify(saves), { flag: "wx" });
      return;
    }
    const g = reload(t, saves[stage / 5]);
    assert.equal(h.stage(g), stage);
    if (talk) {
      g.player.moveTo(new h.core.Location(...talk.tile));
      h.ticks(g, 2);
      g.dress = talk.tile;
      await dress(g);
      if (talk.move) {
        g.player.moveTo(new h.core.Location(...talk.move));
        h.ticks(g, 2);
      }
      await play(g, talk.start, talk.picks);
      assert.equal(h.stage(g), stage + 5);
    }
    g.player.moveTo(new h.core.Location(2660, 3989, 1));
    h.ticks(g, 2);
    // Stage 125 redirects an iceberg arrival to the pen.
    const y = g.player.getLocation().getY();
    await CLICKS["a one-tile walk"](g);
    h.ticks(g, 3);
    assert.equal(g.player.getLocation().getY(), y + 1, `stage ${stage}`);
  });
}

for (const [route, tile, id, x, y, duration, dest] of [
  ["return", [2659, 3988, 1], 21175, 2654, 3985, 11, 2706],
  ["outward", [2707, 3734, 0], 21176, 2708, 3732, 10, 2660],
]) {
  async function board(t, tick) {
    const f = await ready(t, { stage: 25, tile });
    await h.dispatch(f, { type: "object_option", id, x, y, clickType: 1 });
    for (let n = 0; n < 8 && !blocked(f); n++) h.tick(f);
    assert.ok(blocked(f));
    h.ticks(f, tick);
    return f;
  }

  const destination = dest === 2660 ? [2660, 3989, 1] : [2706, 3735, 0];
  const position = ({ player }) => {
    const at = player.getLocation();
    return [at.getX(), at.getY(), at.getZ()];
  };

  for (const type of ["ANCIENT", "LUNAR", "ARCEUUS", "LEVER", "LADDER_UP", "PURO_PURO", "obstacle"]) {
    test(`${route} boat respects the newer ${type} hold`, async (t) => {
      const { TeleportHandler } = require("../dist/game/model/teleportation/TeleportHandler");
      const { TeleportType } = require("../dist/game/model/teleportation/TeleportType");
      const runner = require("../plugins/skills/agility/ObstacleRunner.Agility");
      const f = await board(t, 2), { player } = f;
      const target = new h.core.Location(3222, 3218, 0);
      const obstacle = type === "obstacle", queue = player.getMovementQueue();
      const active = () => obstacle ? runner.isBusy(player) : player.isTeleportingReturn();
      const state = () => [active(), blocked(f), player.isUntargetable(), queue.getBlockMovementGeneration()];
      let beforeArrival;
      if (obstacle) {
        player.moveTo(target);
        runner.run({ player }, [{ wait: 30 }]);
      } else {
        // A ladder arrives on the first tick. Sample after the boat task but before the teleport releases.
        const move = player.moveTo.bind(player);
        t.mock.method(player, "moveTo", (tile, ...args) => {
          if (tile.equals(target)) beforeArrival = state();
          return move(tile, ...args);
        });
        TeleportHandler.teleport(player, target, TeleportType[type], false);
      }
      const held = state();
      assert.deepEqual(held.slice(0, 3), [true, true, !obstacle]);
      h.tick(f);
      assert.deepEqual(beforeArrival ?? state(), held);
      h.ticks(f, 40);
      assert.deepEqual(state().slice(0, 3), [false, false, false]);
      assert.deepEqual(position(f), [3222, 3218, 0]);
    });
  }

  test(`${route} boat preserves an unwatched player's logical window through landing`, async (t) => {
    const f = await board(t, 1), { player } = f;
    player.setPlayerBot(true);
    assert.ok(player.isUnwatchedBot());
    player.getPacketSender().sendInterface(392);
    for (let tick = 1; tick <= duration + 2; tick++) {
      assert.equal(player.getInterfaceId(), 392);
      assert.equal(player.getPacketSender().isSubInterfaceOpen(505), false);
      h.tick(f);
    }
    assert.deepEqual(position(f), destination);
  });

  for (const boundary of ["world removal", "shutdown hook", "refused stop"]) {
    test(`${route} boat settles once at ${boundary} and respects displacement`, async () => {
      for (const tick of [2, duration - 1]) for (const displaced of [false, true]) await each(async (t) => {
        const f = await board(t, tick), { player } = f;
        assert.equal(position(f)[0] === dest, tick === duration - 1);
        const expected = displaced ? [3222, 3218, 0] : destination;
        if (displaced) player.moveTo(new h.core.Location(...expected));
        const serial = player.getTeleportSerial();
        if (boundary === "world removal") {
          const { World } = h.core;
          player.setDisconnectSource("logout");
          World.getRemovePlayerQueue().push(player);
          for (let i = 0; player.isRegistered() && i < 20; i++) World.process();
          assert.equal(player.isRegistered(), false);
        } else if (boundary === "refused stop") await stopCalledOff();
        else h.PM.emitServerShutdown({});
        assert.deepEqual(position(f), expected);
        assert.equal(player.getTeleportSerial(), serial + Number(!displaced && tick === 2));
        const snapshot = JSON.stringify(PlayerSave.fromPlayer(player), codec.replacer.bind(codec));
        const back = reload(t, snapshot);
        assert.deepEqual(position(back), expected);
        assert.equal(h.stage(back), 25);
        if (boundary !== "world removal") {
          const settled = player.getTeleportSerial();
          h.ticks(f, duration + 4);
          assert.equal(player.getTeleportSerial(), settled);
          assert.deepEqual(position(f), expected);
          assertFree(f, boundary);
        }
      });
    });
  }

  test(`${route} boat preserves replacement windows until movement closes a creation menu`, async () => {
    for (const [name, [open, up]] of Object.entries(WINDOWS)) for (const tick of [0, 1, 2, duration - 1]) await each(async (t) => {
      const f = await board(t, tick);
      const beforeLanding = f.player.getLocation().getX() !== dest;
      open(f);
      for (let n = 0; n < duration + 4; n++) {
        const landed = f.player.getLocation().getX() === dest;
        if (name === "a creation menu" && beforeLanding && landed) {
          assert.equal(f.player.getCreationMenu(), null);
          assert.equal(f.player.getPacketSender().isSubInterfaceOpen(270), false);
        } else assert.ok(up(f), `${name} opened at ${tick}, checked after ${n}`);
        h.tick(f);
      }
      assertFree(f, name);
      assert.equal(f.player.getLocation().getX(), dest);
      assert.equal(f.player.getPacketSender().isSubInterfaceOpen(505), false);
    });
  });

  test(`${route} boat: logout and a cancelled shutdown at every tick`, async () => {
    for (let tick = 0; tick < duration; tick++) await each(async (t) => {
      const f = await board(t, tick);
      const back = reload(t, save(f));
      assert.deepEqual(position(back), destination);
      assert.equal(h.stage(back), 25);
      assert.equal(back.player.getPacketSender().isSubInterfaceOpen(505), false);
      const g = await board(t, tick);
      h.PM.emitServerShutdown({});
      assert.deepEqual(position(g), destination);
      h.ticks(g, duration + 5);
      assertFree(g, route);
      assert.equal(g.player.getPacketSender().isSubInterfaceOpen(505), false);
      assert.equal(g.player.getLocation().getX(), dest);
      await CLICKS["a one-tile walk"](g);
      h.ticks(g, 3);
      assert.equal(blocked(g), false);
    });
  });
}

test("the last swimmer leaves on either tick of a jump, and the next swimmer gets a fresh cycle", async (t) => {
  const { Location, ForceMovement, ForceMovementTask, TaskManager } = h.core;
  const shore = await ready(t, { stage: 100, tile: [2630, 4057, 1] });
  const crusher = h.spawn(shore, 856, [2633, 4053, 0]);
  const row = () => crusher.getLocation().getY();
  t.mock.method(Math, "random", () => 0.9);
  const enter = async (scope) => {
    const f = await ready(scope, { stage: 100, tile: ICEBERG, suit: true, move: [2637, 4055, 1] });
    await h.dispatch(f, { type: "move", worldX: 2637, worldY: 4054, modifierFlags: 0, run: false });
    for (let i = 0; i < 6 && f.player.getLocation().getZ() !== 0; i++) h.tick(f);
    assert.equal(f.player.getLocation().getZ(), 0);
    return f;
  };
  const sample = (f) => Array.from({ length: 6 }, () => { h.tick(f); return row(); });

  await t.test("an in-pool login joins another swimmer without resetting the jump", async (scope) => {
    const waiting = await enter(scope);
    const f = await enter(scope);
    for (let i = 0; i < 4 && row() !== 4053; i++) h.tick(f);
    for (let i = 0; i < 4 && row() === 4053; i++) h.tick(f);
    assert.equal(row(), 4054);
    const back = reload(scope, save(f), 0);
    const rows = sample(waiting);
    assert.deepEqual(rows, [4054, 4053, 4053, 4054, 4054, 4053]);
    assert.deepEqual(back.player.getRenderAnimations(), waiting.player.getRenderAnimations());
    assert.equal(back.player.getRenderAnimations()[0], 5688);
  });
  h.ticks(shore, 4);

  const exits = {
    ...AWAY,
    logout: (f) => save(f),
    walk: (f) => f.connection.dispatch([{ type: "move", worldX: 2629, worldY: 4057, modifierFlags: 0, run: false }]),
    forced: (f) => {
      TaskManager.submit(new ForceMovementTask(f.player, 1, new ForceMovement(f.player.getLocation().clone(), new Location(0, 4, 0), 0, 30, 2, -1)));
    },
    shutdown: () => h.PM.emitServerShutdown({}),
  };
  for (const [way, leave] of Object.entries(exits)) for (const tick of [0, 1]) await each(async (scope) => {
    const label = `${way} +${tick}`;
    assert.equal(row(), 4053, label);
    const f = await enter(scope);
    readyToTeleport(f);
    f.player.setAttribute("account:onboarded", true);
    for (let i = 0; i < 6 && row() === 4053; i++) h.tick(f);
    assert.equal(row(), 4054, label);
    h.ticks(f, tick);
    const xp = f.player.getSkillManager().getExperience(h.core.Skill.AGILITY);
    const data = await leave(f);
    for (let i = tick; i < 2; i++) {
      assert.equal(row(), 4054, label);
      h.tick(way === "logout" ? shore : f);
    }
    assert.equal(row(), 4053, label);
    if (way === "shutdown") {
      h.ticks(f, 2);
      assert.equal(row(), 4054, label);
      await exits.walk(f);
    }
    h.ticks(way === "logout" ? shore : f, 24);
    if (way === "walk" || way === "shutdown") {
      assert.equal(f.player.getAttribute("cold-war:penguin-lap-state"), 1, label);
    }
    if (way !== "logout") {
      const at = f.player.getLocation();
      assert.ok(at.getZ() !== 0 || at.getY() > 4058 || at.getY() < 4052, label);
    }
    assert.equal(row(), 4053, label);
    if (way === "logout") {
      const back = reload(scope, data, 0);
      assert.deepEqual(sample(back), [4054, 4054, 4053, 4053, 4054, 4054], label);
      assert.deepEqual(back.player.getRenderAnimations(), [5688, 5689, 5689, 5689, 5689, 5689, 5689]);
      assert.equal(h.stage(back), 100);
      assert.equal(back.player.getPacketSender().getVarbit(3305), 0);
      assert.equal(back.player.getSkillManager().getExperience(h.core.Skill.AGILITY), xp);
      await exits.walk(back);
      h.ticks(back, 14);
      assert.equal(back.player.getLocation().getZ(), 1);
      assert.equal(back.player.getRenderAnimations(), null);
      assert.equal(back.player.getAttribute("cold-war:penguin-lap-state"), 1);
    }
  });
});

test("a full pack at 40 defers the report and flight credit until a retry with room", async (t) => {
  const talk = PLAYED["the zoo greeting"];
  const f = await ready(t, { ...talk, stage: 40 });
  const pack = f.player.getInventory();
  const slots = pack.getFreeSlots();
  for (let i = 0; i < slots; i++) pack.adds(2347, 1);
  assert.equal(pack.getFreeSlots(), 0);
  await play(f, talk.start);
  assert.equal(h.stage(f), 40);
  assert.equal(progress(f)[5], 0);
  assert.equal(pack.getAmount(10597), 0);
  const slot = pack.getItems().findIndex((item) => item?.getId() === 2347);
  await h.dispatch(f, { type: "inventory_action", itemId: 2347, slot, widgetId: 3214, option: "Drop" });
  assert.equal(pack.getFreeSlots(), 1);
  await play(f, talk.start);
  assert.equal(pack.getAmount(10597), 1);
  assert.equal(h.stage(f), 45);
  assert.equal(progress(f)[5], 3);
});

test("the zoo penguin replaces one lost report through stage 90 only", async () => {
  for (let stage = 45; stage <= 95; stage += 5) await each(async (t) => {
    const talk = PLAYED["the zoo greeting"];
    const f = await ready(t, { ...talk, stage });
    for (let i = 0; i < 2; i++) {
      await play(f, talk.start);
      await CLICKS.Escape(f);
      h.ticks(f, 2);
      assert.equal(h.stage(f), stage);
      assert.equal(f.player.getInventory().getAmount(10597), stage < 95 ? 1 : 0, `stage ${stage}`);
    }
  });
});
