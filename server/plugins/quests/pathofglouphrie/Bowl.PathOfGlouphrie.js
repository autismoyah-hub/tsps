/**
 * Golrie's singing bowl: a look at it, and with the crystal seed in the pack the question whether to sing it into the chime.
 * rsprox.com 2325d95e (3903 to 3919) and rsprox.net 1694 show the same.
 */
const { aboard, staying } = require("../../world/Landing");
const { gone } = require("./Talk.PathOfGlouphrie");

const INSPECT_TEXT = "It's a beautiful and elegant-looking crystal bowl, much like the one in<br>Brimstail's cave. Every now and again you're sure you can hear the<br>bowl resonate with sounds echoing around the cave.";
const QUESTION = "Use the bowl to create a crystal chime?";
const SUNG_TEXT = "With the help of the crystal bowl, you sing a beautiful song and shape the crystals.";
const SING_ANIMATION = 8459, SING_SOUND = 8, SONG_TICKS = 5;

/** `examined(player)` as the bowl is looked at, `made(player)` as the chime is. */
function createBowl(api, talks, { seed, chime, examined, made }) {
  const { Animation, CountdownTask, ItemStatementDialogue, StatementDialogue, TaskManager } = api.core;
  const seedSlot = (player) => player.getInventory().getSlotForItemId(seed);

  function inspect(player) {
    examined(player);
    talks.showBox(player, new StatementDialogue(0, INSPECT_TEXT), () => { if (seedSlot(player) >= 0) ask(player); });
  }

  /** The seed in the pack as the question comes up is the one that is sung. */
  function ask(player) {
    const slot = seedSlot(player);
    if (slot < 0) player.sendMessage("You have nothing to sing into the bowl.");
    else talks.ask(player, QUESTION, () => sing(player, slot));
  }

  function sing(player, slot) {
    const inventory = player.getInventory();
    if (inventory.getItems()[slot]?.getId() !== seed) {
      player.sendMessage("You have nothing to sing into the bowl.");
      return;
    }
    const there = staying(player), onTile = aboard(player);
    inventory.deleteAtSlot(slot, 1);
    inventory.adds(chime, 1);
    made(player);
    player.performAnimation(new Animation(SING_ANIMATION));
    player.getPacketSender().sendSound(SING_SOUND);
    TaskManager.submit(new CountdownTask(player, SONG_TICKS, () => {
      if (!there() || !onTile() || gone(player) || !talks.free(player)) return;
      talks.showBox(player, new ItemStatementDialogue(0, chime, SUNG_TEXT));
    }));
  }

  return { inspect, ask, sing };
}

module.exports = { createBowl };
