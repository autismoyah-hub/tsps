// Run after `yarn build`: node --test tests/regicide-bomb.test.cjs
// Regicide's barrel bomb (regicide/Bomb.Regicide.js, Still.Regicide.js) against the user's capture "Regicide"
// (rev 243.1): coal tar, sulphur, quicklime, grinding, mixing, the Big Book of Bangs and the still. Real packets,
// real plugins, cache and map.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const BITS = "quest.regicide.varp329";
const AT = { swamp: [2262, 3128, 0], still: [2928, 3212, 0], furnace: [2975, 3369, 0], camp: [2192, 3148, 0] };
const LOC = { TAR: [3975, 2263, 3127], SULPHUR: [3963, 2261, 3130], STILL: [4026, 2927, 3212], FURNACE: [24009, 2976, 3368],
  SMALL_FURNACE: [3994, 2193, 3146] };
const ITEM = { BARREL: 3216, TAR: 3220, NAPHTHA: 3221, MIX_SULPHUR: 3222, MIX_QUICKLIME: 3223, BOMB: 3218, FUSED: 3219,
  SULPHUR: 3209, SULPHUR_DUST: 3215, LIMESTONE: 3211, QUICKLIME: 3213, QUICKLIME_DUST: 3214, CLOTH: 3224, BOOK: 3230,
  POT: 1931, PESTLE: 233, COAL: 453, LEATHER_GLOVES: 1059 };
const STILL = { COAL: 119, PRESSURE_DOWN: 128, PRESSURE_UP: 129, TAR_DOWN: 130, TAR_UP: 131, CLOSE: 167 };
let core;

before(async () => {
  h.key = "regicide";
  await h.setup(Object.values(AT).map(([x, y]) => [x, y]));
  core = h.core;
});
after(() => h.teardown());

function actor(t, where, { stage = 11, items = [], bits = 0 } = {}) {
  return h.actor(t, { stage, at: AT[where], items, done: ["underground_pass"], attributes: { [BITS]: bits } });
}
const slot = (f, id) => f.player.getInventory().getItems().findIndex((item) => item && item.getId() === id);
const count = (f, id) => f.player.getInventory().getAmount(id);
const texts = (f, from = 0) => f.messages.slice(from).map((m) => m.text).filter((text) => !/new music track/.test(text));
const bit = (f, b) => ((Number(f.player.getAttribute(BITS)) | 0) >>> b) & 1;
const sounds = (f, from = 0) => f.calls.slice(from).filter((c) => c.name === "sendSoundEffect").map((c) => c.args[0]);
const box = (f) => {
  const current = f.player.getDialogueManager().getCurrent();
  return current && { item: current.itemId ?? current.getItemId?.(), text: current.getText?.() };
};
async function useOnItem(f, used, target) {
  await h.dispatch(f, { type: "inventory_use_on", slot: slot(f, used), itemId: used, target: { kind: "inventory", slot: slot(f, target) } });
}
async function useOnLoc(f, used, [id, x, y]) {
  await h.dispatch(f, { type: "inventory_use_on", slot: slot(f, used), itemId: used, target: { kind: "loc", id, x, y } });
  for (let i = 0; i < 10 && f.player.getMovementQueue().hasRoute?.(); i++) h.tick(f);
}
async function click(f, [id, x, y]) {
  await h.dispatch(f, { type: "object_option", id, x, y, clickType: 1 });
}
const varp = (f, id) => f.calls.filter((c) => c.name === "sendConfig" && c.args[0] === id).map((c) => c.args[1]);
async function button(f, child) {
  await f.connection.dispatch([{ type: "widget_action", widgetId: (286 << 16) | child, groupId: 286, childId: child, buttonNum: 1, opId: 1, slot: -1, itemId: -1 }]);
  h.tick(f);
}

