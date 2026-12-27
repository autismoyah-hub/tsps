/**
 * The two-player steps of Heroes' Quest: the miscellaneous key and a candlestick used on another player, and who a player's
 * partner is. Recording 138 (docs/quests/heroes-quest/README.md) shows the taker's side at ticks 407 and 663; the giver's
 * question, line and sound are Shield of Arrav's (15a ticks 713-716, f3f tick 368).
 *
 * An offer holds from the click, through the walk to the other player, to its answer. It is for the very item clicked, in its
 * slot, and for two players who are both still there. Once anything has come between, it is over for good, also when all is as
 * it was again; using the item again is a new offer. Ours: no public recording has one cut short.
 *
 * Nothing here is saved: who handed what to whom is known until either leaves the world.
 */
const { taken } = require("../../world/Landing");

/** How much further off than at the click the other player may get while the giver walks to them. */
const WANDER = 2;
/** The other player's for 100 ticks, anyone's after that, gone after 200 (138 ticks 407 and 663). */
const HANDED_OVER = Object.freeze({ despawnDelay: 200 });
const PUT_DOWN_SOUND = 2739;

/** `names`: each item that can be handed over -> its name in the question. `refuse`: says why the other player gets none, or null. */
module.exports = function createPartners(api, { talks, names, refuse, key, candle }) {
  const { Item, Task, TaskManager, World } = api.core;
  /** Giver -> their offer. */
  const offers = new Map();

  // Counts every mount, even another ownerless box of the same group or a prompt closed within the tick.
  const opens = (player) => player.getPacketSender().getInterruptibleInterfaceOpens();
  const closedAt = new WeakMap();

  /** Whether a player is still in the world, with nothing having moved, taken or killed them since. */
  function here(player) {
    const serial = player.getTeleportSerial();
    return () => player.isRegistered() && !player.isQueuedToLeave() && player.getDisconnectSource() == null
      && player.getStatus() !== api.core.PlayerStatus.TRADING && !taken(player) && player.getForceMovement() == null
      && player.getTeleportSerial() === serial;
  }

  /** Whether the offer still holds. A no is for good. */
  function holds(offer) {
    if (offers.get(offer.giver) !== offer) return false;
    const { giver, taker, slot, item, from, reach } = offer;
    const near = offer.asked
      ? giver.getLocation().isWithinDistance(taker.getLocation(), 1)
      : from.isWithinDistance(taker.getLocation(), reach);
    const still = near && offer.giverHere() && offer.takerHere() && giver.getPrivateArea() === taker.getPrivateArea()
      && giver.getInventory().getItems()[slot] === item && item.getId() === offer.itemId && item.getAmount() > 0
      && opens(taker) === offer.takerOpens && opens(giver) === offer.giverOpens;
    if (!still) end(offer);
    return still;
  }

  function end(offer) {
    if (offers.get(offer.giver) !== offer) return;
    offers.delete(offer.giver);
    if (offer.asked) closedAt.set(offer.giver, World.getProcessCycle());
  }

  /** Looks at every offer the player has a part in: before each of their clicks, and as a window opens. */
  function look({ player }) {
    for (const offer of [...offers.values()]) if (offer.giver === player || offer.taker === player) holds(offer);
  }

  /**
   * "player:input": the engine tells of an item used on a player only once the walk there is over (UseItemPacketListener), so
   * the offer is made here, with the click.
   */
  function clicked(input) {
    const { player, packet } = input;
    if (offers.size > 0) look({ player });
    if (packet?.type !== "item_on_player") return;
    const last = offers.get(player);
    // Both answer packets identify only the common options widget. Never swap out the
    // question underneath one, even if several more uses arrive in the same turn.
    if (names.has(packet.itemId) && (last?.asked || closedAt.get(player) === World.getProcessCycle())) {
      input.handled = true;
      if (last?.asked) {
        // Repeated clicks for the same item and recipient leave the original slot bound.
        if (last.itemId === packet.itemId && last.taker === World.getPlayers().get(packet.targetIndex)) return;
        end(last);
        if (talks.isOpen(player, last.asked)) talks.cancel(player);
      }
      return;
    }
    if (last) end(last);
    const { itemId, slot } = packet, taker = World.getPlayers().get(packet.targetIndex);
    const item = player.getInventory().getItems()[slot];
    if (!names.has(itemId) || item?.getId() !== itemId || !taker || taker === player) return;
    const from = player.getLocation().clone();
    const offer = {
      giver: player, taker, itemId, slot, item, from, reach: from.getDistance(taker.getLocation()) + WANDER, asked: null,
      giverHere: here(player), takerHere: here(taker), giverOpens: opens(player), takerOpens: opens(taker),
    };
    offers.set(player, offer);
    if (holds(offer)) watch(offer);
  }

  /** A look at the offer on every tick. It ends with the walk, or with its question. */
  function watch(offer) {
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, offer, false); }
      execute() {
        if (holds(offer) && (offer.asked ? talks.isOpen(offer.giver, offer.asked) : TaskManager.hasWalkToTask(offer.giver.getIndex()))) return;
        end(offer);
        this.stop();
      }
    })());
  }

  /** The giver is beside the other player: the question, for an offer that still holds. The engine answers any other use. */
  function arrived(event) {
    const { player, target, itemId } = event, offer = offers.get(player);
    if (!names.has(itemId) || !offer || offer.asked || offer.taker !== target || offer.item !== event.item || !holds(offer)) return;
    event.handled = true;
    if (refused(offer)) return;
    // The question itself mounts once. The callback closes over this opening alone.
    offer.giverOpens++;
    const opened = World.getProcessCycle();
    offer.asked = talks.showMenu(player, () => holds(offer), `Drop your ${names.get(itemId)} for ${target.getDisplayName()} to take?`,
      "Yes", () => handOver(offer, opened), "No", () => end(offer));
    offer.opened = opened;
  }

  function refused(offer) {
    const why = refuse(offer);
    if (!why) return false;
    end(offer);
    offer.giver.sendMessage(why);
    return true;
  }

  /** Yes: the item lies on the other player's tile, theirs. */
  function handOver(offer, opened) {
    if (offer.opened !== opened || !talks.isOpen(offer.giver, offer.asked) || !holds(offer) || refused(offer)) return;
    end(offer);
    const { giver, taker, itemId, slot } = offer, ground = api.getItemOnGroundManager();
    giver.sendMessage(`${taker.getDisplayName()} can now take the item from the ground.`);
    giver.getInventory().deleteAtSlot(slot, 1);
    const drop = ground.registerLocation(taker, new Item(itemId, 1), taker.getLocation().clone(), undefined, HANDED_OVER);
    ground.cameFrom(giver, drop);
    deliveries.set(drop, { giver, taker });
    taker.sendMessage(`<col=ef1020>${giver.getDisplayName()} has dropped something for you to take.</col>`);
    for (const player of [giver, taker]) player.getPacketSender().sendSound(PUT_DOWN_SOUND, 1, 0);
  }

  // Only a successful pickup of this exact drop or a completed trade joins players.
  // Keep the whole group so passing a candle on again cannot reset the chest.
  const deliveries = new WeakMap(), groups = new WeakMap(), keyGivers = new WeakMap();
  function accepted(giver, taker, itemId) {
    if (!giver.isRegistered() || giver === taker) return;
    const group = new Set([...(groups.get(giver) ?? [giver]), ...(groups.get(taker) ?? [taker])]);
    for (const member of group) groups.set(member, group);
    if (itemId === key) keyGivers.set(taker, giver);
  }

  function pickedUp({ player, groundItem, itemId }) {
    const delivery = deliveries.get(groundItem);
    if (delivery) accepted(delivery.giver, player, itemId);
  }

  function traded({ player, partner, received }) {
    for (const item of received) if (names.has(item?.getId())) accepted(partner, player, item.getId());
  }

  function left({ player }) {
    const group = groups.get(player);
    group?.delete(player);
    if (group) for (const member of group) if (keyGivers.get(member) === player) keyGivers.delete(member);
    groups.delete(player);
    keyGivers.delete(player);
  }

  function giverTo(player) {
    const giver = keyGivers.get(player);
    return giver?.isRegistered() ? giver : null;
  }

  // A drop already counts in its owner's amountAnywhere. Reserve it for the giver's
  // group too until pickup or expiry, without counting a group member's drop twice.
  function reserved(player, heldBy) {
    const group = groups.get(player) ?? new Set([player]);
    let total = 0;
    for (const member of group) if (member !== player && member.isRegistered()) total += heldBy(member);
    for (const drop of World.getItems()) {
      const delivery = deliveries.get(drop);
      if (delivery && group.has(delivery.giver) && !group.has(delivery.taker)
          && !drop.isPendingRemoval() && drop.getItem().getId() === candle) total++;
    }
    return total;
  }

  function register() {
    api.onCustomEvent("player:input", clicked);
    api.onCustomEvent("interface:opened", look);
    api.onItemOnPlayer(arrived, { noted: false });
    api.onTradeCompleted(traded);
    api.onCustomEvent("ground-items:taken", pickedUp);
    api.onPlayerLogout(left);
  }

  return { reserved, giverTo, register };
};
