// From server/: node --test tests/underground-pass-scene-exits-lower.test.cjs (after yarn build).
//
// Underground Pass's timed scenes and obstacles below the well and in Iban's lair, left half-way by a real death, a teleport or anything that moves the
// player, clicked through, covered by another feature's window, or logged out of: nothing pulls the player back, hands them
// anything or speaks later, and what the scene held (movement, busy, its box, its fade, the camera, the minimap) is given back.
const assert = require("node:assert/strict");
const { test } = require("node:test");
const scenes = require("./underground-pass-scenes-harness.cjs");
const { STAGE, BIT, ITEM, exits, setup, upass, click, use, useNow, H, count, state, underway, free, takeThroughExits } = scenes;
const { LOC } = require("../plugins/quests/undergroundpass/Lair.UndergroundPass");
const { LEAVE, CLICKS, WINDOWS } = exits;
const ELEMENTS = [BIT.VENOM, BIT.DOVE, BIT.ASHES, BIT.SHADOW].reduce((mask, bit) => mask | (1 << bit), 0);

setup([[2150, 4546], [2336, 9794], [2162, 4663], [2147, 4583], [2335, 9821], [2158, 4566], [2356, 9800], [2138, 4647], [2482, 9607],
  [2393, 9650], [2374, 9640], [2397, 9605], [2372, 9605], [2373, 9718], [2371, 9666], [2173, 4725], [2014, 4712], [2327, 9799], [2442, 9608], [2435, 3315]]);

takeThroughExits({
  "a cell's lock": { oneAtATime: true, stage: STAGE.WELL, at: [2393, 9656, 0], random: 0, start: click(3266, [2393, 9656]) },
  "the loose mud": { oneAtATime: true, stage: STAGE.WELL, at: [2393, 9651, 0], items: [ITEM.SPADE], start: useNow(ITEM.SPADE, 3216, [2393, 9650]) },
  "the ledge": { stage: STAGE.WELL, at: [2375, 9644, 0], random: 0, start: click(3238, [2374, 9644]) },
  "a fall from the ledge": { stage: STAGE.WELL, at: [2375, 9644, 0], random: 0.999, start: click(3238, [2374, 9644]) },
  "a stone bridge": { stage: STAGE.WELL, at: [2393, 9627, 0], random: 0, start: click(3276, [2392, 9627]) },
  "a fall from a stone bridge": { stage: STAGE.WELL, at: [2393, 9627, 0], random: 0.999, start: click(3276, [2392, 9627]) },
  "the pipe to the unicorn": { stage: STAGE.WELL, at: [2419, 9605, 0], start: click(3237, [2417, 9605]) },
  "the boulder": { box: true, stage: STAGE.WELL, at: [2397, 9594, 0], items: [ITEM.RAILING], start: (f) => {
    const rock = H.spawn(f, 4543, [2396, 9595, 0]);
    return f.connection.dispatch([{ type: "npc_option", index: rock.getIndex(), clickType: 1 }]);
  } },
  "the unicorn room's tunnel": { box: true, stage: STAGE.BOULDER, at: [2375, 9610, 0], start: click(3219, [2375, 9611]) },
  "the temple doors": { box: true, stage: STAGE.BOULDER, at: [2370, 9719, 0], bits: 0x1ffff | (1 << 23) | (1 << 22), start: click(3221, [2368, 9719]) },
  "the tunnel down to the dwarves": { box: true, stage: STAGE.LAIR, at: [2150, 4546, 1], start: click(LOC.TUNNEL_DOWN, [2150, 4545]) },
  "a lair bridge crossed": { stage: STAGE.CHEST, at: [2150, 4583, 1], random: 0, start: click(LOC.BRIDGES[1], [2147, 4583]) },
  "the view of the temple": { stage: STAGE.CHEST, at: [2162, 4666, 1], random: 0, start: click(LOC.BRIDGES[0], [2162, 4663]), camera: true },
  "a fall from a lair bridge": { stage: STAGE.CHEST, at: [2150, 4583, 1], random: 0.999, start: click(LOC.BRIDGES[1], [2147, 4583]) },
  "the witch's cat at the door": { box: true, stage: STAGE.NILOOF, at: [2158, 4567, 1], items: [ITEM.CAT], start: click(LOC.WITCH_DOOR, [2158, 4566]) },
  "Iban's tomb lit": { stage: STAGE.CHEST, bits: (1 << BIT.READ_IBAN_BOOK) | (1 << BIT.BREW_TOMB), at: [2357, 9799, 0], items: [ITEM.TINDERBOX], start: click(LOC.TOMBS[0], [2356, 9800]) },
  "Koftik leading the way out": { box: true, stage: STAGE.DOLL, at: [2443, 9608, 0], start: async (f) => {
    await H.talk(f, H.spawn(f, 4532, [2442, 9608, 0]));
    for (let i = 0; i < 40 && !f.player.getPacketSender().isChatboxHeld(); i++) await H.continueLine(f);
  } },
  "the temple's doors in Regicide": { oneAtATime: true, stage: STAGE.COMPLETE, at: [2144, 4647, 1], regicide: 2, start: click(3334, [2143, 4647]) },
});

