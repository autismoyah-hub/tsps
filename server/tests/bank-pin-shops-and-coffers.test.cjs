// From server after yarn build: node --test tests/bank-pin-shops-and-coffers.test.cjs
// What else a locked Bank PIN asks for, each opened by its own click on the real NPC or object, every plugin loaded:
// the Last Man Standing coffer (rsprox 428 t1612-1619, normal world 367), a shipwright's Buy-boat (a rev 241 recording),
// Dom Onion's and Farmer Gricoller's reward shops and a withdrawal from the servant's money bag (Wiki, each page's Changes).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const MAIN = (161 << 16) | 16, TAB = (161 << 16) | 79, KEYPAD = 213, OMNISHOP = 819, OBJECT_BOX = 193;
let Common;

before(async () => {
  await h.setup([[3139, 3634], [3024, 3204], [2609, 3118], [1799, 3498]], { definitions: true });
  Common = require("../plugins/interface/bankpin/Common.BankPin");
});
after(() => h.teardown());

const object = (id, x, y) => [{ type: "object_option", id, x, y, clickType: 1 }];
const npc = (f, id, tile, clickType) => [{ type: "npc_option", index: h.spawn(f, id, tile).getIndex(), clickType }];
const main = ({ sender }) => sender.getSubInterfaceAt(MAIN)?.groupId;

function bag(f) {
  const { PlayerHouseInstance } = require("../plugins/skills/construction/Instance.Construction");
  const furniture = { bag: "SERVANTS_MONEYBAG" };
  const house = Object.assign(Object.create(PlayerHouseInstance.prototype), {
    owner: f.player, save: { rooms: [[[{ roomKey: "STUDY", furniture }]]], servantMoney: 5000 },
    getFurnitureAt: () => ({ buildableKey: "SERVANTS_MONEYBAG" }), isDestroyed: () => false, hasClip: () => false, exitHouse() {}, leave() {},
  });
  f.t.mock.method(f.player, "getPrivateArea", () => house);
  f.house = house;
}
const moneyBag = (f) => require("../plugins/skills/construction/Servants.Construction")
  .useServantFurniture({ player: f.player, location: f.player.getLocation(), objectId: 1 });

const FEATURES = {
  "the Last Man Standing coffer": {
    title: "Coffer", at: [3139, 3633, 0], open: () => object(29087, 3139, 3634),
    shown: (f) => f.sender.getChatboxGroupId() === OBJECT_BOX && h.shown(f)?.text.startsWith("The coffer is empty."),
  },
  "Buy-boat": {
    title: "Boat Emporium", at: [3024, 3203, 0], done: ["pandemonium"], open: (f) => npc(f, 15363, [3024, 3204, 0], 3),
    shown: (f) => main(f) === OMNISHOP,
  },
  "Dom Onion's reward shop": {
    title: "Bank of Gielinor", at: [2609, 3118, 0], open: () => object(26273, 2609, 3119),
    shown: (f) => main(f) === h.core.CacheDefinitions.getInterfaceId("nzone_rewards"),
  },
  "Farmer Gricoller's reward shop": {
    title: "Bank of Gielinor", at: [1799, 3499, 0], open: (f) => npc(f, 6920, [1799, 3498, 0], 3),
    shown: (f) => main(f) === OMNISHOP,
  },
  "a withdrawal from the servant's money bag": {
    title: "Bank of Gielinor", at: [3222, 3218, 0], ready: bag,
    async click(f) { moneyBag(f); await h.choose(f, "Withdraw coins"); },
    shown: (f) => f.player.getEnteredSyntaxAction() != null,
  },
};

function actor(t, { at, done = [], ready }, pin = "1739") {
  const f = h.actor(t, { at, done });
  f.sender = f.player.getPacketSender();
  if (pin) Common.set(f.player, "hash", Common.hash(f.player, pin));
  ready?.(f);
  return f;
}
/** The click, and the ticks until something is on screen. */
async function click(f, feature) {
  for (let i = 0; i < 10 && f.player.busy(); i++) h.worldTick(f); // just logged in
  if (feature.click) await feature.click(f);
  else await f.connection.dispatch(feature.open(f));
  for (let i = 0; i < 8 && main(f) === undefined && !feature.shown(f); i++) h.worldTick(f);
}
async function type(f, amount) {
  await f.connection.dispatch([{ type: "dialogue_amount", amount }]);
  f.connection.processTurnPackets();
}
const titles = (f) => f.calls.filter(({ name, args }) => name === "sendString" && args[1] === Common.ids.uids.keypad.title).map(({ args }) => args[0]);

