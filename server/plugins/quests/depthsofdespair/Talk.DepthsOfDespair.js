/**
 * The quest's talks end when the player is taken out of them: moved elsewhere or put into a forced move, teleporting, dead or
 * gone. The line or menu still on their screen then leads to nothing: no line, no stage, no item, no reward. A walk closes
 * the chat by itself. Ours: no public recording continues such a line.
 *
 * The quest plays its people's talks itself, so that each has an owner: another feature's box over one, whose Continue the
 * player presses, ends the talk and is dealt with as its own. A window, a creation menu or a prompt opened over a talk ends it
 * too, and stays open. A talk is ended by NpcDialogues' own `cancel`, after which nothing of it runs on to close the bank.
 */
module.exports = function createTalks(api, { startTranscript, guards }) {
  const { Task, TaskManager } = api.core;
  const LINE_GROUPS = [231, 217]; // an NPC's line and the player's
  /** The boxes a Continue closes: the lines, a message (229) and the item boxes (193, 11). */
  const BOX_GROUPS = [...LINE_GROUPS, 229, 193, 11];
  /** Interface types that take the player's screen; a tab or an overlay is 1. */
  const MODAL_TYPES = [0, 3];
  /** The place each talk began, by the tile its events share. */
  const places = new WeakMap();
  /** Player -> their talk: { owner, cancel, place }. */
  const talks = new WeakMap();

  const placeOf = (player, tile = player.getLocation().clone()) =>
    ({ tile, area: player.getPrivateArea?.() ?? null, teleports: player.getTeleportSerial?.() });

  function stillAt(player, place) {
    if (player.isRegistered?.() === false || player.getHitpoints?.() <= 0 || player.isTeleportingReturn?.() === true) return false;
    return player.getForceMovement?.() == null && player.getLocation().equals(place.tile)
      && (player.getPrivateArea?.() ?? null) === place.area && player.getTeleportSerial?.() === place.teleports;
  }

  /** Whether the talk of `event` still has its player. */
  function holds({ player, startedOn }) {
    if (!startedOn) return stillAt(player, placeOf(player));
    if (!places.has(startedOn)) places.set(startedOn, placeOf(player, startedOn));
    return stillAt(player, places.get(startedOn));
  }

  const asksForInput = (player) => player.getPacketSender().hasInputPrompt?.() === true;

  /** Whether the chatbox up is this talk's own line. A talk nobody owns (another feature's playback of the page) can't tell. */
  function showsOwnLine(player, owner) {
    const sender = player.getPacketSender();
    return owner === undefined || (LINE_GROUPS.includes(sender.getChatboxGroupId()) && sender.getChatboxOwner() === owner);
  }

  /** Ends the player's talk, and closes its own chatbox and nothing else. */
  function end(player) {
    const talk = talks.get(player);
    talks.delete(player);
    talk?.cancel();
  }

  /**
   * The same, reached by a Continue: a lone box of nobody's over the talk was what the player continued, and that closes it. One
   * held open by its scene has no Continue, and stays (as DialogueManager.closeUnownedBox has it).
   */
  function endContinued(player) {
    end(player);
    player.getDialogueManager().reset(); // a talk nobody owns is running this
    const sender = player.getPacketSender(), chatbox = sender.getChatboxGroupId();
    if (BOX_GROUPS.includes(chatbox) && sender.getChatboxOwner() === undefined && !sender.isChatboxHeld()) sender.closeInterface(chatbox);
  }

  /** After every other handler of the line: its Continue is good only for a player still there, on the talk's own line. */
  function holdLine(event) {
    if (!guards(event)) return;
    const { player, after } = event;
    holds(event);
    event.after = () => {
      const owner = player.getDialogueManager().getOwner(); // the talk's: it is running this
      if (holds(event) && showsOwnLine(player, owner)) after?.();
      else endContinued(player);
    };
  }

  /** An option picked after such a move ends the talk (npc-dialogue:hook and npc-dialogue:choice). */
  function holdChoice(event) {
    if (!guards(event) || holds(event)) return;
    event.end = true;
    end(event.player);
  }

  function holdMenu(event) {
    if (!guards(event) || holds(event)) return;
    event.handled = true;
    end(event.player);
  }

  /** "player:input", before a click is answered: one made with a prompt over the talk is no click on it (a pick would close the prompt). */
  function beforeClick({ player, packet }) {
    if (packet?.type === "dialogue_continue" && talks.has(player) && asksForInput(player)) end(player);
  }

  /** "interface:opened": a bank, a book or any other window over the talk ends it at once. The talk's own boxes never send this. */
  function windowOpened({ player, targetUid, groupId, type }) {
    if (!talks.has(player) || !MODAL_TYPES.includes(type)) return;
    end(player);
    // A creation menu is put where the talk's line was, so closing the line took it down: it goes back up.
    const sender = player.getPacketSender();
    if (sender.getSubInterfaceAt(targetUid)?.groupId === groupId) return;
    sender.setChatboxUnclamped(true).sendInterfaceDisplayState(targetUid, false).sendSubInterface(targetUid, groupId, type);
  }

  /** A look at the talk on every tick, for what sends no event: a prompt, or the player taken away. */
  function watch(player, talk) {
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, talk, false); }
      execute() {
        if (talks.get(player) === talk) {
          const on = player.getDialogueManager().getOwner() === talk.owner || player.getPacketSender().getChatboxOwner() === talk.owner;
          if (on && stillAt(player, talk.place) && !asksForInput(player)) return;
          end(player);
        }
        this.stop();
      }
    })());
  }

  /** Plays a variant with an owner. */
  function play(player, npcId, page, variant, npc, select) {
    end(player);
    const place = placeOf(player);
    const request = { player, npc, npcId, variant: { page, variant }, select, exact: true, handled: false };
    api.emitCustomEvent("npc-dialogue:start", request);
    // Without the NpcDialogues plugin (a test of the quest alone) there is nobody to answer.
    if (!request.handled) return startTranscript(api, player, npcId, page, variant, select, npc, { scoped: true });
    const owner = player.getDialogueManager().getOwner() ?? player.getPacketSender().getChatboxOwner();
    if (owner === undefined || typeof request.cancel !== "function") return true;
    const talk = { owner, cancel: request.cancel, place };
    talks.set(player, talk);
    watch(player, talk);
    return true;
  }

  return {
    holdLine, holdChoice, holdMenu, holds, beforeClick, windowOpened, play,
    /** For later: whether the player is still where they are now, with no chat up. */
    waitHere(player) {
      const place = placeOf(player);
      return () => stillAt(player, place) && !player.getDialogueManager().isActive() && player.getPacketSender().getChatboxGroupId() < 0;
    },
  };
};
