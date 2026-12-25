/**
 * Rag and Bone Man: vinegar into pots, bones into the vinegar, and polishing them on a fire or range, for the bones of
 * both quests. From the same two rev 243 recordings (I and II are their ticks):
 *
 * - Products go in the first free slot once what they are made of is gone, but the empty jug stays in its jug's slot (I
 *   t1092, t1110, t1146-t1153; II t5123, t5340-t5360).
 * - A jug of vinegar on a pot gives a pot of vinegar and an empty jug, with
 *   synth 1737 and a spam message on the click. With more than one to fill, skillmulti mode 38 asks how many first,
 *   opening on the most; then one a tick, the first on the choice's tick (I t1103-t1110).
 * - A raw bone on a pot of vinegar: every raw bone carried goes in, one a tick from the click, the used one first and
 *   the rest by slot, each with the first pot of vinegar, with synth 1741 (II t5467-t5476). On an empty pot: "You'll need
 *   to fill the pot with vinegar first." (I t885).
 * - A potted bone on a fire: human_firecooking and synth 2577 two ticks after the last step up to it (rsprox.com 856ff56a
 *   ticks 1171-1173, 6d7bb68c 18948-18950), at once when already there (2f5a2889 1543, 2b821256 1693), the polished bone and then the
 *   empty pot three ticks later, the next bone's animation a tick after that; the used one first, the
 *   rest by slot (II t5279-t5302). No Cooking experience.
 *
 * Ours: a range animates as it does for cooking (both recordings used fires); with no free slot the empty pot drops to
 * the floor; walking off, another action, a teleport or a forced move stops the batch, one still waiting to begin too.
 * The potted bone's Empty option isn't implemented.
 */
const Cookers = require("../../skills/cooking/Cookers.Cooking");
const { afterArrival, isDelayed } = require("../../objects/ArriveDelay");
const { serialOf, stillHere } = require("./Hold.RagAndBoneMan");

const POUR_SOUND = 1737; // rag_pour_vinegar
const ADD_SOUND = 1741; // rag_put_in_pot
const POLISH_SOUND = 2577; // fry
const POUR_MENU_MODE = 38;
const SKILLMULTI = 270;
const POLISH_TICKS = 3;

