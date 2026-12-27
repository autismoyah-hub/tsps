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
  test(`${name}: whatever is done or opened on the way, the player arrives, what they opened stays and nothing holds them`, async (t) => {
    for (const [how, act] of Object.entries({ ...STAY, "a teleport spell": LEAVE["a teleport spell"], "a teleport tablet": LEAVE["a teleport tablet"], "a forced move": forced, ...COVER })) {
      for (const wait of [0, 2]) {
        const f = actor(t, where, { stage: 15 }), [does, up] = [act].flat(), what = `${how} after ${wait}`, from = tile(f);
        await click(f, loc);
        until(f, () => sender(f).getChatboxGroupId() >= 0);
        h.ticks(f, wait);
        await does(f);
        h.ticks(f, 12);
        const there = tile(f);
        assert.ok(Math.abs(there[1] - from[1]) > 1000 || Math.abs(there[0] - from[0]) > 100, `${what}: arrives`);
        if (up) {
          assert.ok(up(f), `${what}: still open`);
          // The bank keeps busy on itself while it is open.
          if (how !== "the bank") free(f, what);
          sender(f).sendInterfaceRemoval();
        } else if (h.shown(f)) await h.continueLine(f);
        h.ticks(f, 3);
        assert.equal(sender(f).getChatboxGroupId(), -1, `${what}: no box left`);
        free(f, what);
      }
    }
  });
}
