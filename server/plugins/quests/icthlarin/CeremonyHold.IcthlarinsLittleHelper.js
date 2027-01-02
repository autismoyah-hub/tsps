"use strict";

/**
 * Icthlarin's Little Helper: what the client is held in while the ceremony scene plays, and its release
 * (rsprox.com 594ee603fa97475c94a2ed51f6668b11, t2176-2229).
 *
 * Taken together on the scene's first tick and given back together on its last, or as the player leaves the copy.
 * Only what is still the scene's own goes back: a newer cutscene, camera, minimap, busy or view write stays.
 */
const { CAMERA_RATES } = require("../QuestScenes");

const BUSY = 12393;
/** fov_clamp and draw_distance_max_override; settings_set_draw_distance makes the client read the second. */
const VIEW_VARBITS = [[4606, 3], [18141, 1]];
const SET_DRAW_DISTANCE_SCRIPT = 6021;
/** option_areasounds_override and areasounds_override: the area sounds at a quarter. */
const AREA_SOUND_VARPS = [[5589, 25], [5588, 1]];
const SHAKE_AXES = [0, 1, 2, 3, 4];

function createCeremonyHold(api, Scenes) {
  const { ActionDialogue, DialogueChainBuilder, StatementDialogue } = api.core;
  const holds = new WeakMap();

  function take(player) {
    const out = player.getPacketSender(), hold = {};
    holds.set(player, hold);
    Scenes.controls(player, true, true);
    Scenes.hideTabs(player);
    hold.minimap = out.getMinimapStateWrites();
    hold.cinematic = Scenes.watchCinematic(player);
    for (const [varbit, value] of VIEW_VARBITS) out.sendVarbit(varbit, value);
    for (const [varp, value] of AREA_SOUND_VARPS) out.sendConfig(varp, value);
    out.sendInterfaceScript(SET_DRAW_DISTANCE_SCRIPT);
    if (!out.getVarbit(BUSY)) {
      out.sendVarbit(BUSY, 1);
      hold.busy = out.getBusyWrites();
    }
    for (const axis of SHAKE_AXES) out.sendCameraShake(axis, 0);
    Scenes.camera(player, [3297, 9191, 520], [3310, 9197, 320], CAMERA_RATES);
    hold.camera = out.watchCamera();
    blank(player);
  }

  const has = (player) => holds.has(player);

  function drawBlank(player, hold) {
    player.getPacketSender().withChatboxOwner(hold, () => StatementDialogue.send(player, "", false));
  }

  /** The empty box without a Continue before the first line and after the last (t2176, t2228). */
  function blank(player) {
    const hold = holds.get(player);
    player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(
      new ActionDialogue(0, { execute: () => drawBlank(player, hold) }, true)
    ), hold);
  }

  /** The same box for a tick inside the talk, which waits for it (t2191, t2223). */
  function pause(player) {
    const hold = holds.get(player);
    if (hold) drawBlank(player, hold);
  }

  /** What the scene set and nobody has set since. */
  function restoreView(out) {
    for (const [varbit, value] of VIEW_VARBITS) if (out.getVarbit(varbit) === value) out.sendVarbit(varbit, 0);
    for (const [varp, value] of AREA_SOUND_VARPS) if (out.getVarp(varp) === value) out.sendConfig(varp, 0);
    out.sendInterfaceScript(SET_DRAW_DISTANCE_SCRIPT);
  }

  /** `left`: the copy has ended, and with it the controls, tabs, minimap and camera (QuestScenes). */
  function release(player, { left = false } = {}) {
    const hold = holds.get(player);
    if (!hold) return;
    holds.delete(player);
    const out = player.getPacketSender(), dialogues = player.getDialogueManager();
    const ownCinematic = hold.cinematic(), ownMinimap = out.getMinimapStateWrites() === hold.minimap;
    if (!left) {
      Scenes.controls(player, false, false, { keepMinimap: !ownMinimap, keepCinematic: !ownCinematic });
      if (ownCinematic) Scenes.restoreTabs(player);
      if (hold.camera()) out.sendCameraUnlock(false).sendCameraReset();
    }
    if (ownCinematic) restoreView(out);
    if (hold.busy !== undefined && out.getBusyWrites() === hold.busy) out.sendVarbit(BUSY, 0);
    out.closeChatboxFor(hold);
    if (dialogues.getOwner() === hold) dialogues.reset();
  }

  return { take, has, blank, pause, release };
}

module.exports = { createCeremonyHold };
