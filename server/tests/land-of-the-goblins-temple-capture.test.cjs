// Run after `yarn build`: node --test tests/land-of-the-goblins-temple-capture.test.cjs
// Land of the Goblins from the goblin potion to the six priests, from rsprox 1694 (revision 226, the whole quest) and 1702
// (revision 226, the potion after the quest). Real packets, real plugins, cache and map. Ticks are
// counted from the player's arrival at what they clicked, as in the recordings.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const MAGE = 14, GOBLIN = 18, TEMPLE = 20, KEYS = 34;
const BUSH = 43158, CRATE = 43085;
const BERRIES = 26569, TOADFLAX_UNF = 3002, POTION_3 = 26583, POTION_1 = 26587;
const TRIBE_KEYS = [26574, 26576, 26575, 26571, 26572, 26573];
const EEL = 3379, WHITEFISH = 26579;
const WHITE_PRIEST = 11309, YELLOW_GUARD = 11321, PICKPOCKET = 3;
const FORM = 13612;
const TYPE_BUTTON = { 2: 15, 3: 18, 4: 21 }, CONFIRM = 30, BODY_WIDGET = 19;
let core;

before(async () => {
  h.key = "land_of_the_goblins";
  await h.setup([[2922, 3326], [3744, 4320], [2636, 3444]]);
  core = h.core;
});
after(() => h.teardown());

function actor(t, options) {
  const f = h.actor(t, { done: [], ...options, attributes: { "land-of-the-goblins:migration": 3, ...options.attributes } });
  h.tick(f);
  return f;
}
const at = (mobile) => [mobile.getLocation().getX(), mobile.getLocation().getY()];
const own = (f, id) => [...core.World.getNpcs()].filter((npc) => npc?.getOwner?.() === f.player && npc.getId() === id);
const count = (f, id) => f.player.getInventory().getAmount(id);
const slotOf = (f, id) => f.player.getInventory().getItems().findIndex((item) => item?.getId() === id);
const varbit = (f, id) => f.player.getPacketSender().getVarbit(id);
const spam = (f) => f.messages.filter((message) => message.type === core.ChatType.SPAM).map((message) => message.text);
const tickOf = (list, match) => list.find(match)?.tick;
const animatedAt = (f, id) => tickOf(f.animations, (entry) => entry.id === id);

async function use(f, item, on) {
  await f.connection.dispatch([{
    type: "inventory_use_on", slot: slotOf(f, item), itemId: item, target: { kind: "inventory", slot: slotOf(f, on), itemId: on },
  }]);
  h.tick(f);
}
/** Clicks an object and returns the tick the player reached `tile`. */
async function click(f, id, [x, y], tile) {
  await f.connection.dispatch([{ type: "object_option", id, x, y, clickType: 1 }]);
  for (let i = 0; i < 20; i++) {
    h.tick(f);
    if (at(f.player).join() === tile.join()) return f.tick;
  }
  assert.fail(`never reached ${tile}; stands at ${at(f.player)}`);
}
function until(f, done, limit = 30) {
  for (let i = 0; i < limit && !done(); i++) h.tick(f);
  assert.ok(done(), `not within ${limit} ticks; shown: ${JSON.stringify(h.shown(f))}`);
  return f.tick;
}

test("the berries take three ticks to pick, and the mix gives three doses and Herblore XP", async (t) => {
  const f = actor(t, { stage: MAGE, at: [2922, 3323, 0], items: [TOADFLAX_UNF] });
  const arrived = await click(f, BUSH, [2922, 3326], [2922, 3325]);
  until(f, () => count(f, BERRIES) === 1);
  assert.equal(animatedAt(f, 2282) - arrived, 2, "the picking animation");
  assert.equal(f.tick - arrived, 3, "the berries");
  assert.deepEqual(spam(f), ["You pick some pharmakos berries from the bush."]);

  const xp = f.player.getSkillManager().getExperience(core.Skill.HERBLORE);
  await use(f, BERRIES, TOADFLAX_UNF);
  until(f, () => count(f, POTION_3) === 1);
  assert.equal(count(f, BERRIES) + count(f, TOADFLAX_UNF), 0);
  assert.ok(f.player.getSkillManager().getExperience(core.Skill.HERBLORE) > xp);
  assert.equal(spam(f).at(-1), "You mix the pharmakos berries into your potion.");
});

test("the potion: bare of equipment, the doses in spam, and the goblin's own effects", async (t) => {
  const f = actor(t, { stage: MAGE + 2, at: [2922, 3320, 0], items: [POTION_3] });
  const equipment = f.player.getEquipment();
  equipment.setItem(core.Equipment.WEAPON_SLOT, new core.Item(core.ItemIdentifiers.BRONZE_DAGGER, 1));
  const drink = async () => {
    const slot = f.player.getInventory().getItems().findIndex((item) => item && [POTION_3, POTION_3 + 2, POTION_1].includes(item.getId()));
    await f.connection.dispatch([{ type: "inventory_action", slot, itemId: f.player.getInventory().getItems()[slot].getId(), widgetId: 3214, option: "Drink" }]);
    h.tick(f);
  };
  await drink();
  assert.equal(h.shown(f).text, "You must unequip all of your items before transforming into a goblin so that they don't get damaged.");
  await h.continueLine(f);
  equipment.setItem(core.Equipment.WEAPON_SLOT, new core.Item(-1, 0));

  const graphics = [];
  const show = f.player.performGraphic.bind(f.player);
  f.player.performGraphic = (graphic) => { graphics.push(graphic.getId()); return show(graphic); };
  const confirm = async (type) => {
    await drink();
    h.PM.emitInterfaceActionClick({ player: f.player, buttonId: (739 << 16) | TYPE_BUTTON[type], action: 0 });
    h.PM.emitInterfaceActionClick({ player: f.player, buttonId: (739 << 16) | CONFIRM, action: 0 });
    h.tick(f);
  };
  await confirm(4);
  assert.deepEqual(spam(f), ["You drink some of your goblin transmogrification potion.", "You have 2 doses of potion left."]);
  assert.deepEqual(graphics, [2039]);
  assert.equal(h.stage(f), GOBLIN);
  assert.equal(varbit(f, FORM), 1);
  await confirm(3);
  assert.equal(spam(f).at(-1), "You have 1 dose of potion left.");
  await confirm(2);
  assert.equal(spam(f).at(-1), "You have finished your potion.");
  assert.deepEqual(graphics, [2039, 2038, 2037]);
  assert.equal(count(f, core.ItemIdentifiers.VIAL), 1);
});

