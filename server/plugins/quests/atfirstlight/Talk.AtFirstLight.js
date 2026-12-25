/**
 * At First Light's talks end when the player is taken out of them: moved elsewhere (a teleport, `moveTo`, a forced move), dead or
 * on the way out with a teleport. The line, box, menu or pause still open then goes on to nothing: no line, no stage, no item.
 * Ours: no public recording continues such a line.
 *
 * Each talk has an owner of its own (`play`), which its lines, boxes and menus carry. Any other chatbox up in its place, of
 * whatever kind, ends the talk and is left as it is.
 */
module.exports = function createTalks(api, { page: PAGE, ownPages }) {
  const { CountdownTask, Task, TaskManager } = api.core;
  const { startTranscript } = require("../QuestRuntime");
  const { taken } = require("../../world/Landing");

  /** A talk (the `playing` its events share, and the `startedOn` its hooks have instead) -> { serial, ours, owner, watched, over }. */
  const talks = new WeakMap();
  const NAMES = ["line", "menu", "choice", "hook", "action", "condition"].map((name) => `npc-dialogue:${name}`);

  const serial = (player) => player.getTeleportSerial?.();
  /** Dead, teleporting from the cast on, or being carried by a forced movement that has not landed. */
  const leaving = (player) => taken(player) || player.getForceMovement?.() != null;

  /** The talk of a dialogue event, noted with the teleports so far as its first event comes. Its lines name the page for its hooks. */
  function talkOf({ player, playing, startedOn }) {
    const talk = talks.get(playing ?? startedOn) ?? talks.get(startedOn) ?? { serial: serial(player), ours: false };
    if (playing) talk.ours = playing.page === PAGE || ownPages.includes(playing.page);
    for (const key of [playing, startedOn]) if (key) talks.set(key, talk);
    return talk;
  }

  /** Once over, a talk stays over: the engine plays on past a box's continue whatever its `after` did. */
  const lost = (player, talk) => talk.over === true || leaving(player) || talk.serial !== serial(player);

  /** Whether a chatbox that is not the talk's is up. */
  function displaced(player, talk) {
    const sender = player.getPacketSender();
    return sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== talk.owner;
  }

  /**
   * Ends the talk and closes its own chatbox, and nothing that has come in its place. But a lone box of nobody's over the talk's
   * is what the player just `continued`, and that closes it (as DialogueManager.closeUnownedBox does).
   */
  function close(player, talk, continued = false) {
    const dialogues = player.getDialogueManager(), sender = player.getPacketSender();
    talk.over = true;
    sender.closeChatboxFor(talk.owner);
    if (dialogues.getOwner() === talk.owner) dialogues.reset();
    if (continued && displaced(player, talk) && sender.getChatboxOwner() === undefined) sender.closeInterface(sender.getChatboxGroupId());
  }

  /**
   * From the talk's first box on, a look at the chat on every tick until the talk is gone. It is there before any pause's own
   * timer, so a pause displaced is over before it could go on.
   */
  function watch(player, talk) {
    if (talk.watched) return;
    const dialogues = player.getDialogueManager();
    talk.watched = true;
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, talk, false); }
      execute() {
        if (displaced(player, talk)) {
          talk.over = true;
          if (dialogues.getOwner() === talk.owner) dialogues.reset();
        }
        const on = dialogues.getOwner() === talk.owner || player.getPacketSender().getChatboxOwner() === talk.owner;
        if (!on || player.isRegistered?.() === false) this.stop();
      }
      stop() { talk.watched = false; super.stop(); }
    })());
  }

  /** A line that is never shown: where a talk that is over stops, as its `before` finds it so (`hold`). */
  const STOP = Object.freeze({ player: "..." });

  /**
   * Ends the talk at this event. NpcDialogues answers the `end` of a message or a condition by closing every interface, a bank
   * or another's chatbox too, so those two go on instead to a line that is over before it shows.
   */
  function endAt(event, name) {
    close(event.player, talkOf(event));
    event.handled = true;
    if (event.kind === "message") Object.assign(event, { box: undefined, steps: [STOP] });
    else if (name !== "npc-dialogue:condition") event.end = true;
  }

  /** Whether this event belongs to a talk of ours that has lost its player; it is ended there, but a line only as it would show. */
  function over(event, name) {
    const { player } = event, talk = talkOf(event), isLine = name === "npc-dialogue:line";
    if (!talk.ours) return false;
    // Every event but a line's comes from inside the talk's own chain, or from a menu it has shown.
    if (!isLine) talk.owner ??= player.getDialogueManager().getOwner();
    if (!lost(player, talk)) return false;
    if (!isLine) endAt(event, name);
    return true;
  }

  /** A line comes a few lines early, so its own check waits until it shows; the others are answered on the spot. */
  function hold(event, name) {
    const { player, before, after } = event;
    if (!player) return;
    const ended = over(event, name), talk = talkOf(event), isLine = name === "npc-dialogue:line";
    if (!talk.ours || ended && !isLine) return;
    const checked = (then, continued = false) => () => {
      talk.owner ??= player.getDialogueManager().getOwner();
      if (lost(player, talk) || displaced(player, talk)) return close(player, talk, continued);
      watch(player, talk);
      return then?.();
    };
    if (isLine) event.before = checked(before);
    else if (name === "npc-dialogue:menu" || name === "npc-dialogue:action") watch(player, talk); // may be its first box
    if (isLine || event.kind === "message") event.after = checked(after, true);
  }

  return {
    /** The quest's way to a dialogue event: silent for a talk that has lost its player. */
    listen(name, handler) {
      api.onCustomEvent(name, (event) => {
        if (!event.player || !over(event, name)) handler(event);
      });
    },
    /** Registered once, after the quest's own listeners: the same check on what shows next and what follows each continue. */
    holdAll() {
      for (const name of NAMES) api.onCustomEvent(name, (event) => hold(event, name));
    },
    /** Ends the talk at one of its message boxes, which then does not show. */
    endAt,
    /** Plays a transcript with an owner. */
    play(player, npcId, page, variant, select, npc = null) {
      return startTranscript(api, player, npcId, page, variant, select, npc, { scoped: true });
    },
    /**
     * Runs `then` in `ticks` ticks for a player still on their tile, alive and going nowhere, with nothing opened since; `always`
     * runs first either way, if they are still in the world. What was opened meanwhile is left as it is.
     */
    later(player, ticks, then, always) {
      const from = player.getLocation().clone(), at = serial(player);
      const sender = player.getPacketSender(), opens = sender.getInterruptibleInterfaceOpens();
      TaskManager.submit(new CountdownTask(player, ticks, () => {
        always?.();
        if (player.isRegistered?.() === false || leaving(player) || serial(player) !== at || !from.equals(player.getLocation())) return;
        if (!sender.hasModalInterface() && sender.getInterruptibleInterfaceOpens() === opens) then();
      }));
    },
  };
};
