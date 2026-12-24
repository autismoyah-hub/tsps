// Breaking off a balloon flight or a scene of Enlightened Journey: what enlightened-journey-flight-interrupts and
// enlightened-journey-scene-interrupts share. Real players, packets, maps and every plugin.
const assert = require("node:assert/strict");
const h = require("../quest-capture-harness.cjs");
const Controls = require("../../plugins/world/balloontransport/Controls.BalloonTransport");

const LUMBRIDGE = [3222, 3218], FADE = 174, INVENTORY = 149, INVENTORY_TAB = (161 << 16) | 79;
const VARBITS = { cutscene: 542, minimap: 6719, sidepanel: 12154, tli: 12139 };

const at = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY()];
const mounted = (f, group) => f.player.getPacketSender().subInterfaceTargets.has(group);
const lastVarbit = (f, id) => f.calls.findLast(({ name, args }) => name === "sendVarbit" && args[0] === id)?.args[1];
const musicHeld = (f) => f.player.getAttribute(h.core.PlayerSession.MUSIC_HOLD_ATTRIBUTE) === true;

/** One actor's test scope: `each` runs `play` with it and takes the actor out of the world after, so a sweep over the ticks stays quick. */
async function each(play) {
  const hooks = [];
  try { return await play({ after: (hook) => hooks.push(hook) }); } finally {
    for (const hook of hooks.reverse()) hook();
    h.core.World.getNpcs().releaseHeldSlots(); // as the world does at the end of a cycle
  }
}

const INTERRUPTIONS = {
  death: (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
  teleport: (f) => h.core.TeleportHandler.teleport(f.player, new h.core.Location(...LUMBRIDGE, 0), h.core.TeleportType.NORMAL, false),
  move: (f) => f.player.moveTo(new h.core.Location(...LUMBRIDGE, 0)),
};

const near = (f, [x, y]) => Math.abs(at(f)[0] - x) < 12 && Math.abs(at(f)[1] - y) < 12;

/** Plays on after an interruption: in Lumbridge for good, and from then on nothing of the flight or scene is left. */
function left(f, what) {
  let away = null;
  for (let i = 0; i < 25; i++) {
    h.tick(f);
    if (near(f, LUMBRIDGE)) away ??= f.tick;
    if (away === null) continue;
    assert.ok(near(f, LUMBRIDGE), `${what}: pulled back to ${at(f)}`);
    if (f.tick > away) clean(f, `${what}, ${f.tick - away} after`);
  }
  assert.ok(away, `${what}: still at ${at(f)}`);
}

/** Nothing holds the player. */
function clean(f, what) {
  const { player } = f;
  assert.equal(player.getMovementQueue().isMovementBlocked(), false, `${what}: held`);
  assert.equal(player.isUntargetable(), false, `${what}: untargetable`);
  assert.equal(musicHeld(f), false, `${what}: the music is held`);
  assert.equal(mounted(f, FADE), false, `${what}: the fade overlay is up`);
  assert.equal(player.getPacketSender().subInterfaceTargets.get(INVENTORY)?.targetUid ?? INVENTORY_TAB, INVENTORY_TAB, `${what}: no inventory tab`);
  for (const [name, id] of Object.entries(VARBITS)) assert.equal(lastVarbit(f, id) ?? 0, 0, `${what}: ${name}`);
  assert.equal(Controls.inFlight(player), false, `${what}: still in flight`);
}

module.exports = { h, Controls, LUMBRIDGE, FADE, INTERRUPTIONS, at, mounted, lastVarbit, musicHeld, each, left, clean };
