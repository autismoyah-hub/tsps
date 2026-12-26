// Run after `yarn build`: node --test tests/wanted-lost-items.test.cjs
// Wanted!'s CommOrb and Solus's hat are replaced only when the player has none (carried, worn, banked, in a grave, at Death's Office or on
// the ground as their own), and what is handed to a full pack is kept for later. Ours: no public recording loses either.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const W = require("./helpers/wanted-scenes.cjs");
const { h, S, TALKS, ASK, HAT, COMMORB, FILLER, STOPS, Scenes, begin, answer, scanned, finale, owned, kill, orb, pack, packet, slotOf } = W;
const { logout } = require("./helpers/tears-of-guthix-interrupts.cjs");
const { amountAnywhere } = require("../plugins/quests/OwnedItems.Quests");

before(W.setup);
after(() => h.teardown());

const bank = (f, id) => f.player.getBank(0).add(new h.core.Item(id, 1), false);
const drop = (f, id) => h.core.ItemOnGroundManager.registerNonGlobal(f.player, new h.core.Item(id, 1), f.player.getLocation().clone());
/** Where the gravestones keep them (Storage.Gravestones.js). */
const grave = (f, id) => f.player.setAttribute("gravestones:grave", { x: 3222, y: 3218, z: 0, items: [{ id, amount: 1 }] });
const office = (f, id) => f.player.setAttribute("gravestones:office", [{ id, amount: 1, meta: null }]);
const PLACES = { "the bank": bank, "the ground": drop, "their grave": grave, "Death's Office": office };
const count = (f, id) => f.player.getInventory().getAmount(id);
const fill = (f, left = 0) => { while (f.player.getInventory().getFreeSlots() > left) f.player.getInventory().add(new h.core.Item(FILLER, 1), false); };
/** The whole talk, with these picks. */
async function hear(talk, picks) {
  const f = await begin(talk), queue = [...picks];
  for (let i = 0; i < 60 && h.shown(f); i++) {
    if (h.shown(f).who === "menu" && !queue.length) break;
    await answer(f, h.shown(f).who === "menu" ? queue.shift() : undefined);
  }
  return f;
}

test("Tiffy replaces a CommOrb the player has nowhere, and only then", async () => {
  const lost = await hear(TALKS["Tiffy, the orb lost"], [ASK]);
  assert.equal(count(lost, COMMORB), 1);
  lost.leave();
  for (const [name, put] of Object.entries(PLACES)) {
    const f = await hear({ ...TALKS["Tiffy, the orb lost"], before: (g) => put(g, COMMORB) }, [ASK]);
    assert.equal(count(f, COMMORB), 0, `it is in ${name}`);
    assert.ok(!f.said.some(({ text }) => /Here, take another/.test(text)), name);
    f.leave();
  }
  const full = await hear({ ...TALKS["Tiffy, the orb lost"], before: (g) => fill(g) }, [ASK]);
  assert.equal(count(full, COMMORB), 0);
  assert.equal(h.stage(full), S.CONTACTED);
  full.player.closeInterruptibleInterfaces();
  full.player.getInventory().deleteNumber(FILLER, 1);
  await h.talk(full, W.partners.get(W.TIFFY));
  for (let i = 0; i < 6 && h.shown(full); i++) await answer(full, h.shown(full).who === "menu" ? ASK : undefined);
  assert.equal(count(full, COMMORB), 1, "with room, he has another");
  full.leave();
});

test("Savant replaces a hat the player does not have, and only then", async () => {
  const talk = TALKS["Savant, the hat"], picks = ["Current Assignment"];
  const lost = await hear(talk, picks);
  assert.equal(count(lost, HAT), 1);
  lost.leave();
  for (const [name, put] of Object.entries(PLACES)) {
    const f = await hear({ ...talk, before: (g) => put(g, HAT) }, picks);
    assert.equal(count(f, HAT), 0, `it is in ${name}`);
    assert.ok(!f.said.some(({ text }) => /I lost his hat/.test(text)), name);
    f.leave();
  }
  const full = await hear({ ...talk, before: (g) => fill(g) }, picks);
  assert.equal(count(full, HAT), 0);
  full.player.closeInterruptibleInterfaces();
  full.player.getInventory().deleteNumber(FILLER, 1);
  await orb("Contact")(full);
  for (let i = 0; i < 9; i++) await answer(full, h.shown(full)?.who === "menu" ? picks[0] : undefined);
  assert.equal(count(full, HAT), 1, "with room, she sends it");
  full.leave();
});

