// Run after `yarn build`: node --test tests/shades-first-repair-capture.test.cjs
// A player's first repair at Mort'ton's temple against rsprox.com ea2716803db74e4eaff10031ee015b01 (t0-t23) and
// 5da7a0577277491b8173df00b3aa4767 (t18-t29), rev 243, normal worlds, and the status's refresh in both (t21-t230,
// t27-t243). Real packets, real plugins, cache and map; the status's numbers are decoded from the frames sent.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const VARP_SMALL = 40, VARP_LARGE = 41, REPAIRED = 343, RESOURCES = 344, SHOWN_SANCTITY = 345;
const POOL = "shades-of-mortton:temple-resources";
const INSIDE = [3505, 3316], WALL = [3504, 3316], HUD = 171;
const UNLOCKED = "You are now allowed to light the holy fire altar.";
const SANCTITY = "shades-of-mortton:sanctity-tenths";
let core, I, O;

before(async () => {
  h.key = "shades_of_mortton";
  await h.setup([[3506, 3316]]);
  core = h.core;
  I = core.ItemIdentifiers;
  O = core.ObjectIdentifiers;
});
after(() => h.teardown());

/** Every number of the temple status the client is sent, as [tick, varp, value]. */
function watchStatus(f) {
  f.status = [];
  const session = f.player.getSession(), send = session.sendClientPacket.bind(session);
  session.sendClientPacket = (frame) => {
    if (frame[0] === VARP_SMALL || frame[0] === VARP_LARGE) {
      const varp = frame.readUInt16BE(1);
      if (varp >= REPAIRED && varp <= SHOWN_SANCTITY) f.status.push([f.tick, varp, frame[0] === VARP_SMALL ? frame[3] : frame.readInt32BE(3)]);
    }
    return send(frame);
  };
}
function actor(t, stage, at = INSIDE, resources = 100) {
  const f = h.actor(t, { stage, done: ["priest_in_peril"], at: [...at, 0], items: [I.HAMMER] });
  f.player.getSkillManager().setMaxLevels(core.Skill.CRAFTING, 99);
  f.player.getSkillManager().setCurrentLevel(core.Skill.CRAFTING, 99, false);
  f.player.setAttribute(POOL, resources);
  watchStatus(f);
  for (let i = 0; i < 10 && f.player.busy(); i++) h.tick(f);
  return f;
}
async function repair(f) {
  await f.connection.dispatch([{ type: "object_option", id: wall(), x: WALL[0], y: WALL[1], clickType: 1 }]);
  h.tick(f);
}
/** Repairs, and waits for the first attempt, 3 ticks on. */
async function build(f) {
  await repair(f);
  h.ticks(f, 3);
}
const huds = (f) => f.calls.filter((c) => c.name === "sendSubInterface" && c.args[1] === HUD).length;
const told = (f) => f.messages.filter((m) => m.text === UNLOCKED).length;
const opened = (f) => f.calls.find((c) => c.name === "sendSubInterface" && c.args[1] === HUD).tick;
/** The repair as the client was last told it. */
const repaired = (f) => f.status.filter(([, varp]) => varp === REPAIRED).at(-1)?.[2] ?? 0;
/** The loc of the wall shows the repair in steps of ten. */
const wall = () => [...Array(11)].map((_, i) => O.BROKEN_WALL + i).find((loc) => core.MapObjects.get(loc, new core.Location(...WALL, 0), null));
const boxes = {
  open: (f) => f.player.getDialogueManager().startDialogues(new core.DialogueChainBuilder().add(new core.StatementDialogue(0, "A box."))),
};
/** Others build the temple up until their status shows `percent`; then they step away. */
async function buildTo(t, percent) {
  const others = actor(t, 85);
  h.ticks(others, 6);
  for (let click = 0; click < 12 && repaired(others) < percent; click++) {
    others.player.setLocation(new core.Location(...INSIDE, 0));
    others.player.setAttribute(POOL, 100);
    await repair(others);
    for (let i = 0; i < 110 && repaired(others) < percent; i++) h.tick(others);
  }
  others.player.setLocation(new core.Location(3506, 3308, 0));
  h.ticks(others, 6);
  return others;
}

test("walking in at stage 50 shows no temple status; the repair does (t20, t26)", async (t) => {
  t.mock.method(Math, "random", () => 0);
  const f = actor(t, 50, [3506, 3304]);
  await f.connection.dispatch([{ type: "move", worldX: 3506, worldY: 3308, modifierFlags: 0, run: false }]);
  h.ticks(f, 8);
  assert.equal(f.player.getLocation().getY(), 3308);
  assert.equal(huds(f), 0);
  f.player.setLocation(new core.Location(...INSIDE, 0));
  await repair(f);
  assert.equal(huds(f), 1);
  h.ticks(f, 8);
  assert.equal(huds(f), 1, "once");
  const later = actor(t, 60, [3506, 3308]);
  h.ticks(later, 2);
  assert.equal(huds(later), 1, "after a first repair walking in shows it, as before");
});