function createVinegar(api, common) {
  const { ChatType, CreationMenu, Item, ItemIdentifiers, Task, TaskManager } = api.core;
  const { giveReward } = require("../QuestRuntime");
  const { byRaw, byPotted } = common;
  const JUG_OF_VINEGAR = ItemIdentifiers.JUG_OF_VINEGAR;
  const POT_OF_VINEGAR = ItemIdentifiers.POT_OF_VINEGAR;
  const POT = ItemIdentifiers.POT;
  const running = new WeakMap(); // player -> the batch being worked through, or about to be

  function stop({ player }) {
    running.get(player)?.stop();
    running.delete(player);
  }

  /**
   * Runs `step` as `begin` calls back (at once, or a tick on for an arrive delay) and then every tick until it returns
   * false. The task has the player's key, so a walk, or a use or click on anything else, ends it, before it began too.
   */
  function batch(player, step, begin = (go) => go()) {
    stop({ player });
    const serial = serialOf(player);
    let begun = false;
    let waited = 0;
    const go = () => {
      if (!player.isRegistered() || !stillHere(player, serial) || step() === false) task.stop();
    };
    const task = new (class extends Task {
      constructor() { super(1, player.getIndex()); }
      execute() {
        if (begun) go();
        else if (++waited > 1) this.stop(); // the arrive delay let the op go
      }
    })();
    running.set(player, task);
    TaskManager.submit(task);
    begin(() => {
      if (!task.isRunning()) return;
      begun = true;
      go();
    });
  }

  /** Takes one of each of `from` and puts `to` in the first slot free after that. */
  function make(player, from, to) {
    const inventory = player.getInventory();
    for (const itemId of from) inventory.setItem(inventory.getSlotForItemId(itemId), new Item(-1, 0));
    inventory.setItem(inventory.getItems().findIndex((item) => !item || item.getId() < 0), new Item(to, 1));
  }

  function spam(player, message, sound) {
    player.getPacketSender().sendTypedMessage(ChatType.SPAM, message);
    player.getPacketSender().sendSound(sound, 1, 0);
  }

  const amount = (player, itemId) => player.getInventory().getAmount(itemId);
  const fillable = (player) => Math.min(amount(player, JUG_OF_VINEGAR), amount(player, POT));

  function pour(player, count) {
    let left = count;
    batch(player, () => {
      if (left <= 0 || fillable(player) <= 0) return false;
      const inventory = player.getInventory();
      inventory.setItem(inventory.getSlotForItemId(JUG_OF_VINEGAR), new Item(ItemIdentifiers.JUG, 1));
      make(player, [POT], POT_OF_VINEGAR);
      player.getInventory().refreshItems();
      spam(player, "You pour some vinegar into the pot.", POUR_SOUND);
      return --left > 0;
    });
  }

  /** Its items are only offered while it is up: another chatbox that has come over it leaves nothing to choose. */
  class PourMenu extends CreationMenu {
    getItems() {
      return this.shownTo && !this.shownTo.getPacketSender().isSubInterfaceOpen(SKILLMULTI) ? [] : super.getItems();
    }
  }

  function offerPour(player) {
    const most = fillable(player);
    if (most <= 1) {
      pour(player, most);
      return;
    }
    const serial = serialOf(player);
    const menu = new PourMenu("How many pots would you like to fill?", [POT_OF_VINEGAR],
      { execute: (_itemId, count) => stillHere(player, serial) && pour(player, count) },
      { mode: POUR_MENU_MODE, labels: ["Pot of vinegar"], maxAmount: most, lastAmount: most });
    player.getPacketSender().sendCreationMenu(menu);
    menu.shownTo = player;
  }

  /** The next bone of `known`: the used one while it is still there, then by slot. */
  function picker(player, known, used) {
    let first = used;
    return () => {
      const items = player.getInventory().getItems();
      const at = first === null ? null : items.find((item) => item?.getId() === first);
      first = null;
      return known.get((at ?? items.find((item) => item && known.has(item.getId())))?.getId()) ?? null;
    };
  }

  function addBones(player, used) {
    const next = picker(player, byRaw, used);
    batch(player, () => {
      const bone = amount(player, POT_OF_VINEGAR) > 0 ? next() : null;
      if (!bone) return false;
      make(player, [bone.raw, POT_OF_VINEGAR], bone.potted);
      player.getInventory().refreshItems();
      const name = api.core.ItemDefinition.forId(bone.raw).getName().toLowerCase();
      spam(player, `You add the ${name} to the pot of vinegar.`, ADD_SOUND);
      return amount(player, POT_OF_VINEGAR) > 0 && player.getInventory().getItems().some((item) => item && byRaw.has(item.getId()));
    });
  }

  function itemOnItem(event) {
    const { player, usedItemId, usedWithItemId } = event;
    const pair = (a, b) => (usedItemId === a && usedWithItemId === b) || (usedItemId === b && usedWithItemId === a);
    if (pair(JUG_OF_VINEGAR, POT)) {
      event.handled = true;
      offerPour(player);
      return;
    }
    const bone = byRaw.get(usedItemId) ?? byRaw.get(usedWithItemId);
    if (!bone) return;
    if (pair(bone.raw, POT)) {
      event.handled = true;
      player.sendMessage("You'll need to fill the pot with vinegar first.");
    } else if (pair(bone.raw, POT_OF_VINEGAR)) {
      event.handled = true;
      addBones(player, bone.raw);
    }
  }

  function itemOnObject(event) {
    const { player, object, itemId } = event;
    const definition = event.definition ?? object?.getDefinition?.();
    if (!byPotted.has(itemId) || !definition || !Cookers.isCooker(definition)) return;
    event.handled = true;
    if (isDelayed(api.core, player)) return;
    const cooker = {
      objectId: object.getId(), location: object.getLocation().clone(), privateArea: object.getPrivateArea(),
      objectType: object.getType(), objectFace: object.getFace(),
    };
    const animation = Cookers.cookAnimationFor(definition);
    const next = picker(player, byPotted, itemId);
    let bone = null;
    let wait = 0;
    batch(player, () => {
      if (!Cookers.atCooker(player, cooker)) return false;
      if (!bone) {
        bone = next();
        if (!bone) return false;
        player.performAnimation(animation);
        player.getPacketSender().sendSound(POLISH_SOUND, 1, 0);
        wait = POLISH_TICKS;
        return true;
      }
      if (--wait > 0) return true;
      if (amount(player, bone.potted) > 0) {
        make(player, [bone.potted], bone.polished);
        player.getInventory().refreshItems();
        giveReward(player, POT, 1);
        player.sendMessage(`You heat the pot and obtain a polished ${bone.polishedName} bone.`);
      }
      bone = null;
      return player.getInventory().getItems().some((item) => item && byPotted.has(item.getId()));
    }, (go) => afterArrival(api.core, player, go));
  }

  return { itemOnItem, itemOnObject, stop };
}

module.exports = { createVinegar };