test("coal tar fills an empty barrel (t2091-t2095); without one it is refused", async (t) => {
  const f = actor(t, "swamp", { items: [ITEM.BARREL] });
  await click(f, LOC.TAR);
  h.ticks(f, 3);
  assert.equal(count(f, ITEM.BARREL), 0);
  assert.equal(count(f, ITEM.TAR), 1);
  assert.deepEqual(box(f), { item: ITEM.TAR, text: "You fill the barrel with coal tar." });
  assert.ok(f.animations.some((a) => a.id === 827), "human_pickupfloor");
  const empty = actor(t, "swamp");
  await click(empty, LOC.TAR);
  h.ticks(empty, 3);
  assert.equal(count(empty, ITEM.TAR), 0);
  assert.ok(texts(empty).includes("I need something to hold the coal tar."));
});

test("the sulphur formation gives one at each click, on the tick it is answered (rsprox.net 2968 t2009-t2134)", async (t) => {
  const f = actor(t, "swamp");
  await click(f, LOC.SULPHUR);
  for (let i = 0; i < 6 && f.player.getMovementQueue().hasRoute?.(); i++) h.tick(f);
  h.tick(f);
  assert.equal(count(f, ITEM.SULPHUR), 1, "no wait");
  assert.deepEqual(box(f), { item: ITEM.SULPHUR, text: "You break off a piece of the formation." });
  for (let i = 2; i <= 4; i++) {
    await f.connection.dispatch([{ type: "object_option", id: LOC.SULPHUR[0], x: LOC.SULPHUR[1], y: LOC.SULPHUR[2], clickType: 1 }]);
    h.tick(f);
    assert.equal(count(f, ITEM.SULPHUR), i, `click ${i}`);
  }
  assert.deepEqual(f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === 12393), [], "no busy");
});

test("sulphur with a full pack: the same box, and the piece lies under the player (rsprox.net 2968 t2134)", async (t) => {
  const f = actor(t, "swamp", { items: Array(28).fill(ITEM.POT) });
  const piles = () => core.World.getItems().filter((item) => item.getItem().getId() === ITEM.SULPHUR);
  await click(f, LOC.SULPHUR);
  for (let i = 0; i < 8 && !h.shown(f); i++) h.tick(f);
  assert.deepEqual(box(f), { item: ITEM.SULPHUR, text: "You break off a piece of the formation." });
  assert.equal(count(f, ITEM.SULPHUR), 0);
  const dropped = piles();
  t.after(() => { for (const pile of dropped) core.ItemOnGroundManager.deregister(pile); });
  assert.equal(dropped.length, 1);
  assert.ok(dropped[0].getPosition().equals(f.player.getLocation()));
  assert.equal(texts(f).includes("You don't have enough inventory space."), false);
});

test("four clicks on the sulphur in one tick give one (rsprox.net 2968 t2131)", async (t) => {
  const f = actor(t, "swamp");
  await click(f, LOC.SULPHUR);
  for (let i = 0; i < 8 && !h.shown(f); i++) h.tick(f);
  assert.equal(count(f, ITEM.SULPHUR), 1);
  const [id, x, y] = LOC.SULPHUR;
  f.connection.turnPackets.push(...Array.from({ length: 4 }, () => ({ type: "object_option", id, x, y, clickType: 1 })));
  h.ticks(f, 3);
  assert.equal(count(f, ITEM.SULPHUR), 2);
});

