// From server/: node --test tests/restless-ghost-rev243-parity.test.cjs (after yarn build).
// The Restless Ghost's start message and release scene against the rev 243 recording rsprox b63de824
// (ticks below; docs/quests/the-restless-ghost/README.md). Talks and clicks are client packets.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const AERECK = 2812, OPEN_COFFIN = 15061, SKULL = 553, COFFIN = [3249, 3192];
const BUSY = 12393, COFFIN_SKULL = 2129, OVERLAY = (161 << 16) | 1, FADE = 174, GHOST_CHAT = 231, SCROLL = 153;
const EXTRA = ["closeSubInterface", "sendJingle"];

before(async () => {
  h.key = "the_restless_ghost";
  await h.setup([[3249, 3192], [3243, 3207]]);
});
after(() => h.teardown());

function actor(t, options) {
  const f = h.actor(t, { done: [], ...options });
  const sender = f.player.getPacketSender();
  for (const name of EXTRA) {
    const original = sender[name].bind(sender);
    sender[name] = (...args) => { f.calls.push({ tick: f.tick, name, args }); return original(...args); };
  }
  for (let i = 0; i < 10 && f.player.busy(); i++) h.tick(f);
  return f;
}
const inv = (f, id) => f.player.getInventory().getAmount(id);
const at = (f) => { const l = f.player.getLocation(); return [l.getX(), l.getY(), l.getZ()]; };
const since = (f, from, name, pick) => f.calls.filter((c) => c.name === name && c.tick >= from).map(pick(from)).filter(Boolean);
const varps = (f, from, id) => since(f, from, "sendConfig", (s) => (c) => c.args[0] === id && [c.tick - s, c.args[1]]);
const varbits = (f, from, id) => since(f, from, "sendVarbit", (s) => (c) => c.args[0] === id && [c.tick - s, c.args[1]]);
const fades = (f, from) => since(f, from, "sendSubInterface", (s) => (c) => c.args[1] === FADE
  && [c.tick - s, c.args[3].postScripts[0].args[3] === 0 ? "out" : "in"]);
const overlayCloses = (f, from) => since(f, from, "closeSubInterface", (s) => (c) => c.args[0] === OVERLAY && [c.tick - s]);

/** Clicks Search on the open coffin with the skull; returns the tick of "You put the skull in the coffin." */
async function placeSkull(f) {
  const { core } = h;
  core.ObjectManager.register(new core.GameObject(OPEN_COFFIN, new core.Location(...COFFIN, 0), 10, 0, null), true);
  await f.connection.dispatch([{ type: "object_option", id: OPEN_COFFIN, x: COFFIN[0], y: COFFIN[1], clickType: 1 }]);
  for (let i = 0; i < 10; i++) {
    h.tick(f);
    const message = f.messages.find((m) => m.text === "You put the skull in the coffin.");
    if (message) return message.tick;
  }
  assert.fail(JSON.stringify(f.messages));
}

test("starting the quest sends its chat line as the varp turns 1 (t2327)", async (t) => {
  const f = actor(t, { at: [3243, 3206, 0] });
  // Past Father Aereck's low combat warning, which the recorded account did not see.
  f.player.getSkillManager().setMaxLevels(h.core.Skill.ATTACK, 60);
  const aereck = h.spawn(f, AERECK, [3243, 3207, 0]);
  await h.talk(f, aereck);
  await h.continueLine(f);
  await h.choose(f, "I'm looking for a quest!");
  while (h.shown(f).who !== "menu") await h.continueLine(f);
  assert.equal(f.messages.some((m) => /started a new quest/.test(m.text)), false);
  const from = f.tick + 1;
  await h.choose(f, "Yes.");
  assert.equal(h.stage(f), 1);
  assert.deepEqual(varps(f, from, 107), [[0, 1]]);
  assert.deepEqual(f.messages.filter((m) => /^You've started a new quest: .*The Restless Ghost/.test(m.text)).map((m) => m.tick - from), [0]);
});

test("the skull goes a tick after its message, and the scene's exit stays busy to the scroll (t2634-2661)", async (t) => {
  const f = actor(t, { stage: 4, at: [3248, 3193, 0], items: [SKULL] });
  const put = await placeSkull(f);
  assert.equal(inv(f, SKULL), 1);
  assert.deepEqual(varps(f, put, 107), []);
  h.tick(f);
  assert.equal(inv(f, SKULL), 0);
  assert.deepEqual(varps(f, put, 107), [[1, 5]]);
  assert.deepEqual(varbits(f, put, COFFIN_SKULL), [[1, 1]]);
  assert.deepEqual(varbits(f, put, BUSY), [[1, 1]]);
  assert.deepEqual(fades(f, put), [[1, "out"]]);

  // Live t2654: the way out fades out and in with the ghost's line still up and the player still busy.
  h.ticks(f, 19);
  assert.equal(f.tick - put, 20);
  assert.deepEqual(at(f), [3247, 3193, 0]);
  assert.deepEqual(fades(f, put), [[1, "out"], [3, "in"], [20, "out"], [20, "in"]]);
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), GHOST_CHAT);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), true);
  h.ticks(f, 2);
  assert.equal(h.stage(f), 4);
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), GHOST_CHAT);

  // t2657: the scroll replaces the line; busy and the overlay go only as it closes (t2661).
  h.tick(f);
  assert.equal(h.stage(f), 5);
  assert.equal(f.player.getInterfaceId(), SCROLL);
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), -1);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  h.ticks(f, 3);
  assert.equal(f.player.getPacketSender().getVarbit(BUSY), 1);
  assert.deepEqual(overlayCloses(f, put), []);
  const model = f.calls.find((c) => /^sendItemOnInterfaces?$/.test(c.name) && c.args[0] === ((SCROLL << 16) | 5));
  assert.deepEqual(model.args.slice(1), [SKULL, 400]);
  f.player.getPacketSender().sendInterfaceRemoval(); // the close button, Escape or a walk
  assert.equal(f.player.getPacketSender().getVarbit(BUSY), 0);
  assert.deepEqual(overlayCloses(f, put), [[f.tick - put]]);
});

