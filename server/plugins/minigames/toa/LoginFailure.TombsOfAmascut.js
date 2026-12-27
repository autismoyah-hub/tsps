"use strict";

/**
 * The failure a player logs in to after using Logout in a solo Entry challenge with unlimited attempts.
 *
 * rsprox.net 231/00390, ticks 0-9 (main game), probably the login after the logout at the end of 231/00389
 * (t121 zero invocations, t130 Entry, t604-607 logout in Crondis, damage taken 15 in both):
 *   0  no welcome screen; dark minimap, then raid panel and black fade
 *   3  "You failed to survive the Tombs of Amascut.", silence and the failure jingle
 *   6  moved to the lobby, facing north, every level at its base, the raid's damage taken back to 0
 *   7  the minimap lit, then the fade in, the lobby's music
 *   9  the fade overlay closed, the lobby's party overlay open
 * What the player carried was still theirs, with no line of the retrieval chest.
 *
 * Ours, for want of a recording:
 * - Until tick 6 live has the player at (3375, 5152, 2), a spot of its own copy of the map. Here they are in the lobby from
 *   the login on, as everyone back from a raid that is over: under the black nothing shows it, whatever a login gives back
 *   to a full inventory falls where they can take it, and no save, crash or logout can leave them on that spot.
 * - Clicks on the world do nothing until tick 6; the inventory works. A death, a teleport or any other move ends the scene
 *   where it is, and a death on the undisturbed starting tile before tick 6 is the raid's: it keeps the items.
 */

const Shared = require("./Shared.TombsOfAmascut");
const Raid = require("./RaidState.TombsOfAmascut");
const { taken } = require("../../world/Landing");

const { INTERFACE, SCRIPT, VARBIT } = Shared;

const STEP = { FAILED: 3, LOBBY: 6, LIT: 7, DONE: 9 };
const FADE_OVERLAY = 174;
const FADE_MESSAGE_UID = (FADE_OVERLAY << 16) | 4;
/** Script 948 to an opaque black in no time. */
const BLACK_AT_ONCE = [0, 0, 0, 0, 0];
const MINIMAP_DARK = 2;
/** 231/00390 tick 3: jingle 90 lasts 4,718 ms. */
const FAILURE_JINGLE_MS = 4718;
/** Clicks on the inventory, which "player:world-input" hears of as well. */
const OWN_ITEMS = new Set(["inventory_action", "inventory_use_on"]);

/** Player -> their scene: { tick, serial, fade, releaseMusic }. `tick` is -1 until the login's game window is up. */
const scenes = new WeakMap();

const holds = (player) => scenes.has(player);

/** Check between World ticks too. The killing blow itself must not disqualify an in-place death. */
function inTheDark(player) {
  const scene = scenes.get(player);
  if (!scene || scene.tick >= STEP.LOBBY) return false;
  return guarded(player, scene, () => displaced(player, scene) ? cutShort(player, scene) : true);
}

/** At the login, with the player already in the lobby. */
function begin(player) {
  const scene = { tick: -1, serial: null, fade: null, releaseMusic: null };
  guarded(player, scene, () => {
    const previous = scenes.get(player);
    if (previous) end(player, previous, true);
    scene.serial = player.getTeleportSerial();
    scene.releaseMusic = player.getSession().holdAreaMusic();
    scenes.set(player, scene);
    // Bootstrap completes synchronously or throws. Own the next turn before handing back to login,
    // even when the game window never opens. Cancelling the player's tasks must not cancel this one.
    Shared.repeat(scene, 1, () => guarded(player, scene, () => step(player, scene)));
  });
}

/** Only a successful handoff to bootstrap or the next tick may leave a scene running. */
function guarded(player, scene, action) {
  let completed = false;
  try {
    const result = action();
    completed = true;
    return result;
  } finally {
    if (!completed) end(player, scene, true);
  }
}

/** "player:bootstrap-complete": the game window is up, and nothing sent before it is on it. */
function start({ player }) {
  const scene = scenes.get(player);
  if (!scene || scene.tick !== -1) return;
  guarded(player, scene, () => bootstrap(player, scene));
}

function bootstrap(player, scene) {
  if (gone(player, scene)) {
    cutShort(player, scene);
    return;
  }
  scene.tick = 0;
  player.getPacketSender().sendVarbit(VARBIT.MINIMAP_STATE, MINIMAP_DARK);
  mount(player, scene, INTERFACE.RAID_HUD);
  fade(player, scene, BLACK_AT_ONCE);
}

