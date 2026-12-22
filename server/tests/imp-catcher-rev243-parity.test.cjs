// From server/: node --test tests/imp-catcher-rev243-parity.test.cjs (after yarn build).
// The end of Imp Catcher's bead ritual against rsprox.com f2d78b67 ticks 6542-6588: the scroll's model, and the client left
// busy under the faded-in overlay until the scroll closes, with one camera reset.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { ItemIdentifiers: I } = require("../dist/util/ItemIdentifiers");

const AT = [3103, 3161, 2];
const MIZGOG = 7746;
const BUSY = 12393, MINIMAP_STATE = 6719;
const OVERLAY_UID = (161 << 16) | 1;
const SCROLL = 153, SCROLL_CLOSE = (153 << 16) | 16, SCROLL_MODEL = (153 << 16) | 5;
const BEADS = [I.BLACK_BEAD, I.RED_BEAD, I.WHITE_BEAD, I.YELLOW_BEAD];
const GIVEN = "You give four coloured beads to Wizard Mizgog.";

before(() => { h.key = "imp_catcher"; return h.setup([[3103, 3162]]); });
after(() => h.teardown());

/** Hands the beads over: f.start is the tick the ritual's box opens on (6542). */
async function ritual(t) {
  const f = h.actor(t, { done: [], stage: 1, items: BEADS, at: AT });
  const sender = f.player.getPacketSender();
  f.sent = [];
  for (const name of ["sendCameraReset", "sendInterfacePosition", "closeSubInterface"]) {
    const original = sender[name].bind(sender);
    t.mock.method(sender, name, (...args) => { f.sent.push([f.tick, name, ...args]); return original(...args); });
  }
  const mizgog = h.spawn(f, MIZGOG, [3103, 3162, 2]);
  await h.talk(f, mizgog);
  const given = () => f.calls.some((c) => c.name === "sendString" && c.args[0] === GIVEN);
  for (let i = 0; i < 10 && !given(); i++) await h.continueLine(f);
  assert.ok(given());
  f.start = f.tick;
  assert.equal(f.player.getInventory().getAmount(I.RED_BEAD), 1, "the beads go later in the ritual");
  return f;
}
const busy = (f) => f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === BUSY && c.tick >= f.start).map((c) => [c.tick - f.start, c.args[1]]);

test("the client stays busy under the overlay from the ritual until the scroll closes", async (t) => {
  const f = await ritual(t);
  h.ticks(f, 18);
  assert.equal(h.quest().isComplete(f.player), false);
  h.tick(f);
  assert.equal(h.quest().isComplete(f.player), true, "6561");
  assert.equal(f.player.getInterfaceId(), SCROLL);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendItemOnInterfaces" && c.args[0] === SCROLL_MODEL).map((c) => c.args.slice(1, 3)), [[I.AMULET_OF_ACCURACY, 400]]);
  assert.deepEqual(f.sent.filter(([, name]) => name === "sendInterfacePosition"), [[f.start + 19, "sendInterfacePosition", SCROLL_MODEL, 78, 123]]);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  h.ticks(f, 8);
  assert.deepEqual(busy(f), [[0, 1]]);
  assert.equal(f.player.getPacketSender().getVarbit(BUSY), 1, "still busy under the scroll");
  assert.ok(f.player.getPacketSender().getSubInterfaceAt(OVERLAY_UID), "the overlay is still up");
  assert.deepEqual(f.sent.filter(([, name]) => name === "sendCameraReset").map(([tick]) => tick - f.start), [17], "6559 alone");
  assert.deepEqual(f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === MINIMAP_STATE && c.tick >= f.start), [], "no cutscene varbits");
  await f.connection.dispatch([{ type: "widget_action", widgetId: SCROLL_CLOSE, groupId: SCROLL, childId: 16, opId: 1 }]);
  h.tick(f);
  assert.equal(f.player.getPacketSender().getVarbit(BUSY), 0, "6588");
  assert.ok(!f.player.getPacketSender().getSubInterfaceAt(OVERLAY_UID), "6588: the overlay goes with the scroll");
});

test("walking away from the scroll frees the client too", async (t) => {
  const f = await ritual(t);
  h.ticks(f, 20);
  await f.connection.dispatch([{ type: "move", worldX: 3103, worldY: 3160, modifierFlags: 0 }]);
  h.ticks(f, 2);
  assert.equal(f.player.getPacketSender().getVarbit(BUSY), 0);
  assert.ok(!f.player.getPacketSender().getSubInterfaceAt(OVERLAY_UID));
});

test("the amulet, XP and point are paid once, and a logout before the scroll still completes at login", async (t) => {
  const f = await ritual(t);
  h.ticks(f, 17);
  assert.equal(f.player.getInventory().getAmount(I.AMULET_OF_ACCURACY), 1, "6559");
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  h.ticks(f, 3);
  assert.equal(h.quest().isComplete(f.player), false);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
  assert.equal(h.quest().isComplete(f.player), true);
  assert.equal(f.player.getInventory().getAmount(I.AMULET_OF_ACCURACY), 1);
  assert.equal(f.player.getSkillManager().getExperience(h.core.Skill.MAGIC), 875);
});