/** Every hat the player has: carried, worn, banked, in a grave, at Death's Office, with a retrieval service or on the ground. */
const hats = (f) => amountAnywhere(h.PM.createApi("WantedHatCount"), f.player, HAT);
const drops = (f) => packet(f, { type: "inventory_action", itemId: HAT, slot: slotOf(f, HAT), widgetId: 149 << 16, option: "Drop" });
async function takes(f) {
  const [there] = h.core.ItemOnGroundManager.ownedBy(f.player.getUsername()).filter((ground) => ground.getItem().getId() === HAT), at = there.getPosition();
  await packet(f, { type: "ground_item_action", itemId: HAT, x: at.getX(), y: at.getY(), clickType: 3, option: "Take" });
  h.ticks(f, 3);
}
/** Contact, asks where to go, and hears her out. */
async function asks(f) {
  f.player.closeInterruptibleInterfaces();
  await orb("Contact")(f);
  h.ticks(f, 2);
  for (let i = 0; i < 12 && h.shown(f); i++) await answer(f, h.shown(f).who === "menu" ? "Current Assignment" : undefined);
}
/** What the client can do with the hat -> how many of them are carried afterwards. */
const ROUTES = {
  "dropped, and taken again": async (f) => { await drops(f); await asks(f); assert.equal(hats(f), 1); await takes(f); return 1; },
  "banked, and withdrawn again": async (f) => {
    f.player.getBank(0).open();
    await packet(f, { type: "widget_action", widgetId: (15 << 16) | 3, groupId: 15, childId: 3, buttonNum: 2, slot: slotOf(f, HAT), itemId: HAT });
    assert.equal(count(f, HAT), 0, "it is in the bank");
    await asks(f);
    assert.equal(hats(f), 1);
    f.player.closeInterruptibleInterfaces();
    f.player.getBank(0).open();
    const slot = f.player.getBank(0).getItems().findIndex((item) => item?.getId() === HAT);
    await packet(f, { type: "widget_action", widgetId: (12 << 16) | 12, groupId: 12, childId: 12, buttonNum: 1, option: "Withdraw-1", slot, itemId: HAT });
    f.player.closeInterruptibleInterfaces();
    return 1;
  },
  "offered in a trade": async (f) => {
    const other = W.stand({ stage: 0, items: [FILLER] });
    f.player.getTrading().request_delay.finished = () => true;
    f.player.getTrading().requestTrade(other.player);
    other.player.getTrading().requestTrade(f.player);
    assert.equal(f.player.getInterfaceId(), 335, "the trade is open");
    await packet(f, { type: "trade_action", action: "offer", itemId: HAT, quantity: 1, slot: slotOf(f, HAT) });
    assert.equal(f.player.getTrading().getContainer().getValidItems().length, 0);
    await packet(f, { type: "trade_action", action: "decline" });
    assert.equal(count(other, HAT), 0);
    other.leave();
    return 1;
  },
  "at a death": async (f) => {
    f.player.setHitpoints(0);
    f.player.appendDeath();
    h.ticks(f, 12);
    return 1; // one of the three things kept
  },
  "at a logout and login": async (f) => {
    logout(f);
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
    return 1;
  },
  "on the ground at a logout and login": async (f) => {
    await drops(f);
    logout(f);
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
    await asks(f);
    assert.equal(hats(f), 1);
    await takes(f);
    return 1;
  },
};
for (const [route, go] of Object.entries(ROUTES)) test(`one hat, however often Savant is asked: ${route}`, async () => {
  const f = await begin(TALKS["Savant, the hat"]);
  await asks(f);
  assert.deepEqual([count(f, HAT), hats(f)], [1, 1], "the lost one is replaced");
  for (let i = 0; i < 6; i++) {
    const carried = await go(f);
    assert.equal(hats(f), 1, `${route}, time ${i + 1}`);
    assert.equal(count(f, HAT), carried);
    if (!count(f, COMMORB)) f.player.getInventory().add(new h.core.Item(COMMORB, 1), false); // left behind by a death
    f.player.moveTo(new h.core.Location(...W.AT));
    h.tick(f);
    await asks(f);
    assert.equal(hats(f), 1, `${route}, time ${i + 1}: asked`);
  }
  f.player.closeInterruptibleInterfaces();
  await h.talk(f, W.partners.get(W.AMIK));
  await W.until(f, "Well hand it over then");
  await h.continueLine(f);
  assert.deepEqual([h.stage(f), hats(f)], [S.COMPLETE, 0], "he takes it, and none is left");
  f.player.getPacketSender().sendInterfaceRemoval();
  await orb("Contact")(f);
  h.ticks(f, 3);
  assert.equal(hats(f), 0, "and she sends no more");
  f.leave();
});

