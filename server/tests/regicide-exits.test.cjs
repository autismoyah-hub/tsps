// Run after `yarn build`: node --test tests/regicide-exits.test.cjs
// Every timed scene, box and window of Regicide outside its talks (regicide-stale-talks has those), left by every way out while
// it runs. Whatever the player does, nothing of the scene holds them after it, what they opened stays, and it either ends as it
// should or gives nothing. Ours: no public recording leaves one part-way. Real packets, plugins, cache and map.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const h = require("./quest-capture-harness.cjs");
const { setup, AT, NPC, ITEM, GIVEN_RABBIT, DOWN_WELL, DEATH, ATMOSPHERE, actor, sender, slot, count, said, bits, tile, mine, login, logout, until, click, useOnLoc,
  LEAVE, STAY, COVER, forced, free } = require("./helpers/regicide-exits.cjs");

before(setup);
after(() => h.teardown());

/**
 * The scenes. `start` ends in the tick the scene is running; `done(f)` is whether it has given what it gives, `ticks` how long
 * that may take. `stays`: what a death or a teleport cannot undo any more. `ownChat`: it opens a chatbox itself when done.
 */
const SCENES = {
  "the furnace": { ticks: 6, done: (f) => said(f, "You retrieve a block of quicklime.") === 1, start: async (t) => {
    const f = actor(t, "furnace", { items: [ITEM.LIMESTONE] });
    await useOnLoc(f, ITEM.LIMESTONE, [24009, 2976, 3368]);
    until(f, () => said(f, "You put the limestone"));
    return f;
  } },
  "grinding": { ticks: 10, done: (f) => said(f, "You grind the sulphur") === 3, start: async (t) => {
    const f = actor(t, "swamp", { items: [ITEM.PESTLE, ITEM.SULPHUR, ITEM.SULPHUR, ITEM.SULPHUR] });
    await h.dispatch(f, { type: "inventory_use_on", slot: 0, itemId: ITEM.PESTLE, target: { kind: "inventory", slot: 1 } });
    until(f, () => said(f, "You grind the sulphur"));
    return f;
  } },
  "the rabbit's fade": { ticks: 8, stays: true, done: (f) => count(f, ITEM.RABBIT) === 0 && (bits(f) & GIVEN_RABBIT) !== 0, start: async (t) => {
    const f = actor(t, "catapult", { items: [ITEM.RABBIT] });
    const guard = h.spawn(f, NPC.LAZY_GUARD, [2182, 3188, 0]);
    await h.dispatch(f, { type: "inventory_use_on", slot: slot(f, ITEM.RABBIT), itemId: ITEM.RABBIT, target: { kind: "npc", id: guard.getIndex() } });
    until(f, () => h.shown(f));
    await h.continueLine(f);
    await h.continueLine(f);
    assert.equal(sender(f).getSubInterfaceAt(ATMOSPHERE)?.groupId, 174);
    return f;
  } },
  "the forest guard's coming": { ticks: 10, done: (f) => mine(f, NPC.FOREST_GUARD).length === 1, start: async (t) => {
    const f = actor(t, "forest", { stage: 8 });
    await click(f, [3937, 2232, 3148]);
    until(f, () => tile(f)[0] < 2232);
    return f;
  } },
  "Idris walking up": { ticks: 6, chat: true, done: (f) => f.said.some(({ text }) => text.startsWith("Halt human!")), start: async (t) => {
    const f = actor(t, "cave", { stage: 2, bits: DOWN_WELL });
    login(f);
    until(f, () => mine(f, NPC.IDRIS).length, 45);
    return f;
  } },
  "Idris's death": { ticks: 10, chat: true, done: (f) => f.said.some(({ text }) => text.startsWith("Are you the human")), start: async (t) => {
    const f = actor(t, "cave", { stage: 2, bits: DOWN_WELL });
    login(f);
    until(f, () => h.shown(f), 45);
    await h.continueLine(f);
    await h.continueLine(f);
    assert.equal(mine(f, NPC.MORVRAN).length, 1);
    return f;
  } },
  "Arianwyn walking up": { ticks: 8, chat: true, done: (f) => f.said.some(({ text }) => text.startsWith("Are you the human")), start: async (t) => {
    const f = actor(t, "road", { stage: 13, items: [ITEM.IORWERTHS_MESSAGE] });
    h.tick(f);
    await f.connection.dispatch([{ type: "move", worldX: 2575, worldY: 3297, modifierFlags: 0, run: false }]);
    until(f, () => mine(f, NPC.ARIANWYN).length);
    return f;
  } },
  "the catapult being wound": { ticks: 60, done: (f) => h.stage(f) === 12, start: (t) => shot(t, atOnce) },
  "the catapult loaded": { ticks: 60, done: (f) => h.stage(f) === 12, start: (t) => shot(t, (f) => count(f, ITEM.FUSED) === 0) },
  "the barrel in the air": { ticks: 40, stays: true, done: (f) => h.stage(f) === 12, start: (t) => shot(t, (f) => f.calls.some(({ name, args }) => name === "sendSoundEffect" && args[0] === 1343)) },
  "the tent on fire": { ticks: 20, stays: true, done: (f) => h.stage(f) === 12, start: (t) => shot(t, (f) => tile(f)[1] === 4550) },
  "a jump over the leaves": { ticks: 8, done: (f) => said(f, "You safely jump across.") === 1, start: (t) => obstacle(t, "leaves", [3923, 2268, 3204], 0) },
  "a fall into the pit": { ticks: 8, done: (f) => said(f, "You fall through") === 1, start: (t) => obstacle(t, "leaves", [3923, 2268, 3204], 0.999) },
  "the climb out": { ticks: 5, done: (f) => said(f, "You climb out of the pit.") === 1, start: (t) => obstacle(t, "pit", [3927, 2314, 9657], 0) },
  "the sticks passed": { ticks: 10, done: (f) => said(f, "You manage to skillfully pass") === 1, start: (t) => obstacle(t, "sticks", [3922, 2235, 3181], 0) },
  "the sticks sprung": { ticks: 10, done: (f) => said(f, "You set off the trap") === 1, start: (t) => obstacle(t, "sticks", [3922, 2235, 3181], 0.999) },
  "the trip wire": { ticks: 12, done: (f) => said(f, "You successfully step over") === 1, start: (t) => obstacle(t, "wire", [3921, 2220, 3153], 0) },
  "the trip wire snagged": { ticks: 14, done: (f) => said(f, "You snag the trip wire") === 1, start: (t) => obstacle(t, "wire", [3921, 2220, 3153], 0.999) },
  "the log": { ticks: 14, done: (f) => tile(f)[0] <= 2196, start: (t) => obstacle(t, "log", [3931, 2201, 3237], 0) },
};
const atOnce = () => false;
async function shot(t, reached) {
  const f = actor(t, "catapult", { bits: GIVEN_RABBIT, items: [ITEM.FUSED, ITEM.TINDERBOX] });
  await useOnLoc(f, ITEM.FUSED, [3978, 2184, 3183]);
  h.ticks(f, 2);
  for (let i = 0; i < 60 && !reached(f) && reached !== atOnce; i++) h.tick(f);
  return f;
}
async function obstacle(t, where, loc, roll) {
  const f = actor(t, where, { stage: 9 });
  f.roll = roll;
  const random = Math.random;
  Math.random = () => roll;
  t.after(() => { Math.random = random; });
  await click(f, loc);
  until(f, () => f.player.getMovementQueue().isMovementBlocked() || said(f, "You set off") || said(f, "You climb"), 12);
  return f;
}
// The four trips: the box with a continue comes on arrival, and only with nothing else open.
const TRIPS = { "down the well": ["up", [4004, 2008, 4711]], "up the other well": ["down", [4005, 2341, 9622]], "into the cave": ["cave", [4006, 2313, 3215]], "out of the cave": ["inCave", [4007, 2312, 9623]] };
for (const [name, [where, loc]] of Object.entries(TRIPS)) {
  test(`${name}: a called-off shutdown lands and releases the player after Continue`, async (t) => {
    for (let tick = 0; tick <= 6; tick++) {
      const f = actor(t, where, { stage: 15 }), from = tile(f);
      await click(f, loc);
      h.ticks(f, tick);
      h.PM.emitServerShutdown({ timestamp: Date.now() });
      h.ticks(f, 8);
      assert.notDeepEqual(tile(f), from);
      assert.ok(h.shown(f));
      assert.equal(sender(f).getVarbit(12393), 1);
      await h.continueLine(f);
      free(f, String(tick));
    }
  });

  test(`${name}: an existing busy holder keeps its flag`, async (t) => {
    const f = actor(t, where, { stage: 15 });
    sender(f).sendVarbit(12393, 1);
    await click(f, loc);
    until(f, () => h.shown(f));
    await h.continueLine(f);
    h.ticks(f, 2);
    assert.equal(sender(f).getVarbit(12393), 1);
  });

  test(`${name}: a newer overlay survives arrival and Continue`, async (t) => {
    for (const group of [174, 303, 634]) {
      const f = actor(t, where, { stage: 15 });
      await click(f, loc);
      until(f, () => sender(f).getChatboxGroupId() >= 0);
      const other = sender(f).mountSubInterface(ATMOSPHERE, group, 1);
      h.ticks(f, 8);
      await h.continueLine(f);
      assert.equal(sender(f).getSubInterfaceAt(ATMOSPHERE), other);
      assert.equal(sender(f).getVarbit(12393), 0);
    }
  });

  test(`${name}: the player arrives, movement cancels pending choices and other windows stay open`, async (t) => {
    for (const [how, act] of Object.entries({ ...STAY, "a teleport spell": LEAVE["a teleport spell"], "a teleport tablet": LEAVE["a teleport tablet"], "a forced move": forced, ...COVER })) {
      for (const wait of [0, 2]) {
        const f = actor(t, where, { stage: 15 }), [does, up] = [act].flat(), what = `${how} after ${wait}`, from = tile(f);
        await click(f, loc);
        until(f, () => sender(f).getChatboxGroupId() >= 0);
        h.ticks(f, wait);
        await does(f);
        const menu = sender(f).getSubInterfaceAt((162 << 16) | 568);
        if (how === "a make menu") assert.ok(up(f));
        h.ticks(f, 12);
        const there = tile(f);
        assert.ok(Math.abs(there[1] - from[1]) > 1000 || Math.abs(there[0] - from[0]) > 100, `${what}: arrives`);
        if (how === "a make menu" && wait === 0) {
          assert.equal(f.player.getCreationMenu(), null, what);
          assert.equal(sender(f).isSubInterfaceOpen(270), false, what);
          assert.ok(h.shown(f), what);
          await h.continueLine(f);
        } else if (up) {
          if (how === "a make menu") assert.equal(sender(f).getSubInterfaceAt((162 << 16) | 568), menu);
          assert.ok(up(f), `${what}: still open`);
          // The bank keeps busy on itself while it is open.
          if (how === "the bank") assert.equal(sender(f).getVarbit(12393), 1, what);
          else free(f, what);
          sender(f).sendInterfaceRemoval();
        } else if (h.shown(f)) await h.continueLine(f);
        h.ticks(f, 3);
        assert.equal(sender(f).getChatboxGroupId(), -1, `${what}: no box left`);
        free(f, what);
      }
    }
  });
}

