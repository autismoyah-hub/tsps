"use strict";

/**
 * Every talk of A Ruff Situation, and its menus and boxes. Each is played with an owner of its own and is over when its player
 * is taken out of it (moved, teleporting, in a forced move or dead), when another chatbox comes in its place, or when a window
 * opens over it: what is still on screen then goes on to nothing. Only the talk's own chatbox is closed. After Shadows of
 * Custodia's. Ours: no public recording has a talk of this quest cut short by any of these.
 */
const { taken, onTheWay, aboard } = require("../../world/Landing");
/** Where every chatbox is mounted, a make menu (group 270) included. */
const CHAT_MODAL = (162 << 16) | 568;
const CREATION_MENU = 270;
/** A sub-interface of these types takes the player's clicks; an overlay is another type. */
const MODAL_TYPES = new Set([0, 3]);

module.exports = function createTalks(api, page) {
  const { Task, TaskManager, ActionDialogue, DialogueChainBuilder, MultiChatboxPrompt } = api.core;
  /** Player -> their talk. */
  const active = new WeakMap();
  /** Player -> a talk of theirs whose box a make menu has taken: closed once that has gone. */
  const deferred = new WeakMap();
  const settled = (player) => player.isRegistered?.() !== false && !taken(player) && player.getForceMovement?.() == null;
  const here = (player) => {
    const sameTile = aboard(player), sameTrip = onTheWay(player);
    return () => settled(player) && sameTrip() && sameTile();
  };

  const replaced = (sender) => sender.getSubInterfaceAt(CHAT_MODAL)?.groupId === CREATION_MENU;

  /** A make menu closes without an event, so this is asked wherever a free chatbox is. */
  function flush(player) {
    const talk = deferred.get(player);
    if (!talk || replaced(player.getPacketSender())) return;
    deferred.delete(player);
    talk.cancel();
  }

  /** Whether a window is up over the chatbox: a main interface, a make menu or a prompt. */
  function covered(player) {
    flush(player);
    const sender = player.getPacketSender();
    return player.getInterfaceId() > 0 || sender.hasInputPrompt() || player.getCreationMenu() != null
      || sender.getOpenSubInterfaces().some(({ groupId, type }) => groupId !== sender.getChatboxGroupId() && MODAL_TYPES.has(type));
  }

  function over(player, talk) {
    const sender = player.getPacketSender();
    return talk.ended || !talk.here() || covered(player)
      || (talk.owner !== undefined && sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== talk.owner);
  }

  function end(player, talk) {
    if (!talk || talk.ended) return;
    talk.ended = true;
    if (active.get(player) === talk) active.delete(player);
    const sender = player.getPacketSender(), manager = player.getDialogueManager();
    if (sender.getChatboxOwner() === talk.owner && replaced(sender)) {
      // The make menu is where the box was: closing the box would close it. The talk's own menu is dropped by a chain of its own.
      deferred.set(player, talk);
      const drop = { execute() { MultiChatboxPrompt.getPending(player); manager.reset(); } };
      manager.startDialogues(new DialogueChainBuilder().add(new ActionDialogue(0, drop)), talk.owner);
    } else talk.cancel?.();
  }

  /**
   * Plays a variant of the quest's page and returns its owner, or null when there is none. `select` narrows or changes its
   * steps; `there` says whether the player is still where the talk is (their own tile, unless a scene moves them).
   */
  function play(player, npcId, variant, { select, npc = null, there = here(player) } = {}) {
    const talk = { here: there };
    const request = { player, npcId, npc, variant: { page, variant }, exact: true, select, handled: false };
    end(player, active.get(player));
    active.set(player, talk);
    api.emitCustomEvent("npc-dialogue:start", request);
    if (!request.handled) {
      active.delete(player);
      return null;
    }
    const sender = player.getPacketSender(), manager = player.getDialogueManager();
    talk.cancel = request.cancel;
    if (talk.ended) { // by what its first line brought
      talk.cancel();
      return null;
    }
    talk.owner = manager.getOwner() ?? sender.getChatboxOwner();
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, talk, false); }
      execute() {
        if (!over(player, talk) && (manager.getOwner() === talk.owner || sender.getChatboxOwner() === talk.owner)) return;
        end(player, talk);
        flush(player);
        if (deferred.get(player) === talk && player.isRegistered()) return;
        this.stop();
      }
    })());
    return talk.owner;
  }

  function windowOpened({ player }) {
    const talk = active.get(player);
    if (talk?.owner && over(player, talk)) end(player, talk);
  }

  /** "player:input", before a Continue or a menu's pick is dispatched: one of a talk that is over does nothing. */
  function answered(input) {
    const { player, packet } = input;
    const talk = active.get(player), hidden = deferred.get(player);
    if (!talk?.owner && !hidden) return;
    if (hidden) flush(player);
    const sender = player.getPacketSender();
    const lost = talk?.owner && over(player, talk);
    if (packet?.type === "dialogue_continue" && packet.widgetId >>> 16 === sender.getChatboxGroupId()
      && ((lost && sender.getChatboxOwner() === talk.owner) || (hidden && sender.getChatboxOwner() === hidden.owner))) {
      input.handled = true;
    }
    if (lost) end(player, talk);
  }

  /** The last listener of the page's lines and actions: what comes with one, or follows it, waits for the check. */
  function hold(event) {
    if (event.playing?.page !== page || event.end || event.skip) return;
    const { player } = event, talk = active.get(player);
    if (!talk) return;
    const checked = (run) => () => over(player, talk) ? end(player, talk) : run?.();
    if (event.kind !== "message") event.before = checked(event.before);
    event.after = checked(event.after);
  }

  /** The first listener of the page's menus and picks. */
  function check(event) {
    const talk = active.get(event.player);
    if (event.playing?.page !== page || !talk?.owner || !over(event.player, talk)) return;
    event.handled = event.end = true;
    end(event.player, talk);
  }

  /** Ends whatever talk of the quest's is open. */
  const stop = (player) => end(player, active.get(player));

  function register() {
    api.onCustomEvent("npc-dialogue:action", hold);
    api.onCustomEvent("npc-dialogue:line", hold);
    api.onCustomEvent("npc-dialogue:choice", check);
    api.onCustomEvent("npc-dialogue:menu", check);
    api.onCustomEvent("interface:opened", windowOpened);
    api.onCustomEvent("player:input", answered);
  }

  return { play, stop, settled, covered, register };
};
