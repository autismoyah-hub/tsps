/**
 * Regicide: the catapult north of Tyras's camp, as the user's capture "Regicide" (rev 243.1) plays it.
 *
 * - A cooked rabbit used on the guard (1114): the player's "Here, I cooked this for you." (Talk's variant).
 * - His "You cooked me a rabbit!" continued: a fade to black, the rabbit gone (t4406); two ticks on
 *   regicide_given_rabbit hides him (t4408); the fade lifts the tick after (t4409) and closes two later
 *   (t4411). He is back 86 ticks after he went (t4494).
 * - The fused barrel bomb on the catapult (3978) while he is away (t4418): busy, a forced walk to the winch,
 *   regicide_catapultwind with the catapult's wind_catapult/winddown_catapult and catapult_winch (t4429);
 *   back round to load it, human_pickupfloor with unlitbarrel and the bomb gone (t4439), human_createfire
 *   (t4440); round to the lever, regicide_catapault_trigger with trigger_catapult/fire_catapult,
 *   catapult_fire and the barrel's flight over the trees (t4447).
 * - The tent (t4452-t4464): the player at (2314,4550,0) by the king's tent, the barrel coming in with
 *   barrel_incoming and its explosion (t4453); the tent catches (its locs replaced as the capture lists them,
 *   data/tent.json), propbarrel_exploding and bigfire (t4456-t4458); stage 12, busy off and the player back
 *   at (2183,3185,0) at t4464.
 * - The tent door (3980) before the end: the tent guard's "You cannot pass!" (Talk's variant).
 *
 * Ours (no capture, no Wiki): no tinderbox ("You need a tinderbox to light the fuse."), the catapult after
 * Tyras ("I think I've done enough damage with that."), the guard's return after a relog (at once), the
 * tent door after stage 12 (nothing).
 */
const { STAGE, NPC, ITEM, LOC, SEQ, SOUND, FADE } = require("./Common.Regicide");
const TENT = require("./data/tent.json");
const { settleAtShutdown } = require("../QuestShutdown");

const TILE = Object.freeze({
  WINCH: [2187, 3185], LOAD: [2185, 3188], LEVER: [2183, 3185],
  TENT: [2314, 4550, 0], BACK: [2183, 3185, 0],
});
/** The walk round the catapult (t4422-t4445). */
const PATHS = Object.freeze({
  TO_WINCH: [[2185, 3188], [2186, 3188], [2187, 3188], [2187, 3187], [2187, 3186], [2187, 3185]],
  TO_LOAD: [[2187, 3186], [2187, 3187], [2187, 3188], [2186, 3188], [2185, 3188]],
  TO_LEVER: [[2184, 3188], [2183, 3188], [2183, 3187], [2183, 3186], [2183, 3185]],
});
const CATAPULT = Object.freeze({ TRIGGER: [2184, 3183, 0], ARM: [2185, 3183, 0], WINCH: [2186, 3183, 0] });
const LOC_ANIM = Object.freeze({ WIND: 1220, WINDDOWN: 1228, UNLIT: 1222, TRIGGER: 1221, FIRE: 1227 });
const SPOT = Object.freeze({ FLIGHT: 286, EXPLODING: 287 });
const GUARD_AWAY_TICKS = 86;
const LAZY_GUARD_TRANSFORM = 8762;
const CATAPULT_LOCS = new Set([3976, 3977, 3978]);

function at(ctx, [x, y, z = 0]) {
  const { Location } = ctx.api.core;
  return new Location(x, y, z);
}

// ---- the guard ------------------------------------------------------------------------------
function rabbitOnGuard(ctx, event) {
  const { common, talk } = ctx;
  const { player, itemId } = event;
  const id = event.target?.getId?.();
  if (!player || (itemId !== ITEM.COOKED_RABBIT && itemId !== ITEM.ROAST_RABBIT) || (id !== NPC.LAZY_GUARD && event.npcId !== LAZY_GUARD_TRANSFORM)) return;
  if (common.stage(player) !== STAGE.BOOK || common.flag(player, "GIVEN_RABBIT")) return;
  event.handled = true;
  const rabbit = common.clicked(event);
  if (rabbit) talk.rabbitOnGuard(player, event.target, rabbit);
}

/** t4405-t4411, raised by Talk as his line is continued. The rabbit used on him goes, or none; a talk picks none out, so any held. */
function bribed(ctx, { player, offered }) {
  const { common, away } = ctx;
  if (!offered?.valid()) return;
  const { id: rabbit, slot } = offered;
  if (!common.takeFrom(player, slot, rabbit)) return;
  const release = common.holdBusy(player, () => true);
  const sender = player.getPacketSender();
  const mount = !sender.getSubInterfaceAt(common.ATMOSPHERE_UID) && common.fade(player, FADE.TO_BLACK);
  common.later(player, 2, () => common.setFlag(player, "GIVEN_RABBIT"));
  common.later(player, 3, () => {
    release();
    if (mount && sender.getSubInterfaceAt(mount.targetUid) === mount) common.fade(player, FADE.FROM_BLACK, { close: 2 });
  });
  const token = { rabbit };
  away.set(player, token);
  common.later(player, 2 + GUARD_AWAY_TICKS, () => {
    if (away.get(player) !== token) return;
    away.delete(player);
    common.setFlag(player, "GIVEN_RABBIT", false);
  });
}