for (const [name, scene] of Object.entries(SCENES)) {
  test(`${name}: taken from it, the player gets nothing more of it and is free`, async (t) => {
    for (const [how, leave] of Object.entries(LEAVE)) {
      const f = await scene.start(t), had = scene.done(f), grounds = said(f, "You grind");
      await leave(f);
      h.ticks(f, scene.ticks + 10);
      // A scene that holds the player's feet and hands may refuse the cast and go on to its end.
      const refused = how.startsWith("a teleport") && tile(f)[1] !== 3424 && Math.abs(tile(f)[0] - 3213) > 8;
      assert.equal(scene.done(f), refused || scene.stays || had, `${how}: ${refused ? "refused, so it goes on" : "nothing more"}`);
      if (!refused) assert.equal(said(f, "You grind"), grounds, how);
      if (!(refused && scene.chat)) {
        // Death has a first talk of their own (9855) with whoever respawns.
        if (h.shown(f)?.npcId === DEATH) continue;
        assert.equal(h.shown(f), null, `${how}: no box`);
        free(f, how);
      }
      if (how === "moved far") assert.deepEqual(tile(f), AT.varrock, "not pulled back");
    }
  });

  test(`${name}: what the player does or opens meanwhile leaves it to end as it should`, async (t) => {
    for (const [how, act] of Object.entries({ ...STAY, ...COVER })) {
      const f = await scene.start(t), [does, up] = [act].flat();
      await does(f);
      const serial = f.player.getTeleportSerial();
      if (how === "a make menu") assert.ok(up(f));
      h.ticks(f, scene.ticks);
      if (how === "a make menu" && serial !== f.player.getTeleportSerial()) {
        // Mobile.moveTo closes unanswered questions, including make-X.
        assert.equal(f.player.getCreationMenu(), null);
        assert.equal(sender(f).isSubInterfaceOpen(270), false);
      } else if (up) {
        assert.ok(up(f), `${how}: still open`);
        // The line that ends a scene waits for what they opened, and comes once that is closed.
        if (scene.chat) assert.ok(!scene.done(f), `${how}: nothing is said over it`);
        sender(f).sendInterfaceRemoval();
        h.ticks(f, 2);
      }
      assert.ok(scene.done(f), `${how}: it is done`);
      if (scene.chat) { if (h.shown(f)) await f.connection.dispatch([{ type: "interface_close" }]); h.ticks(f, 3); }
      free(f, how);
    }
  });

  test(`${name}: a forced move or a logout part-way strands nobody`, async (t) => {
    const f = await scene.start(t);
    await forced(f);
    h.ticks(f, scene.ticks + 6);
    if (scene.chat && h.shown(f)) { await f.connection.dispatch([{ type: "interface_close" }]); h.ticks(f, 3); }
    free(f, "forced");
    const out = await scene.start(t);
    logout(out);
    assert.equal(out.player.getMovementQueue().isMovementBlocked(), false, "logout");
    assert.equal(mine(out, NPC.IDRIS, NPC.MORVRAN, NPC.ESSYLLT, NPC.ARIANWYN, NPC.FOREST_GUARD).length, 0, "nobody is left behind");
    assert.notEqual(tile(out)[1], 4550, "not left at the tent");
  });
}

