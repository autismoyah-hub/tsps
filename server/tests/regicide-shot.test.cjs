// A loaded shot holds one bomb, independently of any other copies. Exercise each interrupt tick.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const h = require("./quest-capture-harness.cjs");
const { setup, AT, ITEM, GIVEN_RABBIT, count, useOnLoc, logout, move } = require("./helpers/regicide-exits.cjs");

before(setup);
after(() => h.teardown());

for (const copies of [1, 2, 3]) for (const exit of ["move", "death", "logout", "shutdown"]) {
  test(`${copies} fused bombs, ${exit} on each tick from winding through return`, async (t) => {
    const phases = new Set();
    for (let delay = 0; delay <= 55; delay++) {
      const f = h.actor(t, { stage: 11, at: [2184, 3188, 0], done: ["underground_pass"],
        items: [...Array(copies).fill(ITEM.FUSED), ITEM.TINDERBOX], attributes: { "quest.regicide.varp329": GIVEN_RABBIT } });
      await useOnLoc(f, ITEM.FUSED, [3978, 2184, 3183]);
      h.ticks(f, delay);
      const fired = f.calls.some(({ name, args }) => name === "sendSoundEffect" && args[0] === 1343);
      const done = h.stage(f) === 12;
      const loaded = count(f, ITEM.FUSED) === copies - 1;
      phases.add(done ? "returned" : fired ? "fired" : loaded ? "loaded" : "winding");
      if (exit === "move") move(f, AT.varrock);
      if (exit === "death") { f.player.setHitpoints(0); f.player.appendDeath(); }
      if (exit === "logout") logout(f);
      if (exit === "shutdown") h.PM.emitServerShutdown({ timestamp: Date.now() });
      // Check before the death task redistributes the inventory.
      h.ticks(f, 2);
      const stage = h.stage(f);
      const used = Number(stage === 12);
      assert.equal(count(f, ITEM.FUSED) + used, copies, `quantity, tick ${delay}`);
      if (exit === "shutdown" && delay > 1) {
        assert.equal(stage, 12, `settled, tick ${delay}`);
        assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
        assert.notEqual(f.player.getLocation().getY(), 4550);
        assert.equal(f.player.getPacketSender().getVarbit(12393), 0);
      }
      if (exit !== "logout" && exit !== "shutdown" && delay > 1) assert.equal(used, Number(fired), `shot, tick ${delay}`);
      logout(f);
      assert.equal(count(f, ITEM.FUSED) + Number(h.stage(f) === 12), copies, `second settlement, tick ${delay}`);
      if (done) break;
    }
    assert.deepEqual(phases, new Set(["winding", "loaded", "fired", "returned"]));
  });
}
