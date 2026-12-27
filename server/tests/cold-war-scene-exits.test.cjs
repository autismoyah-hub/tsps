// Run after `yarn build`: node --test tests/cold-war-scene-exits.test.cjs
// Cold War's scenes in their private copies with another feature's box or window over them, or a forced move; a second player
// beside one. A move, a death, a logout and the clicks are in cold-war-recordings.test.cjs. Ours: no public recording has any.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const { h, PENGUIN, BARDS, setup, ready, WINDOWS, force, PLAYED } = require("./helpers/cold-war.cjs");
const { OTHER_BOXES, each, box } = require("./helpers/tears-of-guthix-interrupts.cjs");

before(async () => {
  h.key = "cold_war";
  await setup();
});
after(() => h.teardown());

const progress = (f) => ["quest.cold_war.stage", "cold-war:kgp"].map((key) => Number(f.player.getAttribute(key)) || 0);
const blocked = (f) => f.player.getMovementQueue().isMovementBlocked();

/** A line each scene waits on in its copy, and the stage and guard it leaves behind when cut there. */
const COPIES = {
  "the observation": { line: "Aww", left: [10, 1] },
  "the song, of Ping": { line: "There once", left: [120, 2] },
  "Pescaling Pax": { line: "It appears", left: [125, 2] },
};
for (const [name, { line, left }] of Object.entries(COPIES)) {
  test(`${name}, in its copy: another's box, window or forced move ends it, and stays`, async () => {
    const cases = [["a forced move", force], ...Object.entries(OTHER_BOXES), ...Object.entries(WINDOWS).map(([what, [open, isUp]]) => [what, open, isUp])];
    for (const [what, act, isUp] of cases) await each(async (t) => {
      const talk = PLAYED[name], f = await ready(t, talk), picks = [...(talk.picks ?? [])];
      await talk.start(f);
      for (let i = 0; i < 80 && !(f.player.getPrivateArea() && h.shown(f)?.text?.startsWith(line)); i++) {
        if (h.shown(f)?.who === "menu") await h.choose(f, picks.shift());
        else h.shown(f) ? await h.continueLine(f) : h.tick(f);
      }
      assert.ok(f.player.getPrivateArea() !== null, `${what}: in the copy`);
      await act(f);
      h.ticks(f, 8);
      assert.equal(f.player.getPrivateArea() === null, true, `${what}: out of the copy`);
      assert.equal(blocked(f), false, `${what}: free to walk`);
      assert.deepEqual(progress(f), left, what);
      if (isUp) assert.ok(isUp(f), `${what}: it stays`);
      if (what in OTHER_BOXES) assert.notEqual(box(f)[0], -1, `${what}: it stays`);
      h.ticks(f, 25);
      assert.deepEqual(progress(f), left, `${what}: nothing of the scene comes later`);
    });
  });
}

test("a second player beside the bards keeps their own room, tabs and camera", async (t) => {
  const f = await ready(t, PLAYED["the song, of Ping"]);
  const other = await ready(t, { ...PLAYED["the bards' errand, of Ping"], move: BARDS });
  const sent = [], sender = other.player.getPacketSender();
  for (const call of ["sendCameraMoveTo", "sendCameraReset", "mountSubInterface", "sendSong"]) {
    const original = sender[call].bind(sender);
    sender[call] = (...args) => { sent.push(call); return original(...args); };
  }
  f.picks = ["Yes."];
  f.moves = [];
  await PLAYED["the song, of Ping"].start(f);
  for (let i = 0; i < 80 && !f.player.getPrivateArea(); i++) h.shown(f)?.who === "menu" ? await h.choose(f, "Yes.") : h.shown(f) ? await h.continueLine(f) : h.tick(f);
  h.ticks(f, 10);
  assert.ok(f.player.getPrivateArea() !== null);
  assert.equal(other.player.getPrivateArea() === null, true);
  assert.equal(other.player.getNpcTransformationId(), PENGUIN);
  assert.deepEqual(sent, []);
});
