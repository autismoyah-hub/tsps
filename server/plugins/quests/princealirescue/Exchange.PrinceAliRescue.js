"use strict";
/**
 * Prince Ali Rescue's delayed exchanges: the furnace, tying Lady Keli and the prince's escape. The items and the stage follow
 * the click or the statement some ticks later. Walking, a window or continuing the statement does not stop one; dying, being
 * moved or leaving the world does, and so does losing what it takes, and then nothing is spent.
 */
const { gone } = require("../../world/ScopedTalks");

const interrupted = (player) => gone(player) || player.isLeavingWorld?.() || player.isLocked?.();

function createExchanges({ Task, TaskManager, stageOf }) {
  /** Player -> their one pending exchange. */
  const pending = new WeakMap();

  /** Counters as well as states: a teleport called off between two ticks still interrupted the exchange. */
  function stillAtExchange(player) {
    const state = () => [stageOf(player), player.getPrivateArea(), player.getTeleportStarts?.(), player.getTeleportSerial?.(),
      player.getForceMovementGeneration?.()];
    const before = state();
    return () => !interrupted(player) && state().every((value, i) => value === before[i]);
  }

  function cancel(player) {
    pending.get(player)?.stop();
    pending.delete(player);
  }

  /**
   * Runs `finish(inventory)` after `ticks` if the player still has every `required` item. `slot` is the item they selected, the
   * first required one: another copy cannot stand in for it. Returns whether the exchange began.
   */
  function exchange(player, ticks, required, finish, slot) {
    if (pending.get(player)?.isRunning() || interrupted(player)) return false;
    const inventory = player.getInventory();
    const selected = slot === undefined ? undefined : inventory.get(slot);
    const chosen = () => slot === undefined
      || (inventory.get(slot) === selected && selected?.getId() === required[0] && selected.getAmount() > 0);
    const supplied = () => chosen() && required.every((id) => inventory.getAmount(id) > 0);
    if (!supplied()) return false;

    const current = stillAtExchange(player);
    const task = new Task(1, player, false);
    task.execute = () => {
      const ready = current() && supplied();
      if (ready && --ticks > 0) return;
      cancel(player);
      if (ready) finish(inventory);
    };
    pending.set(player, task);
    TaskManager.submit(task);
    return true;
  }

  return { exchange, cancel };
}

module.exports = { createExchanges };