const DOLL = { box: true, stage: STAGE.TEMPLE, bits: ELEMENTS, at: [2138, 4647, 1], items: [ITEM.DOLL], start: use(ITEM.DOLL, LOC.ALTAR, [2136, 4647]) };
for (const [way, leave] of [...Object.entries(LEAVE), ...Object.entries(WINDOWS).map(([name, [open]]) => [name, open])]) {
  test(`the doll in the pit: after ${way} Iban's end still stands, once`, async (t) => {
    for (const ticks of [3, 9]) {
      const f = await underway(t, DOLL, ticks);
      await leave(f);
      H.ticks(f, 30);
      f.player.getPacketSender().sendInterfaceRemoval();
      await H.finishChat(f);
      H.ticks(f, 2);
      assert.equal(upass().getStage(f.player), STAGE.DOLL);
      if (way !== "a death") assert.equal(count(f, ITEM.STAFF), 1);
      assert.equal(count(f, ITEM.DOLL), 0);
      free(f, `${ticks} ticks in`);
    }
  });
}

/** Iban's speech: his line has no Continue, and an item's option or Escape closes it early (docs/dialogue-click-close.md, Held boxes). */
const SPEECH = { stage: STAGE.CHEST, bits: (1 << BIT.READ_IBAN_BOOK) | ELEMENTS, at: [2144, 4648, 1], items: [ITEM.DOLL], worn: [ITEM.ZAMORAK_TOP, ITEM.ZAMORAK_BOTTOM],
  start: click(3333, [2143, 4648]) };
const WAYS = { ...LEAVE, ...CLICKS, ...Object.fromEntries(Object.entries(WINDOWS).map(([name, [open]]) => [name, open])), "another box": exits.otherBox };
for (const [way, act] of Object.entries(WAYS)) test(`Iban's speech: ${way} leaves nobody held, and nothing of another's closed`, async (t) => {
  for (const ticks of [2, 12]) {
    const f = await underway(t, SPEECH, ticks);
    assert.equal(upass().getStage(f.player), STAGE.TEMPLE);
    const had = state(f);
    await act(f);
    H.ticks(f, 6);
    if (WINDOWS[way]) assert.ok(WINDOWS[way][1](f), `${ticks} ticks in: it is still up`);
    if (way === "another box") assert.ok(exits.otherUp(f), `${ticks} ticks in: it is still up`);
    if (way in CLICKS || WINDOWS[way]) assert.equal(f.player.getMovementQueue().isMovementBlocked(), true, "the speech goes on");
    H.ticks(f, 22);
    if (WINDOWS[way]) assert.ok(WINDOWS[way][1](f), `${ticks} ticks in: the speech's end leaves it up`);
    if (way !== "a death") assert.equal(state(f), had);
    f.player.getPacketSender().sendInterfaceRemoval();
    H.tick(f);
    free(f, `${ticks} ticks in`);
  }
});

/** A search that finds something a tick on: what is carried, where, what comes of it. */
const FINDS = {
  "the witch's chest": { stage: STAGE.NILOOF, bits: 1 << BIT.GAVECAT, at: [2157, 4565, 1], packet: { type: "object_option", id: LOC.WITCH_CHEST, x: 2157, y: 4564, clickType: 1 } },
  "the brew barrel": { stage: STAGE.CHEST, at: [2326, 9799, 0], items: [ITEM.BUCKET], packet: { type: "object_option", id: LOC.BREW_BARREL, x: 2327, y: 9799, clickType: 1 } },
};
for (const [name, find] of Object.entries(FINDS)) test(`${name}: a player taken out of it, or with a window over it, is handed nothing, and the window stays`, async (t) => {
  let stopped = 0;
  for (const [way, act] of Object.entries({ ...LEAVE, ...WINDOWS, "another box": exits.otherBox })) for (const wait of [0, 1, 2]) {
    if (way === "a forced move") continue; // the search is not a scene that holds the player
    const f = H.actor(t, { at: find.at, items: find.items ?? [] });
    upass().setStage(f.player, find.stage);
    f.player.setAttribute("quest.underground_pass.ibanmulti", find.bits ?? 0);
    await exits.send(f, find.packet);
    H.ticks(f, wait);
    const had = state(f), given = H.shown(f) !== null;
    await (Array.isArray(act) ? act[0](f) : act(f));
    H.ticks(f, 3);
    if (wait > 0 && !given) {
      stopped++;
      if (way !== "a death") assert.equal(state(f), had, `${way}, ${wait} ticks after the click`);
    }
    if (WINDOWS[way] && wait > 0) assert.ok(WINDOWS[way][1](f), `${way}, ${wait} ticks after the click: still up`);
    if (way === "another box" && wait > 0) assert.ok(exits.otherUp(f), `${wait} ticks after the click: still up`);
  }
  assert.ok(stopped > 0, "one of them was between the click and the find");
});
