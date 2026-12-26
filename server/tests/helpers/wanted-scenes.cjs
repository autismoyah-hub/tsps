// Shared by the Wanted! scene tests: a player at each stop of the hunt, played with real packets, maps and every plugin.
const W = require("./wanted-talks.cjs");
const { h, S, stand, orb, COMMORB, partners } = W;
const Scenes = require("../../plugins/quests/wanted/Scenes.Wanted");

/** Chase position -> where the player scans, the stop's mission and what the trail then points at. */
const STOPS = {
  1: { at: [3489, 3482, 0], destination: 1, pending: 6 },
  2: { at: [3083, 3248, 0], destination: 6 },
  3: { at: [3191, 3362, 0], destination: 2, pending: 13 },
  4: { at: [2797, 3163, 0], destination: 13 },
  5: { at: [3317, 9611, 0], destination: 3, pending: 18 },
  6: { at: [2551, 3082, 0], destination: 18 },
};
const CUTSCENE = 542, KNIGHT = 4959, SOLUS = 4930, MINE_EXIT = [3252, 3401, 0];
/** The quest's own NPCs; other quests keep theirs near some of the stops. */
const OURS = (id) => (id >= SOLUS && id <= 4962) || id === 6264;

async function setup() {
  await W.setup();
  for (const { at } of Object.values(STOPS)) h.core.RegionManager.loadMapFiles(at[0], at[1]);
  h.core.RegionManager.loadMapFiles(...MINE_EXIT);
  h.core.RegionManager.loadMapFiles(2910, 4830);
}
const hunt = (position, { at, destination, pending = 0 }) => stand({
  at, stage: S.HUNT, items: [COMMORB], attributes: { "quest.wanted.mission": position, "wanted:destination": destination, "wanted:pending-destination": pending },
});
/** The scene of a stop, `ticks` after its scan, with the clue to `pending`. */
async function scanned(position, ticks, pending = STOPS[position].pending) {
  const f = hunt(Number(position), { ...STOPS[position], pending });
  await orb("Scan")(f);
  f.from = f.tick;
  h.ticks(f, ticks);
  return f;
}
/** The mine's finale, `tick` ticks after the Curse (the copy of the mine is there at 4). */
function finale(tick) {
  const f = hunt(7, { at: MINE_EXIT, destination: 4 });
  const claim = { player: f.player, from: MINE_EXIT, steps: {}, land: null };
  h.PM.emitCustomEvent("runecrafting:essence-teleport", claim);
  claim.steps[1]();
  claim.land();
  f.from = f.tick - 4;
  h.ticks(f, tick - 4);
  return f;
}
/** The boxes shown from the `from`th on: a scene's held lines are no dialogue `h.shown` knows, so they are read as they are sent. */
const TEXTS = new Set([(231 << 16) | 6, (217 << 16) | 6, (193 << 16) | 2]);
const boxes = (f, from = 0) => f.calls.filter(({ name, args }) => name === "sendString" && TEXTS.has(args[1]) && args[0] !== "")
  .map(({ tick, args }) => [tick - (f.from ?? 0), W.words(args[0].replace(/<br>/g, " "))]).slice(from);
// NPCs come into the world, and leave it, after a tick's tasks, as World.process has it.
const bare = h.tick;
h.tick = (f) => {
  bare(f);
  h.core.World.getAddNPCQueue().splice(0).forEach((npc) => h.core.World.getNpcs().add(npc));
  h.core.World.getRemoveNPCQueue().splice(0).forEach((npc) => h.core.World.getNpcs().remove(npc));
};

const owned = (f, id) => [...h.core.World.getNpcs()].find((npc) => npc?.isRegistered?.() && npc.getOwner?.() === f.player
  && (id === undefined ? OURS(npc.getId()) : npc.getId() === id || npc.getNpcTransformationId() === id)) ?? null;
const kill = (f, npc) => h.PM.emitNpcDeath({ killer: f.player, npc, npcId: npc.getId(), location: { x: npc.getLocation().getX(), y: npc.getLocation().getY(), z: npc.getLocation().getZ() } });

/** The client's hit that ends `npc`: `by`'s damage, no Hitpoints left, and the world's own death task, `ticks` of it. */
function slay(f, npc, ticks = 0, by = f.player) {
  npc.getCombat().addDamage(by, npc.getHitpoints());
  npc.setHitpoints(0);
  h.ticks(f, ticks);
}

module.exports = { ...W, slay, Scenes, STOPS, CUTSCENE, KNIGHT, SOLUS, MINE_EXIT, partners, setup, hunt, scanned, finale, boxes, owned, kill };
