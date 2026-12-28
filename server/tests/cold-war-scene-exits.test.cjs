// Run after `yarn build`: node --test tests/cold-war-scene-exits.test.cjs
// Cold War's scenes in their private copies with another feature's box or window over them, or a forced move; a second player
// beside one. A move, a death, a logout and the clicks are in cold-war-recordings.test.cjs. Ours: no public recording has any.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const { h, PENGUIN, BARDS, setup, ready, WINDOWS, force, play, PLAYED } = require("./helpers/cold-war.cjs");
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
  test(`${name}, in its copy: another's box, window or forced move ends it and movement closes unanswered menus`, async () => {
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
      if (what === "a menu") assert.ok(h.MultiChatboxPrompt.getPending(f.player));
      h.ticks(f, 8);
      assert.equal(f.player.getPrivateArea() === null, true, `${what}: out of the copy`);
      assert.equal(blocked(f), false, `${what}: free to walk`);
      assert.deepEqual(progress(f), left, what);
      if (what === "a creation menu") {
        assert.equal(f.player.getCreationMenu(), null);
        assert.equal(f.player.getPacketSender().isSubInterfaceOpen(270), false);
      } else if (isUp) assert.ok(isUp(f), `${what}: it stays`);
      if (what === "a menu") {
        assert.equal(h.MultiChatboxPrompt.getPending(f.player), null);
        assert.equal(box(f)[0], -1);
      } else if (what in OTHER_BOXES) assert.notEqual(box(f)[0], -1, `${what}: it stays`);
      h.ticks(f, 25);
      assert.deepEqual(progress(f), left, `${what}: nothing of the scene comes later`);
    });
  });
}

test("leaving the observation preserves another mount of the same eyes overlay", async (t) => {
  const talk = PLAYED["the observation"], f = await ready(t, talk);
  await talk.start(f);
  for (let i = 0; i < 80 && !h.shown(f)?.text?.startsWith("Aww"); i++) {
    if (h.shown(f)) await h.continueLine(f);
    else h.tick(f);
  }
  const sender = f.player.getPacketSender(), target = (161 << 16) | 1;
  const eyes = sender.getSubInterfaceAt(target);
  assert.equal(eyes?.groupId, 504);
  sender.mountSubInterface(target, eyes.groupId, 1);
  const replacement = sender.getSubInterfaceAt(target);
  assert.ok(replacement && replacement !== eyes);
  OTHER_BOXES["a statement"](f);
  h.ticks(f, 8);
  assert.equal(f.player.getPrivateArea() === null, true);
  assert.equal(sender.getSubInterfaceAt(target), replacement);
});

/** Where a scene's first fade is cut, and the talk or step that opens the scene, or what follows it, again. */
const AGAIN = {
  "the observation": { at: 10, then: "the observation", done: 15 },
  "the song, of Ping": { at: 120, then: "Pescaling Pax", done: 125 },
  "Pescaling Pax": { at: 120, then: "Pescaling Pax", done: 125 },
  "the end": { at: 130, then: "the end", done: 135 },
};
for (const [name, { at, then, done }] of Object.entries(AGAIN)) {
  test(`${name}: its first fade broken off by a teleport leaves a player who can go on, with no login`, async (t) => {
    const talk = PLAYED[name], f = await ready(t, talk), picks = [...(talk.picks ?? [])], back = f.player.getLocation().clone();
    await talk.start(f);
    for (let i = 0; i < 80 && !blocked(f); i++) h.shown(f)?.who === "menu" ? await h.choose(f, picks.shift()) : h.shown(f) ? await h.continueLine(f) : h.tick(f);
    assert.ok(blocked(f) && f.player.getPrivateArea() === null, "in its first fade");
    f.player.moveTo(new h.core.Location(2655, 3995, 1));
    h.ticks(f, 8);
    assert.equal(progress(f)[0], at);
    assert.equal(blocked(f), false);
    const [x, y, z] = PLAYED[then].move ?? [back.getX(), back.getY(), back.getZ()];
    f.player.moveTo(new h.core.Location(x, y, z));
    h.ticks(f, 2);
    await play(f, PLAYED[then].start, PLAYED[then].picks);
    h.ticks(f, 30);
    assert.equal(progress(f)[0], done);
    assert.equal(blocked(f), false);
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