test("the bribe leaves a new fade or HUD and the bank's busy flag alone", async (t) => {
  for (const group of [174, 303]) {
    const f = await SCENES["the rabbit's fade"].start(t);
    f.player.getBank(0).open();
    const other = sender(f).mountSubInterface(ATMOSPHERE, group, 1);
    h.ticks(f, 8);
    assert.equal(sender(f).getSubInterfaceAt(ATMOSPHERE), other);
    assert.equal(sender(f).getVarbit(12393), 1);
    sender(f).sendInterfaceRemoval();
    assert.equal(sender(f).getVarbit(12393), 0);
  }
});

const ObstacleRunner = require("../plugins/skills/agility/ObstacleRunner.Agility");
const BUSY_WRITES = {
  direct: (out) => out.sendVarbit(12393, 1),
  packed: (out) => out.sendConfig(3077, out.getVarp(3077)),
  clear: (out) => out.sendVarbit(12393, 0),
};

async function hotFurnace(t) {
  const f = await SCENES["the furnace"].start(t);
  h.tick(f);
  assert.equal(sender(f).getVarbit(12393), 1);
  return f;
}

test("overlapping Regicide holds share one write until their last release", (t) => {
  const f = actor(t, "cave"), out = sender(f);
  const { createCommon } = require("../plugins/quests/regicide/Common.Regicide");
  const common = createCommon({ core: h.core, onCustomEvent() {} });
  const first = common.holdBusy(f.player, () => true);
  const generation = out.getBusyWrites();
  const last = common.holdBusy(f.player, () => true);
  first();
  assert.equal(out.getBusyWrites(), generation);
  assert.equal(out.getVarbit(12393), 1);
  last();
  assert.equal(out.getBusyWrites(), generation + 1);
  assert.equal(out.getVarbit(12393), 0);
});

