"use strict";

/**
 * Cold War's talks end when the player is taken out of them: moved elsewhere (a teleport, `moveTo`, a forced move from its
 * start on), teleporting or dead. The line, box or menu still open then goes on to nothing: no line, no stage, no item. A walk
 * closes the chat by itself. Ours: no public recording continues such a line.
 *
 * Each talk has an owner, which its boxes and menus carry: a chatbox up in its place that isn't its own (a dialogue, a lone
 * message or item box, a menu) ends the talk and is left as it is. So does a window opened over it: the bank or another main
 * modal, a creation menu, or a prompt for an amount or a name.
 *
 * A scene moves its own player: `moved(player)` after such a move tells their talk that it was the quest's doing.
 */
const CREATION_MENU = 270; // skillmulti
const CHAT_MODAL = (162 << 16) | 568; // chatbox:chatmodal
/** Mount types that take the place of what is open; an overlay leaves it. */
const MODAL_TYPES = new Set([0, 3]);
const NAMES = ["line", "menu", "choice", "hook", "action"].map((name) => `npc-dialogue:${name}`);

/** `onEnd(player)` runs as a talk ends, whichever way. */
module.exports = function createGuard(api, onEnd) {
  /** The `playing` or `startedOn` a talk's events share -> the talk. */
  const talks = new WeakMap();
  /** Player -> the talk `play` is opening for them, until its owner is known. */
  const opening = new WeakMap();
  /** Player -> the talk `play` opened for them last. */
  const latest = new WeakMap();
  const owners = new WeakSet();
  // A direct sub-interface mount can reuse the dialogue group without changing its chatbox owner.
  const replacements = new WeakSet();
  function mounted(sender) {
    const mount = sender.getSubInterfaceAt(CHAT_MODAL);
    return mount?.groupId === sender.getChatboxGroupId() && !replacements.has(mount);
  }

  /** Our talk of a dialogue event; none for a talk this quest didn't open. */
  function talkOf({ player, startedOn }) {
    const known = startedOn && talks.get(startedOn);
    if (known) return known;
    const talk = opening.get(player);
    if (talk && startedOn) talks.set(startedOn, talk);
    return talk ?? null;
  }

  const leaving = (player) => player.isRegistered?.() === false || player.isDyingReturn?.() === true || player.getHitpoints?.() <= 0
    || player.isTeleportingReturn?.() === true || player.getForceMovement?.() != null;

  /** Whether another chatbox than the talk's is up. */
  function displaced(player, talk) {
    const sender = player.getPacketSender();
    return talk.owner != null && sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== talk.owner;
  }

  /** The answers an amount or a name prompt is waiting to give. */
  const promptsOf = (player) => [player.getEnteredAmountAction?.() ?? null, player.getEnteredSyntaxAction?.() ?? null];
  const prompted = (player, talk) => promptsOf(player).some((action, n) => action !== null && action !== talk.prompts[n]);

  const over = (player, talk) => talk.ended || leaving(player) || talk.serial !== player.getTeleportSerial() || displaced(player, talk)
    || prompted(player, talk) || player.getInterfaceId() > 0
    || player.getPacketSender().getOpenSubInterfaces().some(({ groupId, type }) =>
      groupId !== player.getPacketSender().getChatboxGroupId() && MODAL_TYPES.has(type))
    || (talk.menuOpens != null && player.getPacketSender().getInterruptibleInterfaceOpens() > talk.menuOpens);

  /** Whether the talk's own box or menu is what the chatbox has up. */
  const boxUp = (player, talk) => player.getPacketSender().getChatboxGroupId() >= 0 && player.getPacketSender().getChatboxOwner() === talk.owner;

  /** Ends the talk's own dialogue and chatbox, and nothing that has come in their place. */
  function close(player, talk) {
    if (talk.ended) return;
    talk.ended = true;
    const sender = player.getPacketSender();
    const menu = player.getCreationMenu() && sender.getSubInterfaceAt(CHAT_MODAL);
    shut(player, talk);
    onEnd(player);
    // Leaving a copy can cancel a make menu while the displaced line is still the logical chatbox.
    if (menu?.groupId === CREATION_MENU && !player.getCreationMenu() && sender.getSubInterfaceAt(CHAT_MODAL) === menu) {
      sender.closeCreationMenu();
    }
  }

  function shut(player, talk) {
    if (latest.get(player) === talk) latest.delete(player);
    if (boxUp(player, talk) && !mounted(player.getPacketSender())) {
      // Another interface replaced the mount. Drop the old dialogue and choice without remounting the menu.
      const { DialogueChainBuilder, ActionDialogue, MultiChatboxPrompt } = api.core;
      const manager = player.getDialogueManager();
      const drop = { execute() { MultiChatboxPrompt.getPending(player); manager.reset(); } };
      manager.startDialogues(new DialogueChainBuilder().add(new ActionDialogue(0, drop)), talk.owner);
      return;
    }
    talk.cancel?.();
  }

  /** The last word on each event: what follows its Continue is checked again as the player continues. */
  function hold(name, event) {
    const { player } = event, talk = player && talkOf(event);
    if (!talk) return;
    if (over(player, talk)) {
      event.handled = true;
      event.end = true;
      if (name !== "npc-dialogue:line") return void close(player, talk);
    }
    // An end, the transcript's own or a handler's, bypasses the finish step appended to it.
    if (name === "npc-dialogue:action" && (event.step?.type === "end" || event.end)) {
      event.handled = true;
      return void close(player, talk);
    }
    if (name === "npc-dialogue:menu") talk.menuOpens = player.getPacketSender().getInterruptibleInterfaceOpens() + 1;
    if (name === "npc-dialogue:choice") talk.menuOpens = null;
    const checked = (then) => () => (over(player, talk) ? close(player, talk) : then?.());
    // A line is built a few lines before it shows, so it is looked at again there.
    if (name === "npc-dialogue:line") event.before = checked(event.before);
    if (name === "npc-dialogue:line" || event.kind === "message") event.after = checked(event.after);
  }

  /** A look at the talk on every tick until it is done, for what comes over it without a word. */
  function watch(player, talk) {
    const { Task, TaskManager } = api.core;
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, talk, false); }
      execute() {
        const on = player.getDialogueManager().getOwner() === talk.owner || boxUp(player, talk);
        if (on && latest.get(player) === talk && !over(player, talk)) return;
        // Also with another dialogue already in its place: a scene waits to hear that its talk is over.
        close(player, talk);
        this.stop();
      }
    })());
  }

  function windowOpened({ player, targetUid, type }) {
    const talk = latest.get(player);
    if (!talk) return;
    if (targetUid === CHAT_MODAL) {
      const mount = player.getPacketSender().getSubInterfaceAt(targetUid);
      if (mount) replacements.add(mount);
    }
    if (targetUid === CHAT_MODAL || MODAL_TYPES.has(type)) close(player, talk);
  }

  /** "player:input": an answer to the talk's own box or menu once the talk is over goes to nothing. */
  function answered(input) {
    const { player, packet } = input;
    const talk = latest.get(player), sender = player.getPacketSender();
    if (packet?.type === "dialogue_amount" || packet?.type === "dialogue_input") {
      if (talk && sender.getInterruptibleInterfaceOpens() > talk.opens) close(player, talk);
      return;
    }
    const group = packet?.type === "dialogue_continue" ? packet.widgetId >>> 16
      : packet?.type === "widget_action" ? packet.groupId : null;
    if (group !== sender.getChatboxGroupId()) return;
    // Option prompts consume the click before interface-action listeners run.
    const stale = input.clickedMount !== undefined && input.clickedMount !== sender.getSubInterfaceAt(CHAT_MODAL);
    if (owners.has(sender.getChatboxOwner()) && (stale || !mounted(sender))) {
      input.handled = true;
      return;
    }
    if (!talk || !boxUp(player, talk) || !over(player, talk)) return;
    input.handled = true;
    close(player, talk);
  }

  /** Plays a transcript with an owner of its own, by NpcDialogues' named playback. */
  function play(player, npcId, variant, select, npc = null) {
    const talk = { serial: player.getTeleportSerial(), prompts: promptsOf(player), ended: false };
    opening.set(player, talk);
    const finish = { type: "play", play: () => { close(player, talk); return []; } };
    const request = { player, npc, npcId, variant, exact: true, handled: false, select(steps) {
      const picked = select ? select(steps) : steps;
      return picked?.length ? [...picked, finish] : [];
    } };
    api.emitCustomEvent("npc-dialogue:start", request);
    opening.delete(player);
    if (!request.handled) return false;
    talk.cancel = request.cancel;
    talk.owner = player.getDialogueManager().getOwner() ?? player.getPacketSender().getChatboxOwner();
    talk.opens = player.getPacketSender().getInterruptibleInterfaceOpens();
    if (talk.owner) owners.add(talk.owner);
    if (talk.ended) return true;
    latest.set(player, talk);
    watch(player, talk);
    return true;
  }

  function guarded(handler, event) {
    const talk = event.player && talkOf(event);
    if (talk && over(event.player, talk)) return;
    handler(event);
  }

  return {
    play,
    /** The quest's way to a dialogue event: silent for a talk that is over. */
    listen(name, handler) {
      api.onCustomEvent(name, guarded.bind(null, handler));
    },
    /** Whether a talk of the quest's is on. */
    going(player) {
      const talk = latest.get(player);
      return talk != null && !over(player, talk);
    },
    /** The quest has moved the player itself, inside a scene of the talk. */
    moved(player) {
      const talk = latest.get(player);
      if (talk) talk.serial = player.getTeleportSerial();
    },
    /** Registered after the quest's own listeners. */
    holdAll() {
      for (const name of NAMES) api.onCustomEvent(name, hold.bind(null, name));
      api.onCustomEvent("interface:opened", windowOpened);
      api.onCustomEvent("player:input", answered);
    },
  };
};
