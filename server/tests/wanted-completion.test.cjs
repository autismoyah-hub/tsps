// Run after `yarn build`: node --test tests/wanted-completion.test.cjs
// Sir Amik takes Solus's hat: the scroll opens with nothing said under it, and he goes on once the player closes it, on that tick, as
// the public recording 8f6aed1f has it (ticks 1714-1716).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, setup, S, TALKS, AMIK, HAT, partners, begin, until, packet, chat, pack, varbit } = require("./helpers/wanted-talks.cjs");

before(setup);
after(() => h.teardown());

const SCROLL = 153, CLOSE = 16, EXPLAINS = "Now that you are a White Knight I should perhaps explain a little about how our system works.";
async function completed(t) {
  const f = await begin(TALKS["Amik, the hat"]);
  t.after(() => f.leave());
  await until(f, "Well hand it over then");
  await h.continueLine(f);
  assert.equal(h.stage(f), h.quest().completionValue);
  assert.equal(varbit(f, 1051), 11);
  assert.ok(!pack(f).some((item) => item.startsWith(`${HAT} `)), "the hat is his");
  assert.equal(f.player.getInterfaceId(), SCROLL);
  return f;
}

test("nothing is said under the scroll; closed, he explains the armoury, to the end", async (t) => {
  const f = await completed(t);
  h.ticks(f, 5);
  assert.equal(h.shown(f), null);
  assert.equal(f.player.getInterfaceId(), SCROLL, "it stays until it is closed");
  await packet(f, { type: "widget_action", widgetId: (SCROLL << 16) | CLOSE, groupId: SCROLL, childId: CLOSE, buttonNum: 1 });
  assert.equal(f.player.getInterfaceId(), -1);
  assert.equal(h.shown(f)?.text, EXPLAINS);
  assert.equal(chat(f), 231);
  await until(f, "Okay Amik, thanks for explaining!");
  await h.continueLine(f);
  assert.equal(chat(f), -1);
});

test("the hat gone before he takes it: nothing is completed and he says nothing of it; with a hat again, he goes on", async (t) => {
  const f = await begin(TALKS["Amik, the hat"]);
  t.after(() => f.leave());
  await until(f, "Well hand it over then");
  const heard = f.said.length;
  f.player.getInventory().deleteNumber(HAT, 1);
  await h.continueLine(f);
  h.ticks(f, 4);
  assert.deepEqual([h.stage(f), varbit(f, 1051), f.player.getInterfaceId(), f.said.slice(heard).map(({ text }) => text)], [S.DEFEATED, 10, -1, []]);
  assert.deepEqual([chat(f), f.player.getDialogueManager().isActive()], [-1, false]);
  f.player.getInventory().add(new h.core.Item(HAT, 1), false);
  await h.talk(f, partners.get(AMIK));
  await until(f, "Well hand it over then");
  await h.continueLine(f);
  assert.equal(h.stage(f), h.quest().completionValue);
});

test("a player who is taken away with the scroll open hears no more of it", async (t) => {
  const f = await completed(t);
  f.player.moveTo(new h.core.Location(3222, 3218, 0));
  h.ticks(f, 6);
  assert.equal(h.shown(f), null);
});