for (const [name, feature] of Object.entries(FEATURES)) {
  for (const late of [0, 3]) test(`${name} asks for a locked PIN and opens on its tick, for a PIN typed ${late} ticks after the keypad`, async (t) => {
    const f = actor(t, feature);
    await click(f, feature);
    assert.equal(main(f), KEYPAD);
    assert.deepEqual(titles(f), [feature.title]);
    assert.equal(f.sender.getSubInterfaceAt(TAB)?.groupId, 907, "the inventory is covered");
    assert.equal(feature.shown(f), false);
    for (let i = 0; i < late; i++) h.worldTick(f);
    await type(f, 1739);
    assert.equal(feature.shown(f), true);
    assert.equal(f.sender.getSubInterfaceAt(TAB)?.groupId, 149);
    assert.equal(f.sender.isBusyModal(), false);
  });

  test(`${name} opens at once without a PIN, and asks once a session`, async (t) => {
    const free = actor(t, feature, null), f = actor(t, feature);
    await click(free, feature);
    assert.deepEqual([feature.shown(free), titles(free)], [true, []]);
    await click(f, feature);
    await type(f, 1739);
    f.sender.sendInterfaceRemoval();
    f.player.getDialogueManager().reset();
    f.player.setEnteredSyntaxAction(null);
    h.worldTick(f);
    await click(f, feature);
    assert.deepEqual([feature.shown(f), titles(f).length], [true, 1]);
  });

  test(`${name} stays shut after a wrong PIN, Exit or a walk`, async (t) => {
    for (const end of [(f) => type(f, 9988), (f) => type(f, 12345),
      (f) => f.connection.dispatch([{ type: "move", worldX: f.player.getLocation().getX() + 1, worldY: f.player.getLocation().getY() - 2, modifierFlags: 0 }])]) {
      const f = actor(t, feature);
      await click(f, feature);
      assert.equal(main(f), KEYPAD);
      await end(f);
      for (let i = 0; i < 4; i++) {
        h.worldTick(f);
        assert.equal(feature.shown(f), false);
      }
      await type(f, 1739);
      assert.deepEqual([feature.shown(f), main(f)], [false, undefined]);
    }
  });
}

test("the coffer shows its box after the PIN's message, the keypad's close, the inventory and the sound, and Continue brings its menu", async (t) => {
  // rsprox 428 t1614-1621: no coins carried here, so the box is the one without a menu; with 1,000 coins the menu follows.
  const feature = FEATURES["the Last Man Standing coffer"], f = actor(t, feature), order = [];
  f.player.getInventory().add(new h.core.Item(995, 5000), false);
  await click(f, feature);
  for (const [target, name, record] of [[f.player, "sendMessage", (text) => text], [f.sender, "closeSubInterface", (uid) => uid],
    [f.sender, "mountSubInterface", (_, id) => id], [f.sender, "sendSoundEffect", (id) => id]]) {
    const original = target[name];
    t.mock.method(target, name, function (...args) { order.push(record(...args)); return original.apply(this, args); });
  }
  h.worldTick(f);
  await type(f, 1739);
  assert.deepEqual(order.filter((value) => ["You have correctly entered your PIN.", MAIN, 149, 2274].includes(value)),
    ["You have correctly entered your PIN.", MAIN, 149, 2274]);
  assert.equal(h.shown(f).text, "The coffer is empty.");
  await h.continueLine(f);
  assert.deepEqual([h.shown(f).title, h.shown(f).text], ["Coffer (Empty)", "Deposit money.|Cancel."]);
});

test("coins go into the money bag without the PIN, and come out once it is entered", async (t) => {
  const feature = FEATURES["a withdrawal from the servant's money bag"], f = actor(t, feature);
  const coins = () => [f.house.save.servantMoney, f.player.getInventory().getAmount(995)];
  f.player.getInventory().add(new h.core.Item(995, 1000), false);
  moneyBag(f);
  await h.choose(f, "Deposit coins");
  const text = async (value) => { await f.connection.dispatch([{ type: "dialogue_input", value }]); f.connection.processTurnPackets(); };
  await text("1000");
  assert.deepEqual([coins(), titles(f)], [[6000, 0], []]);
  await click(f, feature);
  await type(f, 1739);
  await text("2500");
  assert.deepEqual(coins(), [3500, 2500]);
});

test("the shipwright's talk asks for the PIN before the Boat Emporium too", async (t) => {
  const feature = FEATURES["Buy-boat"], f = actor(t, feature), sam = h.spawn(f, 15363, [3024, 3204, 0]);
  const event = { player: f.player, npc: sam, definition: sam.getCurrentDefinition(f.player), action: "open_interface", target: "Boat Emporium" };
  for (let i = 0; i < 10 && f.player.busy(); i++) h.worldTick(f);
  h.PM.emitCustomEvent("npc-dialogue:action", event);
  assert.equal(event.handled, true);
  h.worldTick(f); h.worldTick(f);
  assert.deepEqual([main(f), titles(f)], [KEYPAD, ["Boat Emporium"]]);
  await type(f, 1739);
  assert.equal(main(f), OMNISHOP);
});
