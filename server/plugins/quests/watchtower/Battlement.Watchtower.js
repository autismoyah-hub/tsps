/**
 * The battlement of Gu'Tanoth (docs/quests/watchtower/README.md, "The battlement"): the guard's call, the climb, and the
 * climb the player makes by themselves once the guards have their rock cake. Ticks: rsprox.com c526cb2390354bd5854b3d1e4a3718ce.
 */
const WALL = Object.freeze({ id: 2832, x: 2507 });
const WEST = 2506, EAST = 2508;
/** Where the player climbs from after the cake, also when they had clicked the wall's other tile (2021-2039 of 34f6e1d0). */
const AFTER_CAKE = Object.freeze([WEST, 3011]);
const CLIMB_TICKS = 2;

module.exports = ({ core, ObstacleRunner, later, sound, anim, climbSound, guardId, talk, mayPass }) => {
  /** The wall answers two ticks after the player's last step, and at once to a player who was standing (426 of 4949afde). */
  function settle(player) {
    const movement = player.getMovementQueue();
    if (movement.didMoveThisCycle()) return 2;
    return movement.didMovePreviousCycle() ? 1 : 0;
  }

  const gone = (player) => player.isRegistered?.() === false || player.isDyingReturn?.() === true || player.getHitpoints() <= 0;

  /** The wait each player is in: clicked again during it, only the last click answers. */
  const waits = new WeakMap();
  /** Runs `act` after `ticks`, unless the player has gone, moved on or opened something by then. */
  function unlessLeft(player, ticks, act) {
    const wait = {};
    waits.set(player, wait);
    if (ticks === 0) return act();
    const at = player.getLocation().clone(), teleports = player.getTeleportSerial();
    later(player, ticks, () => {
      if (waits.get(player) !== wait || gone(player) || player.busy() || player.getTeleportSerial() !== teleports || !player.getLocation().equals(at)) return;
      act();
    });
  }

  function climb(player, object, wait) {
    const from = player.getLocation();
    const west = from.getX() < WALL.x;
    const y = Math.min(3012, Math.max(3011, from.getY()));
    const start = [west ? WEST : EAST, y], end = [west ? EAST : WEST, y];
    const there = from.getX() === start[0] && from.getY() === y;
    ObstacleRunner.run({ player, object }, [
      ...(there ? [] : [{ walk: [start], arrive: true }]),
      ...(there && wait === 0 ? [] : [{ wait: there ? wait : 2 }]),
      { run: () => sound(player, climbSound) },
      { move: end, anim, delay: 30, speed: [30, 90], dir: west ? "east" : "west", ticks: CLIMB_TICKS },
    ]);
  }

  /** The nearer of the two guards, by the straight line (6579: both are four tiles off, and the one nearly level with the player calls). */
  function nearestGuard(player) {
    const at = player.getLocation();
    const away = (npc) => [npc.getLocation().getX() - at.getX(), npc.getLocation().getY() - at.getY()];
    const length = (npc) => { const [x, y] = away(npc); return x * x + y * y; };
    return [...core.World.getNpcs()]
      .filter((npc) => npc?.isRegistered?.() && npc.getId() === guardId && npc.getLocation().getZ() === at.getZ() && Math.max(...away(npc).map(Math.abs)) <= 8)
      .sort((a, b) => length(a) - length(b))[0] ?? null;
  }

  /** "A nearby guard calls you over.": the player walks to the nearest guard, who talks as they get there (6579-6581). */
  function callOver(player) {
    player.sendMessage("A nearby guard calls you over.");
    const guard = nearestGuard(player);
    if (!guard) return talk({ player, npc: null });
    player.getMovementQueue().walkToEntity(guard, () => talk({ player, npc: guard }));
  }

  /** Climb-over on the wall: from the city only once the guards have their cake. */
  function click({ player, object }) {
    const at = object?.getLocation?.();
    if (!at || at.getX() !== WALL.x || at.getZ() !== 0) return false;
    if (ObstacleRunner.isBusy(player)) return true;
    const wait = settle(player);
    if (player.getLocation().getX() < WALL.x && !mayPass(player)) unlessLeft(player, wait, () => callOver(player));
    else climb(player, object, wait);
    return true;
  }

  /** The guard's last line continued: back to the wall and over it, two ticks after arriving (6629-6633). */
  function afterCake(player) {
    const here = player.getLocation();
    if (!mayPass(player) || here.getZ() !== 0 || here.getX() >= WALL.x) return;
    const [x, y] = AFTER_CAKE;
    const object = core.MapObjects.get(WALL.id, new core.Location(WALL.x, y, 0), null);
    if (!object) return;
    const teleports = player.getTeleportSerial();
    // Taken elsewhere on the way: the walk ends there, instead of finding its way back to the wall.
    const taken = () => gone(player) || player.getTeleportSerial() !== teleports;
    player.getMovementQueue().walkToTile(new core.Location(x, y, 0), () => {
      if (!taken() && !player.busy() && !ObstacleRunner.isBusy(player)) climb(player, object, settle(player));
    }, undefined, { approach: taken });
  }

  return { click, afterCake };
};