test("a logout before the skull has gone keeps it, and one after the scene's exit still pays once at login", async (t) => {
  const early = actor(t, { stage: 4, at: [3248, 3193, 0], items: [SKULL] });
  await placeSkull(early);
  early.player.setRegistered(false);
  h.ticks(early, 4);
  assert.equal(inv(early, SKULL), 1);
  assert.equal(h.stage(early), 4);
  assert.equal(early.player.getAttribute("restless-ghost:release-pending") || 0, 0);

  const late = actor(t, { stage: 4, at: [3248, 3193, 0], items: [SKULL] });
  await placeSkull(late);
  h.ticks(late, 21);
  assert.deepEqual(at(late), [3247, 3193, 0]);
  late.player.setRegistered(false);
  h.PM.emitPlayerLogout({ player: late.player, username: late.player.getUsername() });
  h.ticks(late, 4);
  assert.equal(h.stage(late), 4, "nothing is paid to a player who has gone");
  late.player.setRegistered(true);
  const prayer = () => late.player.getSkillManager().getExperience(h.core.Skill.PRAYER);
  const before = prayer();
  const login = { player: late.player, username: late.player.getUsername(), isNewAccount: false };
  h.PM.emitPlayerLogin(login);
  assert.equal(h.stage(late), 5);
  const paid = prayer() - before;
  assert.ok(paid >= 1125);
  h.PM.emitPlayerLogin(login);
  assert.equal(prayer() - before, paid);
});

test("a teleport or death in the tick between keeps the skull, and it can be placed again", async (t) => {
  const { core } = h;
  const f = actor(t, { stage: 4, at: [3248, 3193, 0], items: [SKULL] });
  const kept = () => {
    assert.equal(inv(f, SKULL), 1);
    assert.equal(h.stage(f), 4);
    assert.equal(f.player.getAttribute("restless-ghost:release-pending") || 0, 0);
    assert.equal(f.player.getPacketSender().getVarbit(BUSY) || 0, 0);
    assert.equal(f.player.getPrivateArea() ?? null, null);
    f.messages.length = 0;
  };
  await placeSkull(f);
  f.player.moveTo(new core.Location(3210, 3220, 0));
  h.ticks(f, 3);
  assert.deepEqual(at(f), [3210, 3220, 0]);
  kept();

  f.player.moveTo(new core.Location(3248, 3193, 0));
  h.ticks(f, 2);
  await placeSkull(f);
  f.player.setTeleporting(true); // cast, not yet gone
  h.tick(f);
  f.player.setTeleporting(false);
  kept();

  await placeSkull(f);
  const hitpoints = f.player.getHitpoints();
  f.player.getSkillManager().setCurrentLevel(core.Skill.HITPOINTS, 0, true);
  h.tick(f);
  f.player.getSkillManager().setCurrentLevel(core.Skill.HITPOINTS, hitpoints, true);
  kept();

  await placeSkull(f);
  h.tick(f);
  assert.equal(inv(f, SKULL), 0);
  assert.equal(f.player.getPacketSender().getVarbit(BUSY), 1);
});

test("a teleport cast in the three ticks before the scroll keeps its own hold, and the quest still completes once", async (t) => {
  const f = actor(t, { stage: 4, at: [3248, 3193, 0], items: [SKULL] });
  await placeSkull(f);
  h.ticks(f, 21);
  assert.deepEqual(at(f), [3247, 3193, 0]);
  f.player.getMovementQueue().setBlockMovement(true); // TeleportHandler.teleport's
  h.ticks(f, 2);
  assert.equal(h.stage(f), 5);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), true);
});

test("a second click in the tick between places the skull once", async (t) => {
  const f = actor(t, { stage: 4, at: [3248, 3193, 0], items: [SKULL] });
  await placeSkull(f);
  await f.connection.dispatch([{ type: "object_option", id: OPEN_COFFIN, x: COFFIN[0], y: COFFIN[1], clickType: 1 }]);
  h.ticks(f, 3);
  assert.equal(f.messages.filter((m) => m.text === "You put the skull in the coffin.").length, 1);
  assert.equal(inv(f, SKULL), 0);
});
