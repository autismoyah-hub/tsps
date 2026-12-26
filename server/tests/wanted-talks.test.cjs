// Run after `yarn build`: node --test tests/wanted-talks.test.cjs
// Wanted!'s talks left behind: a line, a box or a menu still open when something takes the player out of it, or when another chatbox or
// a window opens over it. Continued or chosen, it moves no stage, takes and gives nothing and says nothing more, and what was opened is
// left as it is. Ours: no public recording shows it.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, setup, TALKS, TAKEN, LUMBRIDGE, answer, walkThrough, nothingMore, progress } = require("./helpers/wanted-talks.cjs");

before(setup);
after(() => h.teardown());

for (const [name, talk] of Object.entries(TALKS)) test(`moved away, no line or option goes on: ${name}`, async () => {
  const count = await walkThrough(talk, async (f, option) => {
    const was = progress(f), said = f.said.length;
    f.player.moveTo(new h.core.Location(...LUMBRIDGE));
    await answer(f, option);
    await nothingMore(f, was, said);
  });
  assert.ok(count > 0, "the talk opens");
});

for (const name of TAKEN) {
  test(`dead, no line or option goes on: ${name}`, async () => {
    await walkThrough(TALKS[name], async (f, option) => {
      const { stage, wire, saved, xp } = progress(f), said = f.said.length;
      f.player.setHitpoints(0);
      f.player.appendDeath();
      await answer(f, option);
      h.ticks(f, 8);
      const now = progress(f);
      assert.deepEqual([now.stage, now.wire, now.saved, now.xp], [stage, wire, saved, xp]);
      assert.deepEqual(f.said.slice(said).map(({ text }) => text), []);
    });
  });
  test(`carried off by a forced movement that has not landed, no line or option goes on: ${name}`, async () => {
    await walkThrough(TALKS[name], async (f, option) => {
      const was = progress(f), said = f.said.length, { ForceMovement, Location } = h.core;
      f.player.setForceMovement(new ForceMovement(f.player.getLocation().clone(), new Location(0, 2), 0, 60, 0, 819));
      await answer(f, option);
      f.player.setForceMovement(null);
      await nothingMore(f, was, said);
    });
  });
}