// ---- the catapult ---------------------------------------------------------------------------
function locAnim(ctx, player, [x, y, z], id) {
  const { GameObject, Animation } = ctx.api.core;
  const object = new GameObject(LOC.CATAPULT_LEVER, at(ctx, [x, y, z]), 10, 0, null);
  player.getPacketSender().sendObjectAnimation(object, new Animation(id));
}

/** Straight steps from the player's tile to `to` (live's route ends at (2184,3188), t4421). */
function approach(player, [tx, ty]) {
  const here = player.getLocation();
  const path = [];
  for (let x = here.getX(), y = here.getY(), n = 0; (x !== tx || y !== ty) && n < 16; n++) {
    x += Math.sign(tx - x); y += Math.sign(ty - y);
    path.push([x, y]);
  }
  return path;
}

/** Player part-way through the shot -> its phase: a logout or a server stop settles it (bomb gone, stage 12, back by the catapult). */
function settleShot(ctx, player) {
  const { firing, common } = ctx;
  const phase = firing.get(player);
  if (!firing.delete(player)) return;
  // The bomb used on it dropped before it was loaded: no shot.
  if (!phase.loaded && (!phase.bomb.valid() || !common.takeFrom(player, phase.bomb.slot, ITEM.BOMB_FUSED))) return;
  common.advance(player, STAGE.TYRAS);
  common.moveTo(player, TILE.BACK);
}

/**
 * A shot cut short by death or a teleport (ObstacleRunner finishes with completed false; a logout fast-forwards it
 * instead): once fired it counts, as at logout but without the move; before that the bomb is handed back if it
 * was already loaded. Ours: no recording of either.
 */
function cancelShot(ctx, player, phase) {
  const { firing, common } = ctx;
  if (firing.get(player) !== phase || !firing.delete(player)) return;
  if (phase.fired) {
    common.advance(player, STAGE.TYRAS);
    // Still at the tent (a logout sweep that cancelled rather than fast-forwarded): back by the catapult.
    const here = player.getLocation();
    if (here.getX() === TILE.TENT[0] && here.getY() === TILE.TENT[1]) common.moveTo(player, TILE.BACK);
  } else if (phase.loaded) common.give(player, ITEM.BOMB_FUSED);
}

function fire(ctx, player, bomb) {
  const { firing, common } = ctx;
  const { Projectile } = ctx.api.core;
  const start = approach(player, [2184, 3188]);
  const phase = { bomb, loaded: false, fired: false };
  firing.set(player, phase);
  const shot = common.run(player, [
    start.length ? { walk: start } : null,
    { walk: PATHS.TO_WINCH },
    { face: [2187, 3188] },
    { wait: 2 },
    { anim: SEQ.CATAPULT_WIND },
    { run: () => {
      locAnim(ctx, player, CATAPULT.WINCH, LOC_ANIM.WIND);
      locAnim(ctx, player, CATAPULT.ARM, LOC_ANIM.WINDDOWN);
      common.sound(player, SOUND.catapult_winch);
    } },
    { wait: 3 },
    { walk: PATHS.TO_LOAD },
    { face: [2185, 3187] },
    { wait: 2 },
    { anim: SEQ.PICKUP },
    { run: () => {
      // Dropped or moved on the way round: there is nothing to load, and the shot ends here.
      if (!bomb.valid() || !common.takeFrom(player, bomb.slot, ITEM.BOMB_FUSED)) return shot.finish(false);
      locAnim(ctx, player, CATAPULT.ARM, LOC_ANIM.UNLIT);
      phase.loaded = true;
    } },
    { wait: 1 },
    { anim: SEQ.CREATE_FIRE },
    { wait: 1 },
    { walk: PATHS.TO_LEVER },
    { face: [2183, 3184] },
    { wait: 1 },
    { anim: SEQ.CATAPULT_TRIGGER },
    { run: () => {
      // Heights 550 -> 300 in the capture, sent in quarters.
      new Projectile(at(ctx, [2185, 3185, 0]), at(ctx, [2186, 3142, 0]), null, SPOT.FLIGHT, 50, 220, 138, 75, null).withAngle(30).withProgress(0).sendProjectile();
      locAnim(ctx, player, CATAPULT.TRIGGER, LOC_ANIM.TRIGGER);
      locAnim(ctx, player, CATAPULT.ARM, LOC_ANIM.FIRE);
      common.sound(player, SOUND.catapult_fire);
      phase.fired = true;
    } },
    { wait: 5 },
    { tele: TILE.TENT },
    { wait: 1 },
    { run: () => tentScene(ctx, player) },
    { wait: 11 },
    { run: () => { firing.delete(player); common.advance(player, STAGE.TYRAS); } },
    { tele: TILE.BACK },
  ], { busyVarbit: true, onFinish: (completed) => { if (!completed) cancelShot(ctx, player, phase); } });
}