for (const [kind, write] of Object.entries(BUSY_WRITES)) {
  for (const name of [...Object.keys(TRIPS), "the furnace"]) {
    test(`${name}: a later ${kind} busy write survives release`, async (t) => {
      const trip = TRIPS[name];
      const f = trip ? actor(t, trip[0], { stage: 15 }) : await hotFurnace(t);
      const out = sender(f);
      if (trip) {
        await click(f, trip[1]);
        until(f, () => out.getVarbit(12393) === 1);
      }
      write(out);
      const generation = out.getBusyWrites();
      if (trip) {
        until(f, () => h.shown(f));
        await h.continueLine(f);
      }
      h.ticks(f, 14);
      assert.equal(out.getBusyWrites(), generation);
      assert.equal(out.getVarbit(12393), kind === "clear" ? 0 : 1);
    });
  }
  test(`overlapping holds never reclaim a ${kind} busy write`, (t) => {
    const f = actor(t, "cave"), out = sender(f);
    const { createCommon } = require("../plugins/quests/regicide/Common.Regicide");
    const common = createCommon({ core: h.core, onCustomEvent() {} });
    const release = common.holdBusy(f.player, () => true);
    write(out);
    const generation = out.getBusyWrites();
    const last = common.holdBusy(f.player, () => true);
    release();
    last();
    assert.equal(out.getBusyWrites(), generation);
  });
}

