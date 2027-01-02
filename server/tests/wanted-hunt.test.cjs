// Run after `yarn build`: node --test tests/wanted-hunt.test.cjs
// Wanted! from end to end now that its stages move on their lines: the whole quest with each person spoken to once a step, a login from
// the save at every stage, and two things that are to stay as they were: Contact right after the sixth stop's last line, and a dropped hat.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const W = require("./helpers/wanted-talks.cjs");
const { h, S, TALKS, partners, stand, until, answer, packet, orb, pack, varbit, chat, slotOf, JOBS, ASK, TIFFY, AMIK, DAQUARIUS, MAGE_WILD, MAGE, COMMORB, COINS, ESSENCE, HAT, AT } = W;
const { POSITION_SCENES } = require("../plugins/quests/wanted/Scenes.Wanted");

const SCROLL = 153, CLOSE = 16, KNIGHT = 4959, SOLUS = 4962, AUBURY = 2886, MINE_EXIT = [3252, 3401];
/** Where each stop of the hunt can be scanned, by the quest's own number for it. */
const SPOTS = {
  1: [3489, 3482], 2: [3191, 3362], 3: [3317, 9611], 5: [2916, 3160], 6: [3083, 3248], 7: [2957, 3508], 8: [2661, 3306], 9: [2466, 3496], 10: [2465, 3228],
  11: [3303, 3212], 12: [3105, 3160], 13: [2797, 3163], 14: [2442, 3090], 15: [2660, 3660], 16: [2662, 3500], 17: [3429, 3535], 18: [2551, 3082], 19: [3221, 9552],
};
// NPCs come into the world, and leave it, after a tick's tasks, as World.process has it.
const bare = h.tick;
h.tick = (f) => {
  bare(f);
  h.core.World.getAddNPCQueue().splice(0).forEach((npc) => h.core.World.getNpcs().add(npc));
  h.core.World.getRemoveNPCQueue().splice(0).forEach((npc) => h.core.World.getNpcs().remove(npc));
};
const owned = (f, id) => [...h.core.World.getNpcs()].find((npc) => npc?.isRegistered?.() && npc.getOwner?.() === f.player
  && (npc.getId() === id || npc.getNpcTransformationId() === id));
/** The blow that ends `npc`, and the world's own death task. */
function slay(f, npc, ticks) {
  npc.getCombat().addDamage(f.player, npc.getHitpoints());
  npc.setHitpoints(0);
  h.ticks(f, ticks);
}
const go = (f, [x, y, z = 0]) => { f.player.moveTo(new h.core.Location(x, y, z)); h.ticks(f, 2); };

before(async () => {
  await W.setup();
  for (const [x, y] of [...Object.values(SPOTS), MINE_EXIT, [2910, 4830]]) h.core.RegionManager.loadMapFiles(x, y);
});
after(() => h.teardown());

/** Another login from `f`'s save, written and read back. */
function relog(f) {
  const codec = new (require("../plugins/persistence/JsonPlayerPersistence.plugin").JsonPlayerPersistence)();
  const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");
  const written = JSON.stringify(PlayerSave.fromPlayer(f.player), codec.replacer?.bind(codec)), { x, y, z } = { x: f.player.getLocation().getX(), y: f.player.getLocation().getY(), z: f.player.getLocation().getZ() };
  f.leave();
  const next = stand({ at: [x, y, z] });
  codec.hydratePlayerSave(JSON.parse(written, codec.reviver.bind(codec))).applyToPlayer(next.player);
  h.PM.emitPlayerLogin({ player: next.player });
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: next.player });
  next.player.getPacketSender().sendInterfaceRemoval();
  h.ticks(next, 2);
  return next;
}

/** The quest's own fields that the client is sent, which a login has to give back. (1057, Solus's knight dead, is sent in the scene alone.) */
const FIELDS = [1052, 1053, 1054, 1055, 1056, 1058, ...Array.from({ length: 38 }, (_, i) => 1065 + i)];
/** 1051 between two stages of ours is the last line's; a login sends the stage's own. */
const LOGGED_IN = { [S.STARTED]: 3 };

