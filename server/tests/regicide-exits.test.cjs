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
