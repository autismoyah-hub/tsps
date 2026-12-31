// What the tests of The Path of Glouphrie's scenes share: the cast and the packets of a scene in tiles of the map it copies, and every way out.
const assert = require("node:assert/strict");
const h = require("../quest-capture-harness.cjs");

const CUTSCENE = 542, MINIMAP = 6719, STAGE = 15288;
const NPC_HEAD = (231 << 16) | 2, PLAYER_HEAD = (217 << 16) | 2;
const varbit = (f, id) => f.player.getPacketSender().getVarbit(id);

function source(player, at) {
  const area = player.getPrivateArea?.();
  const tile = area?.toSource && area.contains(at) ? area.toSource(at) : at;
  return [tile.getX(), tile.getY(), tile.getZ()];
}
/** Where a mobile stands, on the map's own tiles whether or not it is in a copy of them. */
const where = (mobile) => source(mobile, mobile.getLocation());
/** The player's own actor of a scene. */
const cast = (f, id) => [...h.core.World.getNpcs()].find((npc) => npc?.getId?.() === id && npc.getOwner?.() === f.player && npc.isRegistered()
  && npc.getPrivateArea() && npc.getPrivateArea() === f.player.getPrivateArea());

/** The harness's tick moves only the player: here the actors of their scene walk as well. */
const playerTick = h.tick;
h.tick = (f) => {
  playerTick(f);
  const area = f.player.getPrivateArea?.();
  if (area) for (const npc of h.core.World.getNpcs()) if (npc?.getPrivateArea?.() === area && npc.isRegistered()) {
    npc.getMovementQueue().process();
    npc.resetUpdating();
  }
};

/** Records what the scene sends as [tick, kind, ...], and the head over each line, in `f.cut` and `f.heads`. */
function watch(f) {
  const { World, Location } = h.core, sender = f.player.getPacketSender();
  const tile = (x, y) => source(f.player, new Location(x, y, 0)).slice(0, 2);
  f.cut = [];
  f.heads = {};
  for (const [name, note] of [
    ["sendCameraReset", () => ["reset"]],
    ["sendCameraMoveTo", (x, y, height) => ["move", ...tile(x, y), height]],
    ["sendCameraLookAt", (x, y, height) => ["look", ...tile(x, y), height]],
    ["sendJingle", (id, length = 0) => ["jingle", id, length]],
    ["sendSound", (id, _volume, delay) => ["sound", id, delay]],
    ["sendSong", (id) => ["song", id]],
    ["sendGraphic", (graphic) => ["graphic", graphic.id]],
    ["sendObjectAnimation", (object, animation) => ["loc", object.getId(), animation.getId()]],
    ["mountSubInterface", (uid, id) => (id !== 174 && uid === ((161 << 16) | 1) ? ["overlay", id] : null)],
  ]) {
    const real = sender[name].bind(sender);
    sender[name] = (...args) => {
      const row = note(...args);
      if (row) f.cut.push([f.tick, ...row]);
      return real(...args);
    };
  }
  const animate = sender.sendInterfaceAnimation.bind(sender);
  sender.sendInterfaceAnimation = (uid, animation) => { f.heads[uid] = animation; return animate(uid, animation); };
  return World;
}
/** The recorded packets of these kinds, ticks counted from `from`. */
const sent = (f, from, ...kinds) => f.cut.filter(([tick, kind]) => tick >= from && kinds.includes(kind)).map(([tick, ...what]) => [tick - from, ...what]);

/** Ticks until the line that starts with `text`, a thought's colour aside, is up. */
function until(f, text, limit = 60) {
  const up = () => h.shown(f)?.text?.replace(/^<col=\w+>/, "").startsWith(text);
  for (let i = 0; i < limit && !up(); i++) h.tick(f);
  assert.ok(up(), `"${text}" and not ${JSON.stringify(h.shown(f))}`);
}

/** Plays `lines` ([speaker, start of the text, head]) and returns the ticks waited for each since the start or the last continue. */
async function play(f, lines) {
  const waits = [];
  let since = f.tick;
  for (const [who, text, head] of lines) {
    until(f, text);
    waits.push(f.tick - since);
    assert.equal(h.shown(f).who, who, text);
    assert.equal(f.heads[who === "PLAYER" ? PLAYER_HEAD : NPC_HEAD], head, text);
    await h.continueLine(f);
    since = f.tick;
  }
  return waits;
}

function assertFree(f) {
  assert.deepEqual([varbit(f, CUTSCENE), varbit(f, MINIMAP), f.player.getNpcTransformationId()], [0, 0, -1]);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  assert.equal(f.player.getPrivateArea(), null);
  assert.equal(h.shown(f), null);
}

const LUMBRIDGE = [3222, 3218, 0];
const WAYS_OUT = {
  "a teleport": (f) => f.player.moveTo(new h.core.Location(...LUMBRIDGE)),
  "a death": (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
};
/** Takes the player out of a scene and lets the world run on: the scene must be gone and hold nothing. */
function takeOut(f, way) {
  WAYS_OUT[way](f);
  h.ticks(f, 45);
  const [x, y, z] = where(f.player);
  assert.ok(z === 0 && Math.max(Math.abs(x - LUMBRIDGE[0]), Math.abs(y - LUMBRIDGE[1])) <= 12, `${way}: in Lumbridge, not ${[x, y, z]}`);
  assertFree(f);
}
/** A connection lost in the scene: where the player is saved. */
function logOut(f) {
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  f.player.getArea()?.leave(f.player, true);
  return where(f.player);
}
const logIn = (f) => h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });

module.exports = { STAGE, CUTSCENE, WAYS_OUT: Object.keys(WAYS_OUT), varbit, where, cast, watch, sent, until, play, assertFree, takeOut, logOut, logIn };