for (const logins of [false, true]) test(`the whole quest${logins ? ", with a login from the save after every step" : ""}: each person spoken to once a step, each stop scanned once`, async (t) => {
  let f = stand({ stage: 0, items: [[COINS, 20000], ...Array(20).fill(ESSENCE)] });
  const clicks = [], wire = [0];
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
    assert.deepEqual(queue, [], `${clicks.at(-1)}`);
  };
  const login = (stage) => {
    assert.equal(h.stage(f), stage, `after ${clicks.at(-1)}`);
    if (!logins) return;
    f.player.closeInterruptibleInterfaces();
    h.ticks(f, 2);
    const had = [pack(f), FIELDS.map((id) => varbit(f, id))], main = varbit(f, 1051);
    f = relog(f);
    assert.deepEqual([h.stage(f), pack(f), FIELDS.map((id) => varbit(f, id)), varbit(f, 1051)], [stage, ...had, LOGGED_IN[stage] ?? main], `login after ${clicks.at(-1)}`);
  };
  const visit = async (npc, picks, stage) => {
    clicks.push(npc);
    const menu = h.shown(f)?.text; // one that was still up: the click on the next person closes it
    await h.talk(f, partners.get(npc));
    for (let i = 0; i < 10 && (!h.shown(f) || h.shown(f).text === menu); i++) h.tick(f);
    await read(picks);
    login(stage);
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
  login(S.CONTACTED);
  await visit(DAQUARIUS, [], S.DAQUARIUS);
  slay(f, h.spawn(f, 516, [AT[0] + 1, AT[1] + 2, 0]), 12);
  await read([]);
  login(S.DAQUARIUS);
  await visit(DAQUARIUS, [], S.FUR);
  await visit(MAGE_WILD, [], S.FUR);
  await visit(MAGE, ["Solus Dellagar."], S.MAGE_DEAL); // his price, then the payment: two talks in the recording too
  await visit(MAGE, ["Solus Dellagar."], S.EAST);
  clicks.push("the call");
  go(f, SPOTS[1]);
  for (let i = 0; i < 4 && !h.shown(f); i++) h.tick(f);
  await read([]);
  login(S.HUNT);
  const stops = [];
  for (let position = 1; position <= 6; position++) {
    assert.equal(f.player.getAttribute("quest.wanted.mission"), position);
    const stop = f.player.getAttribute("wanted:destination");
    stops.push(stop);
    for (const item of f.player.getInventory().getItems()) if (item?.getId() > 0 && ![COMMORB, COINS].includes(item.getId())) f.player.getInventory().deleteNumber(item.getId(), item.getAmount());
    if (position > 1) go(f, SPOTS[stop]);
    clicks.push("Scan");
    await orb("Scan")(f);
    h.ticks(f, POSITION_SCENES[position].lines.at(-1));
    await read([]);
    if (position === 6) {
      h.ticks(f, 2);
      slay(f, owned(f, KNIGHT), 12);
      h.ticks(f, 45);
      await read([]);
    }
    login(S.HUNT);
  }
  assert.deepEqual([stops[0], stops[2], stops[4]], [1, 2, 3]);
  go(f, MINE_EXIT);
  clicks.push("Teleport");
  const aubury = h.spawn(f, AUBURY, [MINE_EXIT[0], MINE_EXIT[1] + 1, 0]);
  await packet(f, { type: "npc_option", index: aubury.getIndex(), clickType: 4 });
  h.ticks(f, 126);
  slay(f, owned(f, SOLUS), 40);
  note();
  await read([]);
  login(S.DEFEATED);
  go(f, AT);
  clicks.push(AMIK);
  await h.talk(f, partners.get(AMIK));
  await until(f, "Well hand it over then");
  await h.continueLine(f);
  note();
  assert.equal(h.stage(f), S.COMPLETE);
  await packet(f, { type: "widget_action", widgetId: (SCROLL << 16) | CLOSE, groupId: SCROLL, childId: CLOSE, buttonNum: 1 });
  await read([], "Okay Amik, thanks for explaining!");
  assert.deepEqual([h.shown(f), pack(f).filter((item) => item.startsWith(`${HAT} `))], [null, []]);
  login(S.COMPLETE);
  assert.deepEqual(clicks, [TIFFY, AMIK, TIFFY, AMIK, TIFFY, "Contact", DAQUARIUS, DAQUARIUS, MAGE_WILD, MAGE, MAGE, "the call", ...Array(6).fill("Scan"), "Teleport", AMIK]);
  assert.deepEqual(wire, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]);
});

test("Contact right after the sixth stop's last line: Savant answers, and the knight still comes", async (t) => {
  const f = stand({ at: [...SPOTS[18], 0], stage: S.HUNT, items: [COMMORB], attributes: { "quest.wanted.mission": 6, "wanted:destination": 18 } });
  t.after(() => f.leave());
  await orb("Scan")(f);
  h.ticks(f, 25);
  await W.continueNow(f, 231);
  const early = owned(f, KNIGHT) !== undefined;
  await orb("Contact")(f);
  h.tick(f);
  assert.equal(chat(f), 231);
  assert.equal(h.shown(f)?.who, "Savant");
  h.ticks(f, 3);
  assert.ok(owned(f, KNIGHT));
  assert.ok(!early, "she was asked before he came");
  assert.equal(chat(f), 231, "her line is still up");
});

test("a hat dropped is replaced when Savant is asked, as the Wiki's drop trick has it", async (t) => {
  const f = stand({ stage: S.DEFEATED, items: [COMMORB, HAT] });
  t.after(() => f.leave());
  await packet(f, { type: "inventory_action", itemId: HAT, slot: slotOf(f, HAT), widgetId: 3214, option: "Drop" });
  h.ticks(f, 2);
  assert.equal(slotOf(f, HAT), -1);
  await orb("Contact")(f);
  h.ticks(f, 2);
  await until(f, "I have sent you a duplicate", ["Current Assignment"]);
  assert.equal(pack(f).filter((item) => item.startsWith(`${HAT} `)).length, 1);
});