test("the status opens empty, is sent what changed a tick later and every 4 after, and waits while a box is open (t20-t29, t219-t230)", async (t) => {
  t.mock.method(Math, "random", () => 0);
  const f = actor(t, 50);
  await repair(f);
  const at = opened(f);
  assert.equal(f.tick, at);
  assert.deepEqual(f.status, [], "nothing on the tick it opens");
  h.ticks(f, 10);
  const beats = [...new Set(f.status.map(([tick]) => tick - at))];
  assert.deepEqual(beats, [1, 5, 9]);
  // The builds land 3 and 7 ticks after it opens, so the refreshes at 5 and 9 have one more each.
  const [second, third] = [5, 9].map((n) => f.status.filter(([tick]) => tick === at + n));
  assert.deepEqual(f.status.filter(([tick, varp]) => tick === at + 1 && varp === RESOURCES), [[at + 1, RESOURCES, 100]]);
  assert.deepEqual(second.map(([, varp]) => varp), [REPAIRED, RESOURCES, SHOWN_SANCTITY]);
  assert.deepEqual(third.map(([, varp, value], i) => value - second[i][2]), [1, -1, 3]);
  f.player.setLocation(new core.Location(3506, 3316, 0));
  h.ticks(f, 8);
  const quiet = f.status.length;
  h.ticks(f, 12);
  assert.equal(f.status.length, quiet, "nothing changed, nothing sent");
  const beat = f.tick;
  assert.equal((beat - at) % 4, 2, "a tick after a refresh");
  boxes.open(f);
  f.player.setAttribute(SANCTITY, 500);
  h.ticks(f, 6);
  assert.equal(f.status.length, quiet, "held while the box is open");
  await h.continueLine(f);
  const closed = f.tick;
  assert.deepEqual(f.status.slice(quiet), [[closed, SHOWN_SANCTITY, 50]], "sent as it closes");
  f.player.setAttribute(SANCTITY, 400);
  h.ticks(f, 6);
  assert.deepEqual(f.status.slice(quiet + 1), [[closed + 4, SHOWN_SANCTITY, 40]], "and every 4 from there");
});

test("a login is sent none of the status; walking away closes it and nothing more is sent", async (t) => {
  const f = actor(t, 60, [3506, 3308]);
  f.player.setAttribute(SANCTITY, 300);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  assert.deepEqual(f.status, []);
  h.ticks(f, 3);
  f.player.setLocation(new core.Location(3506, 3300, 0));
  h.ticks(f, 2);
  const sent = f.status.length;
  f.player.setAttribute(SANCTITY, 200);
  h.ticks(f, 10);
  assert.equal(f.status.length, sent);
});

test("a first attempt that fails leaves the quest at stage 50 (t20-t23, t26-t29)", async (t) => {
  const roll = t.mock.method(Math, "random", () => 0.99);
  const f = actor(t, 50);
  await repair(f);
  h.ticks(f, 6);
  assert.deepEqual([huds(f), h.stage(f)], [1, 50]);
  for (const [y, wait] of [[3300, 3], [3308, 6]]) {
    f.player.setLocation(new core.Location(3506, y, 0));
    h.ticks(f, wait);
  }
  assert.equal(huds(f), 1, "walking back in shows none before the first build");
  roll.mock.mockImplementation(() => 0);
  f.player.setLocation(new core.Location(...INSIDE, 0));
  await build(f);
  assert.equal(h.stage(f) >= 55, true, "the first build moves it");
});

test("a first build on the fully repaired temple unlocks the altar at 3% sanctity (t23, t29)", async (t) => {
  t.mock.method(Math, "random", () => 0);
  const others = await buildTo(t, 100);
  assert.equal(repaired(others), 100);
  const waiting = actor(t, 55, [3506, 3308]);
  const f = actor(t, 50);
  assert.equal(f.player.getAttribute(SANCTITY) ?? 0, 0);
  await build(f);
  assert.equal(h.stage(f), 60);
  assert.equal(told(f), 1);
  assert.equal(f.player.getAttribute(SANCTITY), 30, "far under the 20% it used to need");
  h.ticks(f, 8);
  assert.equal(told(f), 1, "once");
  assert.equal(h.stage(waiting), 55, "someone who has not built since is not unlocked by another's build");
});

// Someone builds below full repair and is gone when another player's build fills it, inside the next 4 ticks.
const GONE = {
  "teleports away": (f) => f.player.moveTo(new core.Location(3222, 3218, 0)),
  "walks off": (f) => f.connection.dispatch([{ type: "move", worldX: 3505, worldY: 3315, modifierFlags: 0, run: false }]),
  dies: (f) => f.player.setHitpoints(0),
  "logs out": (f) => {
    h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    core.World.getPlayers().remove(f.player);
  },
};
for (const [name, leave] of Object.entries(GONE)) {
  test(`a player who builds and then ${name} is not unlocked by another's build that fills the temple`, async (t) => {
    t.mock.method(Math, "random", () => 0);
    const other = await buildTo(t, 100);
    // An idle temple loses 1% every 100 ticks: at 98% one build each fills it.
    for (let i = 0; i < 700 && repaired(other) > 98; i++) h.tick(other);
    assert.equal(repaired(other), 98);
    const f = actor(t, 50);
    await build(f);
    assert.equal(h.stage(f), 55);
    await leave(f);
    if (name !== "logs out") h.tick(f);
    other.player.setLocation(new core.Location(...INSIDE, 0));
    other.player.setAttribute(POOL, 1);
    await repair(other);
    h.ticks(other, 8);
    if (name !== "logs out") h.ticks(f, 4);
    assert.equal(repaired(other), 100);
    assert.deepEqual([h.stage(f), told(f)], [55, 0]);
  });
}

test("below full repair a build does not unlock it", async (t) => {
  const f = actor(t, 55);
  // The shared repair falls by 1% a minute once nobody has built for a minute.
  h.ticks(f, 830);
  assert.ok(repaired(f) < 96, "the temple has decayed");
  t.mock.method(Math, "random", () => 0);
  f.player.setAttribute(POOL, 1);
  await repair(f);
  h.ticks(f, 8);
  assert.equal(h.stage(f), 55);
  assert.equal(told(f), 0);
});
