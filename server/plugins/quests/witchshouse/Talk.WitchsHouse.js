/**
 * Every chatbox of Witch's House: the Boy's talks, the lines and message boxes at the house, and the item boxes. Each starts
 * with an owner of its own, which its boxes and menus carry, and is over when its player is taken out of it (moved,
 * teleporting, in a forced move or dead) or when any other chatbox comes in its place. What is still open then goes on to
 * nothing: no line, no stage, no ball, no reward. Ours: no public recording has a talk cut short.
 *
 * It ends by closing its own chatbox alone. Another feature's box or menu stays and works as its own, and so does a main
 * interface opened over the talk.
 */
const { taken } = require("../../world/Landing");

module.exports = function createTalks(api, { npcId, page }) {
  const { Task, TaskManager, DialogueChainBuilder, ActionDialogue } = api.core;
  /** Player -> { owner, serial, cancel, startedOn }: whose chatboxes are the talk's own, and the teleports so far as it began. */
  const talks = new WeakMap();

  /** Whether the player has died, left or been moved since, or a chatbox that is not the talk's is up. */
  function over(player, talk) {
    const sender = player.getPacketSender();
    return player.isRegistered() === false || taken(player) || player.getForceMovement() != null
      || player.getTeleportSerial() !== talk.serial
      || (sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== talk.owner);
  }

  /** Ends the talk and closes its own chatbox, never another's. */
  function end(player, talk) {
    if (talks.get(player) === talk) talks.delete(player);
    if (talk.cancel) return talk.cancel();
    player.getPacketSender().closeChatboxFor(talk.owner);
    const dialogues = player.getDialogueManager();
    if (dialogues.getOwner() === talk.owner) dialogues.reset();
    return true;
  }

  function begin(player) {
    const talk = { serial: player.getTeleportSerial() };
    talks.set(player, talk);
    return talk;
  }

  /** A look at the talk on every tick until it is gone. */
  function watch(player, talk) {
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, talk, false); }
      execute() {
        const open = player.getDialogueManager().getOwner() === talk.owner
          || player.getPacketSender().getChatboxOwner() === talk.owner;
        if (open && !over(player, talk)) return;
        end(player, talk);
        this.stop();
      }
    })());
  }

  /** Plays a variant of the quest's page, or `{ page, variant }`; false when there is none. */
  function play(player, variant, npc = null) {
    const talk = begin(player);
    // The last step ends the talk itself: the transcript's own end would close every interface the player has open.
    const finish = { type: "play", play: () => { end(player, talk); return []; } };
    const request = {
      player, npc, npcId, exact: true, handled: false,
      variant: typeof variant === "string" ? { page, variant } : variant,
      select: (steps) => [...steps, finish],
    };
    api.emitCustomEvent("npc-dialogue:start", request);
    if (!request.handled) {
      talks.delete(player);
      return false;
    }
    talk.cancel = request.cancel;
    talk.owner = player.getDialogueManager().getOwner();
    watch(player, talk);
    return true;
  }

  /** One box of its own (an ItemStatementDialogue, say, at index 0). */
  function showBox(player, dialogue) {
    const talk = begin(player);
    talk.owner = Object.freeze({});
    const finish = new ActionDialogue(1, { execute: () => end(player, talk) });
    player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(dialogue).add(finish), talk.owner);
    watch(player, talk);
  }

  /**
   * Every Continue comes through here before the dialogue under it hears of it. With the talk over, a Continue of its own
   * box closes that; one of another's box is left to that box, with no talk behind it to go on.
   */
  function checkContinue(event) {
    const { player } = event, sender = player.getPacketSender();
    const talk = talks.get(player);
    if (!talk || event.groupId !== sender.getChatboxGroupId() || !over(player, talk)) return;
    const own = sender.getChatboxOwner() === talk.owner;
    end(player, talk);
    if (own) event.handled = true;
  }

  /** A talk's first line comes as it starts: its `startedOn` names the talk in the events of its menus. */
  function noteStart(event) {
    const talk = talks.get(event.player);
    if (talk && !talk.owner) talk.startedOn = event.startedOn;
  }

  /** A menu's option is picked without a Continue. Before the quest's own handlers, which leave an event with `end` alone. */
  function checkPick(event) {
    const talk = talks.get(event.player);
    if (!talk?.startedOn || talk.startedOn !== event.startedOn || !over(event.player, talk)) return;
    event.end = true;
    end(event.player, talk);
  }

  function register() {
    api.onInterfaceActionClick(checkContinue);
    api.onCustomEvent("npc-dialogue:line", noteStart);
    api.onCustomEvent("npc-dialogue:hook", checkPick);
    api.onCustomEvent("npc-dialogue:choice", checkPick);
  }

  return { play, showBox, register };
};