/** t4453-t4458 at the tent. */
function tentScene(ctx, player) {
  const { common } = ctx;
  const { Graphic, Projectile, GameObject, Animation } = ctx.api.core;
  const sender = player.getPacketSender();
  sender.sendGraphic(new Graphic(SPOT.EXPLODING, 100, 194), at(ctx, TILE.TENT));
  new Projectile(at(ctx, [2314, 4562, 0]), at(ctx, [2314, 4551, 0]), null, SPOT.FLIGHT, 10, 100, 112, 75, null).withAngle(30).withProgress(0).sendProjectile();
  common.sound(player, SOUND.barrel_incoming, 35);
  for (const [tick, changes] of Object.entries(TENT.ticks)) {
    common.later(player, Number(tick) - 4453, () => {
      for (const change of changes) {
        const object = new GameObject(change.add ?? 0, at(ctx, change.at), change.shape, change.rotation, null);
        if (change.del) sender.sendObjectRemoval(object);
        else if (change.anim != null) sender.sendObjectAnimation(object, new Animation(change.anim));
        else sender.sendObject(object);
      }
      if (tick === "4456") common.sound(player, SOUND.bigfire);
    });
  }
}

function bombOnCatapult(ctx, event) {
  const { common, talk } = ctx;
  const { player, itemId, objectId } = event;
  if (!player || !CATAPULT_LOCS.has(objectId) || itemId !== ITEM.BOMB_FUSED) return;
  event.handled = true;
  if (common.stage(player) !== STAGE.BOOK) return common.message(player, "I think I've done enough damage with that.");
  if (!common.flag(player, "GIVEN_RABBIT")) {
    const guard = nearest(ctx, player, NPC.LAZY_GUARD, 12);
    talk.play(player, NPC.LAZY_GUARD, talk.V.CATAPULT_REFUSED, guard);
    return;
  }
  if (!common.has(player, ITEM.TINDERBOX)) return common.message(player, "You need a tinderbox to light the fuse.");
  const bomb = common.clicked(event);
  if (bomb) fire(ctx, player, bomb);
}

function nearest(ctx, player, id, range) {
  const { api } = ctx;
  const here = player.getLocation();
  let best = null, bestDistance = Infinity;
  for (const npc of api.core.World?.getNpcs?.() ?? []) {
    if (!npc || npc.getId() !== id) continue;
    const there = npc.getLocation();
    if (there.getZ() !== here.getZ()) continue;
    const distance = Math.max(Math.abs(there.getX() - here.getX()), Math.abs(there.getY() - here.getY()));
    if (distance <= range && distance < bestDistance) { best = npc; bestDistance = distance; }
  }
  return best;
}

// ---- the tent door --------------------------------------------------------------------------
function tentDoor(ctx, event) {
  const { common, talk } = ctx;
  const { player, objectId } = event;
  if (!player || objectId !== LOC.TENT_DOOR) return;
  event.handled = true;
  if (common.stage(player) >= STAGE.TYRAS) return;
  talk.play(player, NPC.TENT_GUARD, talk.V.TENT_ENTER, nearest(ctx, player, NPC.TENT_GUARD, 10));
}

function logout(ctx, { player }) {
  const { away, common } = ctx;
  // The guard is back on login (Common.login clears regicide_given_rabbit), so a logout while he is away and before
  // the shot hands the rabbit back to be given again. Ours: no capture of a relog in that window.
  const token = away.get(player);
  if (away.delete(player) && common.stage(player) === STAGE.BOOK) common.give(player, token.rabbit);
  settleShot(ctx, player);
}

// A save made in that window (a server stop) has the rabbit with the player: the login finds the guard back then too.
function savedItems(ctx, { player, items }) {
  const { away, common, api } = ctx;
  const token = away.get(player);
  if (token && common.stage(player) === STAGE.BOOK) items.push(new api.core.Item(token.rabbit, 1));
}

function createContext(api, common, talk) {
  return {
    api, common, talk,
    away: new WeakMap(),
    firing: new WeakMap(),
  };
}

function register(api, ctx) {
  api.onItemOnNpc(rabbitOnGuard.bind(null, ctx), { noted: false });
  api.onItemOnObject(bombOnCatapult.bind(null, ctx), { noted: false });
  api.onObjectInteraction(tentDoor.bind(null, ctx));
  api.onCustomEvent("regicide:guard-bribed", bribed.bind(null, ctx));
  api.onPlayerLogout(logout.bind(null, ctx));
  settleAtShutdown(api, settleShot.bind(null, ctx));
  api.onCustomEvent("persistence:window-items", savedItems.bind(null, ctx));
}

module.exports = { register, createContext, TILE, PATHS, GUARD_AWAY_TICKS };