/** Where each stop of the hunt can be scanned, by the quest's own number for it. */
const SPOTS = {
  1: [3489, 3482], 2: [3191, 3362], 3: [3317, 9611], 5: [2916, 3160], 6: [3083, 3248], 7: [2957, 3508], 8: [2661, 3306], 9: [2466, 3496], 10: [2465, 3228],
  11: [3303, 3212], 12: [3105, 3160], 13: [2797, 3163], 14: [2442, 3090], 15: [2660, 3660], 16: [2662, 3500], 17: [3429, 3535], 18: [2551, 3082], 19: [3221, 9552],
};
test("the whole quest by the client's own clicks: each person spoken to once a step, no talk or scan tried twice", async (t) => {
  const W = require("./helpers/wanted-scenes.cjs"), { JOBS, ASK, TIFFY, DAQUARIUS, MAGE_WILD, MAGE, COMMORB, COINS, ESSENCE, AT, MINE_EXIT, answer, orb, stand, owned, slay } = W;
  for (const [x, y] of [...Object.values(SPOTS), MINE_EXIT, [2910, 4830]]) h.core.RegionManager.loadMapFiles(x, y);
  const f = stand({ stage: 0, items: [[COINS, 20000], ...Array(20).fill(ESSENCE)] }), clicks = [], wire = [0];
  t.after(() => f.leave());
  h.quest("rune_mysteries").setStage(f.player, h.quest("rune_mysteries").completionValue); // Aubury's teleport
  f.player.getPacketSender().sendInterfaceRemoval();
  const note = () => { const value = varbit(f, 1051); if (value !== wire.at(-1)) wire.push(value); };
  /** Reads on to `last`, or until nothing is open or no pick is left. */
  const read = async (picks, last) => {
    const queue = [...picks];
    assert.ok(h.shown(f), `answered at once: ${clicks.at(-1)}`);
    for (let i = 0; i < 120 && h.shown(f); i++) {
      note();
      const { who, text } = h.shown(f);
      if (who === "menu" && !queue.length) break;
      await answer(f, who === "menu" ? queue.shift() : undefined);
      if (last && text.startsWith(last)) break;
    }
    note();
    assert.deepEqual(queue, [], clicks.at(-1));
  };
  const visit = async (npc, picks, stage) => {
    clicks.push(npc);
    const menu = h.shown(f)?.text; // one that was still up: the click on the next person closes it
    await h.talk(f, partners.get(npc));
    for (let i = 0; i < 10 && (!h.shown(f) || h.shown(f).text === menu); i++) h.tick(f);
    await read(picks);
    assert.equal(h.stage(f), stage, `after ${npc}`);
  };
  const go = async ([x, y, z = 0]) => {
    f.player.moveTo(new h.core.Location(x, y, z));
    h.ticks(f, 2);
  };
  await visit(TIFFY, [JOBS, "Yes.", ASK], S.STARTED);
  await visit(AMIK, ["No, not right now..."], S.DECLINED);
  await visit(TIFFY, [ASK], S.CRISIS);
  await visit(AMIK, ["Sure, I'll help you!"], S.MISSION);
  await visit(TIFFY, [ASK, "Buy One", "YES", "YES"], S.COMMORB);
  clicks.push("Contact");
  await orb("Contact")(f);
  h.ticks(f, 2);
  await read(["Current Assignment"]);
  assert.equal(h.stage(f), S.CONTACTED);
  await visit(DAQUARIUS, [], S.DAQUARIUS);
  slay(f, h.spawn(f, 516, [AT[0] + 1, AT[1] + 2, 0]), 12);
  await read([]);
  await visit(DAQUARIUS, [], S.FUR);
  await visit(MAGE_WILD, [], S.FUR);
  await visit(MAGE, ["Solus Dellagar."], S.MAGE_DEAL); // his price, then the payment: two talks in the recording too
  await visit(MAGE, ["Solus Dellagar."], S.EAST);
  await go(SPOTS[1]);
  for (let i = 0; i < 4 && !h.shown(f); i++) h.tick(f);
  await read([]);
  assert.equal(h.stage(f), S.HUNT);
  const stops = [];
  for (let position = 1; position <= 6; position++) {
    assert.equal(f.player.getAttribute("quest.wanted.mission"), position);
    const stop = f.player.getAttribute("wanted:destination");
    stops.push(stop);
    f.player.getInventory().getItems().forEach((item) => { if (item?.getId() > 0 && ![COMMORB, COINS].includes(item.getId())) f.player.getInventory().deleteNumber(item.getId(), item.getAmount()); });
    if (position > 1) await go(SPOTS[stop]);
    clicks.push("Scan");
    await orb("Scan")(f);
    h.ticks(f, W.Scenes.POSITION_SCENES[position].lines.at(-1));
    await read([]);
    if (position !== 6) continue;
    h.ticks(f, 2);
    slay(f, owned(f, W.KNIGHT), 12);
    h.ticks(f, 45);
    await read([]);
  }
  assert.deepEqual([stops[0], stops[2], stops[4]], [1, 2, 3]);
  await go(MINE_EXIT);
  clicks.push("Teleport");
  const aubury = h.spawn(f, 2886, [MINE_EXIT[0], MINE_EXIT[1] + 1, 0]);
  await packet(f, { type: "npc_option", index: aubury.getIndex(), clickType: 4 });
  h.ticks(f, 126);
  slay(f, owned(f, 4962), 40);
  note();
  assert.equal(h.stage(f), S.DEFEATED);
  await read([]);
  await go(AT);
  clicks.push(AMIK);
  await h.talk(f, partners.get(AMIK));
  await until(f, "Well hand it over then");
  await h.continueLine(f);
  note();
  assert.equal(h.stage(f), S.COMPLETE);
  await packet(f, { type: "widget_action", widgetId: (SCROLL << 16) | CLOSE, groupId: SCROLL, childId: CLOSE, buttonNum: 1 });
  await read([], "Okay Amik, thanks for explaining!");
  assert.deepEqual([h.shown(f), pack(f).filter((item) => item.startsWith(`${HAT} `))], [null, []]);
  assert.deepEqual(clicks, [TIFFY, AMIK, TIFFY, AMIK, TIFFY, "Contact", DAQUARIUS, DAQUARIUS, MAGE_WILD, MAGE, MAGE, ...Array(6).fill("Scan"), "Teleport", AMIK]);
  assert.deepEqual(wire, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]);
});