/** The sender records a mount before sending its packet. Keep the handle even if that send fails. */
function mount(player, scene, group, options) {
  const sender = player.getPacketSender();
  const target = Shared.OVERLAY_ATMOSPHERE_UID;
  const before = sender.getSubInterfaceAt(target);
  try {
    scene.fade = sender.mountSubInterface(target, group, 1, options);
  } catch (error) {
    const current = sender.getSubInterfaceAt(target);
    if (current !== before && current?.groupId === group) scene.fade = current;
    throw error;
  }
}

/** As live sends every fade: its message emptied and the health overlay hidden with it. */
function fade(player, scene, args) {
  const sender = player.getPacketSender();
  sender.sendString("", FADE_MESSAGE_UID);
  mount(player, scene, FADE_OVERLAY, { postScripts: [{ scriptId: SCRIPT.FADE, args }] });
  Shared.api().emitCustomEvent("boss-hud:reset", { player });
}

function displaced(player, scene) {
  return player.isTeleportingReturn() || player.getForceMovement() != null
    || player.getTeleportSerial() !== scene.serial || !player.getLocation().equals(Shared.loc(Shared.LOBBY_RETURN));
}

function gone(player, scene) {
  return taken(player) || displaced(player, scene);
}

/** One tick of the scene; false once it is over. */
function step(player, scene) {
  if (scenes.get(player) !== scene) return false;
  if (scene.tick === -1) return end(player, scene, true);
  if (!player.isRegistered()) return end(player, scene);
  if (gone(player, scene)) return cutShort(player, scene);
  scene.tick++;
  const sender = player.getPacketSender();
  if (scene.tick === STEP.FAILED) {
    player.sendMessage("You failed to survive the Tombs of Amascut.");
    player.getSession().silenceMusic();
    sender.sendJingle(Shared.JINGLE.FAILURE, FAILURE_JINGLE_MS);
  } else if (scene.tick === STEP.LOBBY) {
    settle(player);
    player.moveTo(Shared.loc(Shared.LOBBY_RETURN));
    player.setDirection(Shared.core().Direction.NORTH);
    scene.serial = player.getTeleportSerial();
  } else if (scene.tick === STEP.LIT) {
    light(player, scene);
    fade(player, scene, [0, 0, 0, 255, Shared.FADE_CYCLES]);
  } else if (scene.tick === STEP.DONE) {
    return end(player, scene);
  }
  return true;
}

/** What the failure does to the player, once: levels at their base and the client's damage counter at 0. */
function settle(player) {
  Raid.restoreStats(player);
  player.getPacketSender().sendVarbit(VARBIT.DAMAGE_TAKEN, 0);
}

function light(player, scene) {
  player.getPacketSender().sendVarbit(VARBIT.MINIMAP_STATE, 0);
  scene.releaseMusic();
}

/** Over: only its own overlay closes. The lobby opens its party overlay for whoever is there ("toa:login-failure-over"). */
function end(player, scene, repair = false) {
  scene.releaseMusic?.();
  if (scenes.get(player) !== scene) return false;
  scenes.delete(player);
  try {
    if (repair) player.getPacketSender().sendVarbit(VARBIT.MINIMAP_STATE, 0);
  } finally {
    if (scene.fade) {
      try {
        player.getPacketSender().closeSubInterfaceMount(scene.fade);
      } catch (error) {
        // A one-shot failure before the close still leaves our exact mount to remove.
        player.getPacketSender().closeSubInterfaceMount(scene.fade);
        throw error;
      }
    }
  }
  Shared.api().emitCustomEvent("toa:login-failure-over", { player });
  return false;
}

/** Something else has the player now: a death settles their levels itself. */
function cutShort(player, scene) {
  try {
    if (scene.tick < STEP.LOBBY && player.getHitpoints() > 0) settle(player);
  } finally {
    end(player, scene, scene.tick < STEP.LIT);
  }
  return false;
}

/** A logout, whoever asked for it: the failure is settled in the save, and the next login is an ordinary one. */
function loggedOut({ player }) {
  const scene = scenes.get(player);
  if (scene) cutShort(player, scene);
}

/** "player:death-began", before it is asked whether the items drop. */
function deathBegan({ player }) {
  if (inTheDark(player)) Raid.tombsDeaths.add(player);
}

/** "player:world-input": nothing in the lobby is clicked, and nobody walks, in the dark. Their own items they can use. */
function holdWorldInput(input) {
  if (inTheDark(input.player) && !OWN_ITEMS.has(input.packet.type)) input.handled = true;
}

module.exports = function registerLoginFailure(api) {
  Shared.bind(api);
  api.onCustomEvent("player:bootstrap-complete", start);
  api.onCustomEvent("player:world-input", holdWorldInput);
  api.onCustomEvent("player:death-began", deathBegan);
  api.onPlayerLogout(loggedOut);
};

Object.assign(module.exports, { begin, holds, STEP });