test("limestone in a furnace: quicklime in its slot three ticks on (t2409-t2412); gloves spare the burn", async (t) => {
  const f = actor(t, "furnace", { items: [ITEM.POT, ITEM.LIMESTONE] });
  f.player.getEquipment().setItem(core.Equipment.HANDS_SLOT, new core.Item(ITEM.LEATHER_GLOVES, 1));
  const at = slot(f, ITEM.LIMESTONE);
  const from = f.messages.length;
  await useOnLoc(f, ITEM.LIMESTONE, LOC.FURNACE);
  h.ticks(f, 6);
  assert.deepEqual(texts(f, from), ["You put the limestone in the furnace.", "You retrieve a block of quicklime."]);
  assert.equal(slot(f, ITEM.QUICKLIME), at);
  assert.ok(sounds(f).includes(2725) && sounds(f).includes(2412), "furnace, then sizzle");
  assert.equal(f.player.getHitpoints(), f.player.getSkillManager().getMaxLevel(core.Skill.HITPOINTS));

  const bare = actor(t, "furnace", { items: [ITEM.LIMESTONE] });
  const hp = bare.player.getHitpoints();
  await useOnLoc(bare, ITEM.LIMESTONE, LOC.FURNACE);
  for (let i = 0; i < 8; i++) { h.tick(bare); bare.player.getCombat().getHitQueue().process(core.World.processCycle); }
  assert.equal(count(bare, ITEM.QUICKLIME), 1);
  assert.equal(bare.player.getHitpoints(), hp - 8, "Wiki: 8 damage without gloves");
});

test("grinding: quicklime into a pot, sulphur one every two ticks (t2458-t2468); no pot spills it", async (t) => {
  const f = actor(t, "swamp", { items: [ITEM.PESTLE, ITEM.QUICKLIME, ITEM.POT, ITEM.SULPHUR, ITEM.SULPHUR] });
  const at = slot(f, ITEM.QUICKLIME);
  await useOnItem(f, ITEM.PESTLE, ITEM.QUICKLIME);
  assert.equal(slot(f, ITEM.QUICKLIME_DUST), at);
  assert.equal(count(f, ITEM.POT), 0);
  assert.equal(f.messages.at(-1).text, "You grind the quicklime to dust and store it in a pot.");
  assert.equal(f.messages.at(-1).type, core.ChatType.SPAM);
  await useOnItem(f, ITEM.PESTLE, ITEM.SULPHUR);
  h.ticks(f, 6);
  assert.equal(count(f, ITEM.SULPHUR), 0);
  assert.equal(count(f, ITEM.SULPHUR_DUST), 2);
  assert.equal(texts(f).filter((text) => text === "You grind the sulphur to dust.").length, 2);

  const spill = actor(t, "swamp", { items: [ITEM.PESTLE, ITEM.QUICKLIME] });
  await useOnItem(spill, ITEM.PESTLE, ITEM.QUICKLIME);
  h.ticks(spill, 2);
  assert.equal(count(spill, ITEM.QUICKLIME), 0, "Wiki: spilled on the ground");
  assert.equal(count(spill, ITEM.QUICKLIME_DUST), 0);
  assert.ok(texts(spill).some((text) => text.startsWith("You burn yourself on the caustic dust")));
});

test("mixing in either order, then the cloth fuse (t2818, t2822, t3217)", async (t) => {
  const f = actor(t, "swamp", { items: [ITEM.NAPHTHA, ITEM.QUICKLIME_DUST, ITEM.SULPHUR_DUST, ITEM.CLOTH] });
  const at = slot(f, ITEM.NAPHTHA);
  await useOnItem(f, ITEM.QUICKLIME_DUST, ITEM.NAPHTHA);
  assert.equal(slot(f, ITEM.MIX_QUICKLIME), at);
  await useOnItem(f, ITEM.SULPHUR_DUST, ITEM.MIX_QUICKLIME);
  assert.equal(slot(f, ITEM.BOMB), at);
  assert.deepEqual(texts(f).slice(-2), ["You mix the sulphur dust into the naphtha and seal the barrel.", "Now you just need to make a fuse for it."]);
  await useOnItem(f, ITEM.CLOTH, ITEM.BOMB);
  assert.equal(slot(f, ITEM.FUSED), at);
  assert.equal(count(f, ITEM.CLOTH), 0);

  const other = actor(t, "swamp", { items: [ITEM.NAPHTHA, ITEM.QUICKLIME_DUST, ITEM.SULPHUR_DUST] });
  await useOnItem(other, ITEM.NAPHTHA, ITEM.SULPHUR_DUST);
  assert.equal(count(other, ITEM.MIX_SULPHUR), 1);
  await useOnItem(other, ITEM.QUICKLIME_DUST, ITEM.MIX_SULPHUR);
  assert.equal(count(other, ITEM.BOMB), 1);
  assert.equal(texts(other).at(-2), "You mix the quicklime dust into the naphtha and seal the barrel.");
});