for (const type of ["ANCIENT", "LUNAR", "ARCEUUS", "LEVER", "LADDER_UP", "PURO_PURO", "obstacle"]) {
  test(`furnace releases busy independently of the ${type} movement lock`, async (t) => {
    const f = await hotFurnace(t), player = f.player, queue = player.getMovementQueue();
    if (type === "obstacle") ObstacleRunner.run({ player }, [{ wait: 6 }], { busyVarbit: false });
    else h.core.TeleportHandler.teleport(player, new h.core.Location(...AT.varrock), h.core.TeleportType[type], false);
    assert.ok(queue.isMovementBlocked());
    h.tick(f);
    if (type !== "obstacle" && queue.isMovementBlocked()) assert.equal(sender(f).getVarbit(12393), 0);
    h.tick(f);
    if (type === "obstacle") assert.ok(queue.isMovementBlocked());
    assert.equal(sender(f).getVarbit(12393), 0);
    h.ticks(f, 12);
    assert.equal(queue.isMovementBlocked(), false);
    assert.equal(sender(f).getVarbit(12393), 0);
    if (type !== "obstacle") assert.deepEqual(tile(f), AT.varrock);
  });
}

for (const name of ["down the well", "up the other well"]) {
  const [where, loc] = TRIPS[name];
  for (const kind of ["existing", "direct", "packed"]) {
    for (const cancel of [false, true]) {
      test(`${name}: ${kind} minimap hide survives ${cancel ? "cancellation" : "arrival"}`, async (t) => {
        const f = actor(t, where, { stage: 15 }), out = sender(f);
        if (kind === "existing") out.sendVarbit(6719, 2);
        const before = out.getMinimapStateWrites();
        await click(f, loc);
        until(f, () => out.getChatboxGroupId() >= 0);
        assert.equal(out.getMinimapStateWrites(), before + (kind === "existing" ? 0 : 1));
        if (kind === "direct") out.sendVarbit(6719, 2);
        if (kind === "packed") out.sendConfig(1021, out.getVarp(1021));
        const generation = out.getMinimapStateWrites();
        if (cancel) f.player.moveTo(new h.core.Location(...AT.varrock));
        h.ticks(f, 8);
        if (cancel) assert.deepEqual(tile(f), AT.varrock);
        else await h.continueLine(f);
        assert.equal(out.getVarbit(6719), 2);
        assert.equal(out.getMinimapStateWrites(), generation);
      });
    }
  }
}

