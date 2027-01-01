// Run after `npm run build`: node --test tests/travel-windows.test.cjs
// An ordinary window opened elsewhere on screen does not call off a trip or take away the answer to its question.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { answer, button, choose, playBeside, send, stand } = require("./helpers/ordinary-windows.cjs");
const Messages = require("../plugins/player-sdk/client/write/Messages.PlayerSdk");
const { _test: { minigameAt } } = require("../plugins/interface/MinigameTeleports.plugin");
const Quetzals = require("../plugins/world/quetzals/Common.Quetzals");
const KeldagrimCarts = require("../plugins/world/keldagrimminecarts/Common.KeldagrimMinecarts");

const LUMBRIDGE = [3222, 3218, 0], MINIGAMES = 951, ARDOUGNE_PIT = [2565, 3320];
const AL_KHARID_GLIDER = [3284, 3211, 0], GLIDER_PILOT = 6089, GLIDER_MAP = 138;
const RENU = 13355, QUETZAL_MENU = 874;
const TRAPDOOR = { type: "object_option", id: 16168, x: 3140, y: 3504, clickType: 1 };
const MINE_STATION = [2995, 9835, 0], COINS = 995;
h.key = "lost_city";
h.tick = h.worldTick;
before(() => h.setup([LUMBRIDGE, ARDOUGNE_PIT, AL_KHARID_GLIDER, [1696, 3141], [1437, 3171], [3141, 3504], [2919, 10164], MINE_STATION], { definitions: true }));
after(() => h.teardown());

function actor(t, options, key = "lost_city") {
  h.key = key;
  const f = h.actor(t, { done: [], ...options });
  h.ticks(f, 3);
  f.player.getPacketSender().sendInterfaceRemoval();
  h.ticks(f, 2);
  return f;
}
const at = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY()];
const wait = (n) => (f) => h.ticks(f, n);
const next = (f) => answer(h, f);
const option = (n) => (f) => answer(h, f, n);

playBeside(test, h, {
  name: "Rat Pits: the pit is picked and reached", at: 2,
  start: (t) => actor(t, { at: LUMBRIDGE, done: ["ratcatchers"] }),
  steps: [
    (f) => f.connection.dispatch([Messages.castSpell(h.core, f.player, "Minigame Teleport", null)]).then(() => h.tick(f)),
    (f) => send(h, f, button(MINIGAMES, Array.from({ length: 200 }, (_, id) => id).find((id) => minigameAt(id) === "Rat Pits"))),
    option(1), wait(30),
  ],
  end(f) {
    assert.deepEqual(at(f), ARDOUGNE_PIT);
    assert.equal(f.player.getPacketSender().getVarbit(12393), 0, "busy is let go");
  },
});

playBeside(test, h, {
  name: "Gnome glider: the pilot's talk leads to the map", at: 2,
  start(t) {
    const f = actor(t, { at: AL_KHARID_GLIDER, done: ["grand_tree"] });
    f.pilot = stand(h, f, GLIDER_PILOT, [3284, 3212, 0]);
    h.ticks(f, 2);
    return f;
  },
  steps: [(f) => choose(h, f, f.pilot, "Talk-to"), next, option(1), next, next, wait(2)],
  end: (f) => assert.equal(f.player.getInterfaceId(), GLIDER_MAP),
});

function renu(t, items = []) {
  const f = actor(t, { at: [1697, 3136, 0], done: ["children_of_the_sun", "twilights_promise"], items });
  h.PM.emitCustomEvent("quetzal:unlock", { player: f.player });
  f.renu = stand(h, f, RENU, [1696, 3141, 0]);
  f.player.getPacketSender().sendVarbit(h.core.CacheDefinitions.getVarbitId("quetzal_last_destination"), 1);
  h.ticks(f, 2);
  return f;
}
const clicks = (name) => async (f) => {
  const clickType = f.renu.getCurrentDefinition(f.player).getActions().indexOf(name) + 1;
  await f.connection.dispatch([{ type: "npc_option", index: f.renu.getIndex(), clickType }]);
  h.tick(f);
};
// All Settings is the one window a walk goes on under.
const WALK = { at: 1, windows: ["All Settings"], how: ["open", "closed"] };
playBeside(test, h, {
  name: "Quetzal: Travel from a distance opens the map", ...WALK, start: renu,
  steps: [clicks("Travel"), wait(16)],
  end: (f) => assert.equal(f.player.getInterfaceId(), QUETZAL_MENU),
});
playBeside(test, h, {
  name: "Quetzal: Last-destination from a distance flies", ...WALK, start: renu,
  steps: [clicks("Last-destination"), wait(24)],
  // The flight back to the same site lands beside the tile the walk ends on.
  end: (f) => assert.deepEqual(at(f), [1697, 3140]),
});

playBeside(test, h, {
  name: "Quetzal whistle: the flight lands and takes its charge", at: 3, windows: ["All Settings", "the XP drops setup"], how: ["open", "closed"],
  start(t) {
    const [whistle] = Quetzals.data.whistles;
    const f = renu(t);
    f.whistle = Quetzals.obj(whistle.obj);
    f.tier = whistle.tier;
    f.player.getInventory().adds(f.whistle, 1);
    f.player.setAttribute("quetzals:whistle-charges", { [f.tier]: 5 });
    return f;
  },
  steps: [
    (f) => send(h, f, button(149, 0, [2, 3, 4, 6, 7][h.core.CacheDefinitions.getItem(f.whistle).inventoryActions.indexOf("Signal")],
      f.player.getInventory().getSlotForItemId(f.whistle), f.whistle)),
    wait(1),
    (f) => send(h, f, button(f.player.getInterfaceId(), 12, 1, 1)),
    wait(12),
  ],
  end(f) {
    assert.ok(Math.abs(at(f)[0] - 1697) > 50, String(at(f)));
    assert.equal(f.player.getAttribute("quetzals:whistle-charges")[f.tier], 4);
  },
});

const keldagrim = (t, options) => {
  h.key = "giant_dwarf";
  return actor(t, { stage: h.quest().completionValue, done: ["fishing_contest"], ...options }, "giant_dwarf");
};
playBeside(test, h, {
  name: "Keldagrim: the conductor under the trapdoor takes the player down", at: 2,
  start: (t) => keldagrim(t, { at: [3141, 3504, 0] }),
  steps: [(f) => f.connection.dispatch([TRAPDOOR]).then(() => h.ticks(f, 2)), next, option(1), next, wait(30)],
  end: (f) => assert.ok(at(f)[1] > 10000, String(at(f))),
});
playBeside(test, h, {
  name: "Keldagrim: a minecart ticket is sold", at: 1,
  start(t) {
    const f = keldagrim(t, { at: MINE_STATION });
    f.player.getInventory().adds(COINS, 500);
    f.conductor = stand(h, f, KeldagrimCarts.ids.npcs.mine, [2995, 9836, 0]);
    h.ticks(f, 2);
    return f;
  },
  steps: [(f) => choose(h, f, f.conductor, "Tickets"), option(1), wait(3)],
  end: (f) => assert.ok(f.player.getInventory().getAmount(COINS) < 500, "the fare is paid"),
});