test("each mix takes both slots and lands in the first free one (rsprox.com 8085 t3916, t3922)", async (t) => {
  const f = actor(t, "swamp");
  const inventory = f.player.getInventory();
  const put = (at, id) => inventory.set(at, new core.Item(id, 1));
  for (let i = 0; i < 12; i++) if (i !== 5) put(i, ITEM.COAL);
  put(8, ITEM.QUICKLIME_DUST);
  put(9, ITEM.SULPHUR_DUST);
  put(11, ITEM.NAPHTHA);
  await useOnItem(f, ITEM.QUICKLIME_DUST, ITEM.NAPHTHA);
  assert.equal(slot(f, ITEM.MIX_QUICKLIME), 5);
  assert.deepEqual([8, 11].map((at) => inventory.getItems()[at]?.getId?.() ?? -1), [-1, -1]);
  await useOnItem(f, ITEM.SULPHUR_DUST, ITEM.MIX_QUICKLIME);
  assert.equal(slot(f, ITEM.BOMB), 5);
  assert.equal(inventory.getItems()[9]?.getId?.() ?? -1, -1);
  assert.equal(count(f, ITEM.POT), 0);
});

test("mixing with a full pack keeps the bomb in it", async (t) => {
  const f = actor(t, "swamp", { items: [ITEM.NAPHTHA, ITEM.QUICKLIME_DUST, ...Array(26).fill(ITEM.POT)] });
  await useOnItem(f, ITEM.QUICKLIME_DUST, ITEM.NAPHTHA);
  assert.equal(count(f, ITEM.MIX_QUICKLIME), 1);
});

test("Read on the Big Book of Bangs sets regicide_read_book and opens the book (t2248)", async (t) => {
  const f = actor(t, "swamp", { items: [ITEM.BOOK] });
  await h.dispatch(f, { type: "inventory_action", slot: slot(f, ITEM.BOOK), itemId: ITEM.BOOK, option: "Read" });
  assert.equal(bit(f, 15), 1);
  assert.ok(f.animations.some((a) => a.id === 1350), "human_readbook");
  assert.ok(f.calls.some((c) => c.name === "sendString" && /Big Book of Bangs/.test(String(c.args[0]))), "the title");
});

test("closing the still on the tick its bar fills still pays out the naphtha", async (t) => {
  const coal = Array(20).fill(ITEM.COAL);
  const f = actor(t, "still", { items: [ITEM.TAR, ...coal] });
  await useOnLoc(f, ITEM.TAR, LOC.STILL);
  await button(f, STILL.TAR_UP);
  await button(f, STILL.TAR_UP);
  for (let i = 0; i < 8 && ((varp(f, 331).at(-1) & 0x1fff) < (1 << 8)); i++) h.tick(f);
  await button(f, STILL.PRESSURE_UP);
  for (let i = 0, quiet = 0; i < 240 && !varp(f, 330).includes(26); i++, quiet++) {
    const heat = Math.log2((varp(f, 331).at(-1) >>> 13) & 0x1fff);
    if (heat <= 5 && quiet >= 4 && count(f, ITEM.COAL) > 0) { await button(f, STILL.COAL); quiet = 0; }
    h.tick(f);
  }
  assert.ok(varp(f, 330).includes(26), "the bar is full");
  await f.connection.dispatch([{ type: "interface_close" }]);
  h.ticks(f, 2);
  assert.equal(count(f, ITEM.NAPHTHA), 1);
  assert.equal(count(f, ITEM.BARREL), 0);
});