for (const name of ["the furnace", "grinding"]) {
  test(`${name}: running out of reach ends work`, async (t) => {
    const f = await SCENES[name].start(t), [x, y] = tile(f), serial = f.player.getTeleportSerial();
    await STAY["the run orb"](f);
    await f.connection.dispatch([{ type: "move", worldX: x - 6, worldY: y + 2, modifierFlags: 0, run: true }]);
    h.ticks(f, 12);
    assert.equal(f.player.getTeleportSerial(), serial);
    assert.ok(Math.abs(tile(f)[0] - x) > 1 || Math.abs(tile(f)[1] - y) > 1);
    assert.equal(count(f, ITEM.QUICKLIME), 0);
    assert.equal(count(f, ITEM.SULPHUR_DUST), name === "grinding" ? 1 : 0);
    free(f, name);
  });
}

for (const how of ["return", "nearby teleport", "replacement", "new hold after landing"]) {
  test(`the forest guard retires on ${how} and a fresh crossing works`, async (t) => {
    const f = await SCENES["the forest guard's coming"].start(t);
    if (how === "replacement") ObstacleRunner.run({ player: f.player }, [{ wait: 6 }], { busyVarbit: false });
    else if (how === "new hold after landing") {
      const queue = f.player.getMovementQueue();
      until(f, () => !queue.isMovementBlocked());
      queue.setBlockMovement(true);
      queue.setBlockMovement(false);
    } else f.player.moveTo(new h.core.Location(...(how === "return" ? AT.forest : [2230, 3149, 0])));
    h.ticks(f, 10);
    assert.equal(mine(f, NPC.FOREST_GUARD).length, 0);
    assert.equal(bits(f) & 4, 0);
    f.player.moveTo(new h.core.Location(...AT.forest));
    h.tick(f);
    await click(f, [3937, 2232, 3148]);
    h.ticks(f, 10);
    assert.equal(mine(f, NPC.FOREST_GUARD).length, 1);
    assert.equal(bits(f) & 4, 4);
  });
}

test("Idris waits 33 ticks from landing after login inside the well", async (t) => {
  const f = actor(t, "inCave", { stage: 2, bits: DOWN_WELL });
  login(f);
  h.ticks(f, 5);
  await click(f, TRIPS["out of the cave"][1]);
  until(f, () => tile(f)[1] === 3216);
  const landing = f.tick;
  until(f, () => h.shown(f));
  await h.continueLine(f);
  until(f, () => mine(f, NPC.IDRIS).length, 60);
  assert.equal(f.tick - landing, 33);
});

test("login in the forest does not summon Idris", (t) => {
  const f = actor(t, "forest", { stage: 2, bits: DOWN_WELL });
  login(f);
  h.ticks(f, 38);
  assert.equal(mine(f, NPC.IDRIS).length, 0);
});

test("re-entering the exit replaces an earlier Idris wait", (t) => {
  const f = actor(t, "cave", { stage: 2, bits: DOWN_WELL });
  login(f);
  h.ticks(f, 5);
  f.player.moveTo(new h.core.Location(...AT.forest));
  h.ticks(f, 3);
  f.player.moveTo(new h.core.Location(...AT.cave));
  h.tick(f);
  h.ticks(f, 32);
  assert.equal(mine(f, NPC.IDRIS).length, 0);
  h.tick(f);
  assert.equal(mine(f, NPC.IDRIS).length, 1);
});