test("goblin mail takes a dye in its slot, dyed mail too", async (t) => {
  const { GOBLIN_MAIL, BLACK_DYE, PURPLE_DYE, BLACK_GOBLIN_MAIL, PURPLE_GOBLIN_MAIL } = core.ItemIdentifiers;
  const f = actor(t, { stage: TEMPLE, at: [3744, 4310, 0], items: [BLACK_DYE, GOBLIN_MAIL, PURPLE_DYE] });
  await use(f, BLACK_DYE, GOBLIN_MAIL);
  assert.equal(slotOf(f, BLACK_GOBLIN_MAIL), 1);
  assert.equal(f.messages.at(-1).text, "You dye the goblin mail black.");
  await use(f, PURPLE_DYE, BLACK_GOBLIN_MAIL);
  assert.equal(slotOf(f, PURPLE_GOBLIN_MAIL), 1);
  assert.equal(f.messages.at(-1).text, "You dye the goblin mail purple.");
  assert.equal(count(f, BLACK_DYE) + count(f, PURPLE_DYE), 0);
});

test("the crate shows the sphere in a box", async (t) => {
  const f = actor(t, { stage: TEMPLE, at: [3757, 4339, 0] });
  const arrived = await click(f, CRATE, [3757, 4342], [3757, 4341]);
  until(f, () => h.shown(f));
  assert.equal(f.tick - arrived, 2);
  assert.deepEqual(h.shown(f).text, "You find one of Oldak's moving-over-distance spheres in the crate.");
  assert.equal(animatedAt(f, 9293), f.tick);
});

test("a priest's key comes a tick after the attempt", async (t) => {
  const f = actor(t, { stage: KEYS, at: [3726, 4316, 0] });
  const [priest] = own(f, WHITE_PRIEST);
  await f.connection.dispatch([{ type: "npc_option", index: priest.getIndex(), clickType: PICKPOCKET }]);
  until(f, () => spam(f).length === 1);
  assert.equal(count(f, TRIBE_KEYS[0]), 0);
  h.tick(f);
  assert.deepEqual(spam(f), ["You attempt to pick the priest's pocket.", "You pick the priest's pocket."]);
  assert.equal(count(f, TRIBE_KEYS[0]), 1);
  assert.equal(animatedAt(f, 9291), f.tick);
});

test("taking the tribe's mail off in its enclave gets the player thrown out", async (t) => {
  const f = actor(t, { stage: KEYS, at: [3736, 4328, 0] });
  const mail = new core.Item(core.ItemIdentifiers.YELLOW_GOBLIN_MAIL, 1);
  f.player.getEquipment().setItem(core.Equipment.BODY_SLOT, mail);
  const [guard] = own(f, YELLOW_GUARD);
  const said = await h.converse(f, () => h.talk(f, guard));
  assert.ok(said.every((line) => !line.includes("[tribe name]")), said.join("\n"));
  until(f, () => at(f.player).join() === "3734,4330");
  h.ticks(f, 2);
  await f.connection.dispatch([{ type: "widget_action", widgetId: (387 << 16) | BODY_WIDGET, groupId: 387, childId: BODY_WIDGET, buttonNum: 1, itemId: mail.getId(), slot: -1 }]);
  h.tick(f);
  const off = f.tick;
  assert.equal(count(f, mail.getId()), 1, "the mail is off");
  until(f, () => at(f.player).join() === "3736,4328");
  assert.equal(f.tick - off, 3, "off at 1748, outside at 1751");
  h.tick(f);
  assert.equal(h.shown(f).text, "You are thrown out of the Yurkolgokh enclave.");
});

test("after the contest a slimy eel on Bait catches the whitefish", async (t) => {
  const f = actor(t, { stage: KEYS, at: [2639, 3444, 0], done: ["fishing_contest"], items: [core.ItemIdentifiers.FISHING_ROD, EEL, EEL] });
  const spot = h.spawn(f, 4080, [2637, 3444, 0]);
  await f.connection.dispatch([{ type: "npc_option", index: spot.getIndex(), clickType: 1 }]);
  until(f, () => animatedAt(f, 622) !== undefined);
  await f.connection.dispatch([{ type: "npc_option", index: spot.getIndex(), clickType: 1 }]);
  until(f, () => f.animations.filter((entry) => entry.id === 622).length === 2);
  const cast = f.tick;
  until(f, () => count(f, WHITEFISH) === 1);
  assert.equal(f.tick - cast, 3, "a second click casts again");
  assert.equal(f.messages.at(-1).text, "You catch a Hemenster Whitefish.");
  h.ticks(f, 5);
  assert.deepEqual([count(f, WHITEFISH), count(f, EEL)], [1, 1]);
});
