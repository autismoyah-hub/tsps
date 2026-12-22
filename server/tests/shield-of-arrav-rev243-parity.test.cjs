// From server/: node --test tests/shield-of-arrav-rev243-parity.test.cjs (after yarn build).
// Shield of Arrav: Reldo's met bit (rsprox.com ae760e45 tick 5778), the drop sound of a handed-over certificate (f3fc927e
// ticks 361-373) and the completion scroll and jingle (f3fc927e tick 568, 15a777e3 tick 892).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const RELDO = 4243, RELDO_MET = 11509;
const DROP_SOUND = 2739, HALF_CERTIFICATE = 11173;
const SCROLL_MODEL = (153 << 16) | 5;

before(() => { h.key = "shield_of_arrav"; return h.setup([[3210, 3492], [3208, 3409]]); });
after(() => h.teardown());

test("Reldo's met bit is set as the player's last line of the introduction shows", async (t) => {
  const f = h.actor(t, { done: [], at: [3210, 3493, 0] });
  const reldo = h.spawn(f, RELDO, [3210, 3494, 0]);
  await h.talk(f, reldo);
  for (let i = 0; i < 5; i++) await h.continueLine(f);
  assert.equal(h.shown(f).text, "Sounds like a very noble goal!");
  const set = f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === RELDO_MET && c.args[1] === 1);
  assert.equal(set[0]?.tick, f.tick, "not once it is continued");
});

test("dropping a certificate for another player sounds for both", async (t) => {
  const f = h.actor(t, { done: [], stage: 4, items: [HALF_CERTIFICATE], at: [3207, 3409, 0] });
  const other = h.actor(t, { done: [], at: [3208, 3409, 0] });
  const sounds = (actor) => actor.calls.filter((c) => c.name === "sendSoundEffect" && c.args[0] === DROP_SOUND).map((c) => c.args);
  h.ticks(f, 3); h.ticks(other, 3);
  await f.connection.dispatch([{ type: "inventory_use_on", slot: 0, itemId: HALF_CERTIFICATE, target: { kind: "player", id: other.player.getIndex() } }]);
  for (let i = 0; i < 6 && !h.shown(f); i++) h.tick(f);
  assert.equal(h.shown(f)?.title, `Drop your certificate for ${other.player.getDisplayName()} to take?`);
  assert.deepEqual(sounds(f), []);
  await h.choose(f, "Yes");
  assert.equal(f.player.getInventory().getAmount(HALF_CERTIFICATE), 0);
  assert.deepEqual([sounds(f), sounds(other)], [[[DROP_SOUND, 1, 0]], [[DROP_SOUND, 1, 0]]]);
  assert.ok(f.messages.some((m) => m.text.endsWith("can now take the item from the ground.")));
  assert.ok(other.messages.some((m) => m.text.endsWith("has dropped something for you to take.</col>")));
});

test("the scroll's model, its place and the jingle", (t) => {
  const f = h.actor(t, { done: [], stage: 6, attributes: { "shield-of-arrav.gang": "phoenix" }, at: [3207, 3409, 0] });
  const sender = f.player.getPacketSender();
  const sent = [];
  for (const name of ["sendInterfacePosition", "sendJingle"]) {
    const original = sender[name].bind(sender);
    t.mock.method(sender, name, (...args) => { sent.push([name, ...args]); return original(...args); });
  }
  h.quest().complete(f.player);
  h.tick(f);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendItemOnInterfaces" && c.args[0] === SCROLL_MODEL).map((c) => c.args.slice(1, 3)), [[11165, 400]]);
  assert.deepEqual(sent.filter(([name]) => name === "sendInterfacePosition"), [["sendInterfacePosition", SCROLL_MODEL, 78, 124]]);
  assert.equal(sent.find(([name]) => name === "sendJingle")?.[1], 154);
});