test("no hat before Solus is beaten, at any stage", async () => {
  for (let stage = S.COMMORB; stage <= S.HUNT; stage++) {
    const f = W.stand({ stage, items: [COMMORB], attributes: { "quest.wanted.mission": 1, "wanted:destination": 1 } });
    await orb("Contact")(f);
    h.ticks(f, 2);
    for (let i = 0; i < 60 && h.shown(f); i++) {
      if (h.shown(f).who === "menu" && !/Current Assignment/.test(h.shown(f).text)) break;
      await answer(f, h.shown(f).who === "menu" ? "Current Assignment" : undefined);
    }
    assert.equal(hats(f), 0, `stage ${stage}`);
    f.leave();
  }
});

test("a hat or an orb that turns up, or a pack that fills, before it is handed over: none is, and nothing says so", async () => {
  for (const [name, talk, picks, id, line] of [
    ["the hat", TALKS["Savant, the hat"], ["Current Assignment"], HAT, "I have sent you a duplicate"],
    ["the orb", TALKS["Tiffy, the orb lost"], [ASK], COMMORB, "Very careless of you, what? Here, take another"],
  ]) for (const [what, change] of [["it turns up", (f) => f.player.getInventory().add(new h.core.Item(id, 1), false)], ["the pack fills", (f) => fill(f)]]) {
    const seen = await begin(talk), before = [...picks], lines = [];
    // The line before it, from a talk that is let through to it.
    while (!h.shown(seen)?.text.startsWith(line)) { lines.push(h.shown(seen)?.text); await answer(seen, h.shown(seen)?.who === "menu" ? before.shift() : undefined); assert.ok(lines.length < 40, line); }
    seen.leave();
    const f = await begin(talk), queue = [...picks];
    for (let i = 0; i < lines.length - 1; i++) await answer(f, h.shown(f)?.who === "menu" ? queue.shift() : undefined);
    change(f);
    const had = pack(f), stage = h.stage(f), heard = f.said.length;
    await answer(f, h.shown(f)?.who === "menu" ? queue.shift() : undefined);
    h.ticks(f, 6);
    assert.deepEqual([pack(f), h.stage(f), f.said.slice(heard).map(({ text }) => text), h.shown(f)], [had, stage, [], null], `${name}: ${what}`);
    f.leave();
  }
});

test("a full pack at each clue and at Solus's death: nothing is lost that the quest needs, and the trail goes on", async () => {
  for (const position of [1, 2, 3, 4, 5]) {
    const table = Scenes.POSITION_SCENES[position], end = Math.max(...table.lines);
    const f = await scanned(position, 0);
    fill(f);
    const was = pack(f).length;
    h.ticks(f, end);
    assert.equal(f.player.getAttribute("quest.wanted.mission"), Number(position) + 1, `stop ${position}`);
    assert.equal(pack(f).length, was, `stop ${position}: no clue in a full pack`);
    assert.ok(f.messages.some(({ text }) => /no room for it/.test(text)), "told so");
    f.player.closeInterruptibleInterfaces();
    await orb("Contact")(f);
    h.ticks(f, 2);
    assert.ok(h.shown(f), "Savant can be asked where to look");
    f.leave();
  }
  assert.ok(STOPS[1]);
  const g = finale(120);
  fill(g);
  kill(g, owned(g));
  h.ticks(g, 30);
  assert.equal(h.stage(g), S.DEFEATED);
  assert.equal(count(g, HAT), 0);
  assert.ok(g.messages.some(({ text }) => /no room for Solus's hat/.test(text)));
  g.leave();
});
