// Run after `yarn build`: node --test tests/x-marks-the-spot-capture.test.cjs
// X Marks the Spot against rsprox 68af9cfd and ed5bd154 (rev 241), both players who had been to Kourend: Veos says
// nothing after the completion scroll, and the treasure map sets busy while it is open. Clicks are packets.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const KEY = "x_marks_the_spot";
const CASKET = 23071, MAP_SCROLL = 23068, TREASURE_MAP = 267, SCROLL = 153;
const BUSY = 12393;
const VEOS_SARIM = 1063;
let core;

before(async () => {
  await h.setup([[3054, 3246], [3228, 3242]]);
  ({ core } = h);
});
after(() => h.teardown());

const CASKET_HELD = 5;
const KOUREND_TALK = /I'd best be getting back to Great Kourend/;

/** A player carrying the casket at Veos's ship, through his talk to the completion scroll. */
async function handIn(t, { met, visited }) {
  const f = h.actor(t, { at: [3054, 3246, 0], done: [], attributes: { "x-marks-the-spot:already-met": met ? 1 : 0 } });
  if (visited) f.player.getPacketSender().sendVarbit(4897, 1);
  h.quest(KEY).setStage(f.player, CASKET_HELD);
  f.player.getInventory().adds(CASKET, 1);
  h.ticks(f, 2);
  await h.talk(f, h.spawn(f, VEOS_SARIM, [3054, 3245, 0]));
  for (let i = 0; i < 40 && h.shown(f); i++) await h.continueLine(f);
  assert.ok(h.quest(KEY).isComplete(f.player));
  assert.ok(f.said.some((line) => /Anyway, as promised, a reward for you/.test(line.text)));
  assert.equal(f.player.getInterfaceId(), SCROLL, "the completion scroll is up");
  return f;
}
async function closeScroll(f) {
  const from = f.said.length;
  await f.connection.dispatch([{ type: "widget_action", widgetId: (SCROLL << 16) | 16, groupId: SCROLL, childId: 16, buttonNum: 1, slot: -1, itemId: -1 }]);
  h.ticks(f, 3);
  assert.notEqual(f.player.getInterfaceId(), SCROLL, "the scroll is closed");
  for (let i = 0; i < 10 && h.shown(f); i++) await h.continueLine(f);
  return f.said.slice(from).map((line) => line.text);
}

test("a player Veos already met hears no more once the scroll closes (68af9cfd t3719-3720, ed5bd154 t5198)", async (t) => {
  const f = await handIn(t, { met: true, visited: true });
  assert.ok(f.calls.some((c) => c.name === "sendItemOnInterfaces" && c.args[0] === ((SCROLL << 16) | 5) && c.args[1] === CASKET && c.args[2] === 400),
    "the casket at zoom 400 (t3717, t5185)");
  assert.deepEqual(await closeScroll(f), []);
});

for (const [who, state] of [
  ["a player who has not been to Kourend", { met: false, visited: false }],
  ["a player who first sailed during the quest", { met: false, visited: true }],
]) {
  test(`${who} still gets Veos's Kourend invitation after the scroll`, async (t) => {
    const f = await handIn(t, state);
    const lines = await closeScroll(f);
    assert.ok(lines.some((text) => KOUREND_TALK.test(text)), JSON.stringify(lines));
    assert.ok(lines.some((text) => /Sounds great, thanks Veos/.test(text)));
  });
}

for (const [how, packet] of [
  ["walking off, as recorded,", { type: "move", worldX: 3230, worldY: 3242, modifierFlags: 0, run: false }],
  ["Esc", { type: "interface_close" }],
]) test(`the treasure map sets busy, resets the modal background and opens; ${how} clears busy (68af9cfd t3445-3447)`, async (t) => {
  const f = h.actor(t, { at: [3228, 3242, 0], done: [], attributes: {} });
  h.quest(KEY).setStage(f.player, 2);
  f.player.getInventory().adds(MAP_SCROLL, 1);
  h.ticks(f, 2);
  f.calls.length = 0;
  // The harness doesn't record these two.
  const sender = f.player.getPacketSender();
  for (const name of ["sendInterfaceScript", "sendInterface"]) {
    const send = sender[name].bind(sender);
    sender[name] = (...args) => { f.calls.push({ tick: f.tick, name, args }); return send(...args); };
  }
  const slot = f.player.getInventory().getItems().findIndex((item) => item?.getId() === MAP_SCROLL);
  await f.connection.dispatch([{ type: "inventory_action", slot, itemId: MAP_SCROLL, widgetId: 149 << 16, option: "Read" }]);
  h.ticks(f, 1);
  assert.equal(f.player.getInterfaceId(), TREASURE_MAP);
  assert.equal(sender.getVarbit(BUSY), 1);
  const order = f.calls.filter((c) => (c.name === "sendVarbit" && c.args[0] === BUSY)
    || c.name === "sendInterfaceScript" || c.name === "sendInterface").map((c) => [c.name, ...c.args.slice(0, 2)]);
  assert.deepEqual(order, [["sendVarbit", BUSY, 1], ["sendInterfaceScript", 2524, [-1, -1]], ["sendInterface", TREASURE_MAP]]);
  await f.connection.dispatch([packet]);
  h.ticks(f, 2);
  assert.notEqual(f.player.getInterfaceId(), TREASURE_MAP);
  assert.equal(sender.getVarbit(BUSY), 0);
});
