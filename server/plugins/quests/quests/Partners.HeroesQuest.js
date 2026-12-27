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
module.exports = function createPartners(api, { talks, names, refuse }) {
  const { Item, Task, TaskManager, World } = api.core;
  /** Giver -> their offer. */
  const offers = new Map();

  /** The windows and chatboxes up on a player's screen since they were last looked at: whether one is new. */
  function screen(player) {
    let up = new Set(talks.windows(player));
    return () => {
      const now = talks.windows(player), same = now.every((window) => up.has(window));
      up = new Set(now);
      return same;
    };
  }

  /** Whether a player is still in the world, with nothing having moved, taken or killed them since. */
  function here(player) {
    const serial = player.getTeleportSerial();
    return () => player.isRegistered() !== false && !taken(player) && player.getForceMovement() == null
      && player.getTeleportSerial() === serial;
  }

  /** Whether the offer still holds. A no is for good. */
  function holds(offer) {
    if (offer.over) return false;
    const { giver, taker, slot, item, from, reach } = offer;
    const near = offer.asked
      ? giver.getLocation().isWithinDistance(taker.getLocation(), 1)
      : from.isWithinDistance(taker.getLocation(), reach);
    // Once the question is up the giver's own screen is the talk's to watch (Talk.HeroesQuest.js).
    const still = near && offer.giverHere() && offer.takerHere() && giver.getPrivateArea() === taker.getPrivateArea()
      && giver.getInventory().getItems()[slot] === item && item.getId() === offer.itemId && item.getAmount() > 0
      && offer.takerScreen() && (offer.asked || offer.giverScreen());
    if (!still) end(offer);
    return still;
  }

  function end(offer) {
    offer.over = true;
    if (offers.get(offer.giver) === offer) offers.delete(offer.giver);
  }

  /** Looks at every offer the player has a part in: before each of their clicks, and as a window opens. */
  function look({ player }) {
    for (const offer of [...offers.values()]) if (offer.giver === player || offer.taker === player) holds(offer);
  }

  /**
   * "player:input": the engine tells of an item used on a player only once the walk there is over (UseItemPacketListener), so
   * the offer is made here, with the click.
   */
  function clicked({ player, packet }) {
    if (offers.size > 0) look({ player });
    if (packet?.type !== "item_on_player") return;
    const last = offers.get(player);
    if (last) end(last);
    const { itemId, slot } = packet, taker = World.getPlayers().get(packet.targetIndex);
    const item = player.getInventory().getItems()[slot];
    if (!names.has(itemId) || item?.getId() !== itemId || !taker || taker === player) return;
    const from = player.getLocation().clone();
    const offer = {
      giver: player, taker, itemId, slot, item, from, reach: from.getDistance(taker.getLocation()) + WANDER, asked: false, over: false,
      giverHere: here(player), takerHere: here(taker), giverScreen: screen(player), takerScreen: screen(taker),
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
    offer.asked = talks.showMenu(player, () => holds(offer), `Drop your ${names.get(itemId)} for ${target.getDisplayName()} to take?`,
      "Yes", () => handOver(offer), "No", () => end(offer));
  }

  function refused(offer) {
    const why = refuse(offer);
    if (!why) return false;
    end(offer);
    offer.giver.sendMessage(why);
    return true;
  }

  /** Yes: the item lies on the other player's tile, theirs. */
  function handOver(offer) {
    if (!holds(offer) || refused(offer)) return;
    end(offer);
    const { giver, taker, itemId, slot } = offer, ground = api.getItemOnGroundManager();
    passed(giver, taker);
    giver.sendMessage(`${taker.getDisplayName()} can now take the item from the ground.`);
    giver.getInventory().deleteAtSlot(slot, 1);
    ground.cameFrom(giver, ground.registerLocation(taker, new Item(itemId, 1), taker.getLocation().clone(), undefined, HANDED_OVER));
    taker.sendMessage(`<col=ef1020>${giver.getDisplayName()} has dropped something for you to take.</col>`);
    for (const player of [giver, taker]) player.getPacketSender().sendSound(PUT_DOWN_SOUND, 1, 0);
  }

  /** Player -> who they last handed one of these to, and who last handed them one. */
  const takers = new WeakMap(), givers = new WeakMap();
  function passed(giver, taker) {
    takers.set(giver, taker);
    givers.set(taker, giver);
  }
  const present = (player) => (player && player.isRegistered() !== false ? player : null);
  /** Who the player last handed one to, while they are in the world. */
  const takerFrom = (player) => present(takers.get(player));
  /** Who last handed the player one, while they are in the world. It may lie where it was put: the player need not want it. */
  const giverTo = (player) => present(givers.get(player));

  /** A trade hands them over as well (Wiki, Heroes' Quest), with a yes from both. */
  function traded({ player, partner, received }) {
    if (!received.some((item) => names.has(item?.getId?.()))) return;
    passed(partner, player);
    passed(player, partner);
  }

  function register() {
    api.onCustomEvent("player:input", clicked);
    api.onCustomEvent("interface:opened", look);
    api.onItemOnPlayer(arrived, { noted: false });
    api.onTradeCompleted(traded);
  }

  return { takerFrom, giverTo, register };
};
