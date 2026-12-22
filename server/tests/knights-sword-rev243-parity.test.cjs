// From server/: node --test tests/knights-sword-rev243-parity.test.cjs (after yarn build).
// The Knight's Sword against rsprox.com ae760e45 (rev 241): Reldo's opening before Shield of Arrav (ticks 5773-5782), Sir
// Vyvin's cupboard (6163-6165) and the scroll (6819).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { ItemIdentifiers: I } = require("../dist/util/ItemIdentifiers");

const RELDO = 4243;
const RELDO_MET = 11509;
const CLOSED = 2271, OPEN = 2272;
const CUPBOARD = [2984, 3336, 2];
const MENU = "I'm in search of a quest.|What do you know about the Imcando dwarves?|Do you have anything to trade?|I'd better get going.";

before(() => { h.key = "the_knights_sword"; return h.setup([[3210, 3492], [2984, 3336]]); });
after(() => h.teardown());

const talkToReldo = (t, options = {}) => {
  const f = h.actor(t, { done: [], stage: 1, at: [3210, 3493, 0], ...options });
  return [f, h.spawn(f, RELDO, [3210, 3494, 0])];
};
const met = (f) => f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === RELDO_MET && c.args[1] === 1).map((c) => c.tick);

test("a first meeting with Reldo plays his introduction, then the menu with the dwarves second", async (t) => {
  const [f, reldo] = talkToReldo(t);
  const said = await h.converse(f, () => h.talk(f, reldo), ["What do you know about the Imcando dwarves?"]);
  assert.deepEqual(said.slice(0, 9), [
    "Reldo: Hello, stranger.",
    `PLAYER: Hello there! The name's ${f.player.getDisplayName()}. Who are you?`,
    "Reldo: My name is Reldo. I'm the palace librarian.",
    "PLAYER: Ah, that explains why you're in the library then.",
    "Reldo: Well, truth be told, I would probably be here even if it wasn't where I worked. I very much like reading, not to mention sharing what I learn with all who are interested.",
    "PLAYER: Sounds like a very noble goal!",
    `MENU[Select an option]: ${MENU}`,
    "PLAYER: What do you know about the Imcando dwarves?",
    "Reldo: The Imcando dwarves, you say? Let's see...",
  ]);
  const noble = f.said.find((line) => line.text === "Sounds like a very noble goal!").tick;
  assert.equal(met(f)[0], noble, "tick 5778: reldo_met as the line opens");
  assert.equal(h.stage(f), 2, "the answer moves the quest on");
});

test("a second talk greets the player by name and keeps the dwarves in the menu", async (t) => {
  const [f, reldo] = talkToReldo(t, { attributes: { "shield-of-arrav.reldo-met": true } });
  const said = await h.converse(f, () => h.talk(f, reldo));
  assert.deepEqual(said, [`Reldo: Hello there, ${f.player.getDisplayName()}.`, `MENU[Select an option]: ${MENU}`]);
});

test("Shield of Arrav can still be started from that menu", async (t) => {
  const [f, reldo] = talkToReldo(t);
  await h.converse(f, () => h.talk(f, reldo), ["I'm in search of a quest.", "Yes."]);
  const arrav = h.quest("shield_of_arrav");
  assert.equal(arrav.getStage(f.player), 1);
  assert.equal(h.stage(f), 1);
  // Under way, the question still has its answer.
  const said = await h.converse(f, () => h.talk(f, reldo), ["What do you know about the Imcando dwarves?"]);
  assert.ok(said.includes("Reldo: The Imcando dwarves, you say? Let's see..."), JSON.stringify(said));
  assert.equal(h.stage(f), 2);
});

test("without the quest's first stage Reldo's menu has no dwarves", async (t) => {
  const [f, reldo] = talkToReldo(t, { stage: 0 });
  const said = await h.converse(f, () => h.talk(f, reldo));
  assert.equal(said.at(-1), "MENU[Select an option]: I'm in search of a quest.|Do you have anything to trade?|I'd better get going.");
});

const cupboard = () => h.core.MapObjects.getObjectsAt(new h.core.Location(...CUPBOARD), null).map((o) => o.getId()).filter((id) => id === CLOSED || id === OPEN);

test("the cupboard animates and sounds on the click and opens a tick later, once for two players", async (t) => {
  const f = h.actor(t, { done: [], stage: 5, at: [2984, 3335, 2] });
  const other = h.actor(t, { done: [], stage: 5, at: [2984, 3335, 2] });
  t.after(() => {
    const open = h.core.MapObjects.get(OPEN, new h.core.Location(...CUPBOARD), null);
    if (open) h.core.ObjectManager.deregister(open, true);
  });
  assert.deepEqual(cupboard(), [CLOSED]);
  const click = { type: "object_option", id: CLOSED, x: 2984, y: 3336, clickType: 1 };
  h.ticks(f, 2); h.ticks(other, 2);
  await f.connection.dispatch([click]);
  await other.connection.dispatch([click]);
  for (let i = 0; i < 5 && !f.animations.length; i++) h.tick(f);
  assert.equal(f.animations.at(-1)?.id, 536);
  assert.deepEqual(f.calls.filter((c) => /Sound/.test(c.name)).map((c) => c.args[0]), [58]);
  assert.deepEqual(cupboard(), [CLOSED], "tick 6163");
  h.tick(f);
  assert.deepEqual(cupboard(), [OPEN], "tick 6164");
  h.ticks(other, 3);
  assert.deepEqual(cupboard(), [OPEN]);
});

test("the scroll shows the sword at zoom 400", (t) => {
  const f = h.actor(t, { done: [], stage: 6, at: [2984, 3335, 2] });
  h.quest().complete(f.player);
  h.tick(f);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendItemOnInterfaces" && c.args[0] === ((153 << 16) | 5)).map((c) => c.args.slice(1, 3)), [[I.BLURITE_SWORD, 400]]);
});
