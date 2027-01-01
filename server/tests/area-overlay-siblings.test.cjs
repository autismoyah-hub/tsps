// Run after `yarn build`: node --test tests/area-overlay-siblings.test.cjs
// Places that close the overlay slot (toplevel 161:1) without looking at what is in it: main's faults, for the next part. Each of
// the "another feature's fade" cases fails on main and on fix/review-notes-2027-01-01. The cases with an open screen pass.
const { before, after, test } = require("node:test");
const assert = require("node:assert/strict");
const h = require("./quest-capture-harness.cjs");

const SLOT = (161 << 16) | 1, FADE = 174, AWAY = [3213, 3424, 0];
let core;
before(async () => {
  await h.setup([AWAY, [2915, 3930], [3359, 9113]], { definitions: true });
  core = h.core;
});
after(h.teardown);

const go = (ticks) => { for (let i = 0; i < ticks; i++) core.World.process(); };
const mounted = (f) => f.player.getPacketSender().getSubInterfaceAt(SLOT);

const PLACES = [
  { name: "the Phantom Muspah's lair", own: 818, enter(t, { player }) {
    const Lair = require("../plugins/bosses/phantommuspah/Lair.PhantomMuspah");
    player.moveTo(Lair.exitLocation());
    go(2);
    Lair.enter(player);
    go(14);
  } },
  { name: "the Tombs of Amascut", own: 481, enter(t, { player }) {
    const Shared = require("../plugins/minigames/toa/Shared.TombsOfAmascut");
    const Raid = require("../plugins/minigames/toa/RaidState.TombsOfAmascut");
    const { x, y, z } = Shared.LOBBY_RETURN;
    player.moveTo(new core.Location(x, y, z ?? 0));
    go(1);
    require("../plugins/minigames/toa/Parties.TombsOfAmascut").createParty(player);
    const raid = Raid.begin(player);
    raid.enterRoom(player, "MAIN_HALL", { leaderOnly: false });
    t.after(() => raid.dispose());
    go(10);
  } },
];

for (const { name, own, enter } of PLACES) {
  for (const faded of [false, true]) {
    test(`${name}: moved out ${faded ? "under another feature's fade, the fade stays" : "under an open screen, its overlay goes"}`, (t) => {
      const f = h.actor(t, { at: AWAY });
      go(2);
      enter(t, f);
      assert.equal(mounted(f)?.groupId, own, "its overlay is up");
      const fade = faded ? f.player.getPacketSender().mountSubInterface(SLOT, FADE, 1) : undefined;
      f.player.moveTo(new core.Location(...AWAY));
      go(4);
      assert.ok(mounted(f) === fade);
    });
  }
}
