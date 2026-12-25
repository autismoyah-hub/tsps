/**
 * The chat a scene of Enakhra's Lament has up: its own lines, and no other. Whatever else opens (a talk, a box, a menu, an
 * item box) ends the scene on its next tick and is left as it is. Ours: no public recording opens one.
 */

/** Whether any chatbox is up, of whatever kind. */
const chatUp = (player) => player.getPacketSender().getChatboxGroupId() !== -1 || player.getDialogueManager().isActive();

function createSceneChat(player) {
  const sender = player.getPacketSender(), manager = player.getDialogueManager();
  const owner = {};
  let shown = null;
  const up = () => shown !== null && manager.getCurrent() === shown && sender.getChatboxOwner() === owner;
  return {
    /** Starts a chain on one of the scene's lines. */
    start(chain) {
      manager.startDialogues(chain, owner);
      shown = manager.getCurrent();
    },
    /** Has the chat it mounts counted as the scene's: for a line that an action of the chain shows. */
    present: (show) => sender.withChatboxOwner(owner, show),
    up,
    /** Something else is up. */
    replaced: () => chatUp(player) && !up(),
    /** Closes its own line, and nothing else. */
    close() {
      if (up()) sender.closeInterface(sender.getChatboxGroupId());
      shown = null;
    },
  };
}

module.exports = { createSceneChat, chatUp };