test("the still: tar in, pressure and heat, naphtha out once full (t2611-t2804)", async (t) => {
  const coal = Array(20).fill(ITEM.COAL);
  const f = actor(t, "still", { items: [ITEM.TAR, ...coal] });
  const Still = require("../plugins/quests/regicide/Still.Regicide");
  await click(f, LOC.STILL);
  assert.ok(texts(f).includes("You need to fill the still before using it."));
  await useOnLoc(f, ITEM.TAR, LOC.STILL);
  assert.ok(texts(f).includes("You add the coal tar to the still."));
  assert.equal(count(f, ITEM.TAR), 0);
  assert.equal(count(f, ITEM.BARREL), 1);
  assert.equal(bit(f, 4), 1, "regicide_had_tar");
  assert.equal(varp(f, 331).at(-1), Still.RESET);
  // Afterburner with the valve closed: +2 a step (t2647-t2655), then past 12 it resets (t2657).
  await button(f, STILL.TAR_UP);
  await button(f, STILL.TAR_UP);
  h.ticks(f, 13);
  assert.ok(sounds(f).includes(1367), "pressure_toohigh");
  assert.equal(varp(f, 331).at(-1) & 0x1fff, 1 << 0, "the needle is back at 0");
  assert.equal(bit(f, 4), 1, "the tar is kept");
  // Run it properly: afterburner to 8, valve to controlled, coal in.
  await button(f, STILL.TAR_UP);
  await button(f, STILL.TAR_UP);
  for (let i = 0; i < 8 && ((varp(f, 331).at(-1) & 0x1fff) < (1 << 8)); i++) h.tick(f);
  await button(f, STILL.PRESSURE_UP);
  // One coal at a time once the heat has settled at 5 or below, as the capture's runs feed it (8 and 5 coal).
  for (let i = 0, quiet = 0; i < 120 && !varp(f, 330).includes(26); i++, quiet++) {
    const heat = Math.log2((varp(f, 331).at(-1) >>> 13) & 0x1fff);
    if (heat <= 5 && quiet >= 4 && count(f, ITEM.COAL) > 0) { await button(f, STILL.COAL); quiet = 0; }
    h.ticks(f, 2);
  }
  assert.ok(varp(f, 330).includes(26), `progress full: ${varp(f, 330)}`);
  h.ticks(f, 3);
  assert.equal(varp(f, 331).at(-1), Still.RESET, "t2787: the dials reset");
  const firstFree = f.player.getInventory().getItems().findIndex((item) => !item || item.getId() <= 0);
  // The close button is buttonType 3: the client sends close_modal (t2804).
  await f.connection.dispatch([{ type: "interface_close" }]);
  h.ticks(f, 2);
  assert.equal(count(f, ITEM.NAPHTHA), 1);
  assert.equal(count(f, ITEM.BARREL), 0);
  assert.equal(slot(f, ITEM.NAPHTHA), firstFree, "t2804/t2895: the first free slot, not the barrel's");
  assert.equal(bit(f, 4), 0);
  assert.equal(f.player.getPacketSender().varps.get(330), 0, "sent within the close");
  assert.deepEqual(box(f), { item: ITEM.NAPHTHA, text: "You get a barrel of naphtha from the still." });
});

test("Tyras Camp's small furnace makes quicklime too (Wiki: Furnace, Locations)", async (t) => {
  const f = actor(t, "camp", { items: [ITEM.LIMESTONE] });
  f.player.getEquipment().setItem(core.Equipment.HANDS_SLOT, new core.Item(ITEM.LEATHER_GLOVES, 1));
  await useOnLoc(f, ITEM.LIMESTONE, LOC.SMALL_FURNACE);
  h.ticks(f, 6);
  assert.equal(count(f, ITEM.QUICKLIME), 1);
});
