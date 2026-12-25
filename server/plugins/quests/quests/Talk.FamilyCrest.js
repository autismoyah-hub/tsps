"use strict";

/**
 * Family Crest's talks end when the player is taken out of them: moved elsewhere (a teleport, `moveTo`, a forced move
 * from its start on), teleporting or dead. The line, box or menu still open then goes on to nothing: no line, no stage, no item. A walk closes the chat by
 * itself. Ours: no public recording continues such a line.
 *
 * The quest plays its talks itself (`play`), so each has an owner, which its boxes and menus carry: a chatbox up in its
 * place that isn't its own (a dialogue, a lone message or item box, a menu) ends the talk and is left as it is.
 */
module.exports = function createTalks({ api, pages }) {
  /** The `playing` a talk's events share, and the `startedOn` its hooks have instead -> { serial, page, owner, cancel }. */
  const talks = new WeakMap();
  /** Player -> the talk `play` is opening for them, until its owner is known. */
  const opening = new WeakMap();
  const NAMES = ["line", "menu", "choice", "hook", "action"].map((name) => `npc-dialogue:${name}`);

  /** The talk of a dialogue event, noted with the player's teleports so far as its first event comes: as it starts. */
  function talkOf({ player, playing, startedOn }) {
    const talk = talks.get(playing ?? startedOn) ?? opening.get(player) ?? { serial: player.getTeleportSerial?.() };
    for (const key of [playing, startedOn]) if (key) talks.set(key, talk);
    talk.page ??= playing?.page;
    return talk;
  }

  /** A hook event has no `playing`: its talk's earlier events have noted whose it is. */
  const ours = (event) => pages.has(event.playing?.page ?? talkOf(event).page);

  const leaving = (player) => player.isRegistered?.() === false || player.isDyingReturn?.() === true || player.getHitpoints?.() <= 0
    || player.isTeleportingReturn?.() === true || player.getForceMovement?.() != null;

  /** Whether another chatbox than the talk's is up. A talk this quest didn't open has no owner and can't tell. */
  function displaced(player, talk) {
    if (talk.owner == null) return false;
    const sender = player.getPacketSender();
    return sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== talk.owner;
  }

  const over = (player, talk) => leaving(player) || talk.serial !== player.getTeleportSerial?.() || displaced(player, talk);

  /**
   * Ends the talk's own dialogue and chatbox, and nothing that has come in their place. The playback's `cancel` does both, and
   * stops it for good: after a last box it would otherwise go on to its end, which closes whatever is up by then.
   */
  function close(player, talk) {
    if (talk.cancel) return void talk.cancel();
    const manager = player.getDialogueManager(), sender = player.getPacketSender();
    if (sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() == null) sender.closeInterface(sender.getChatboxGroupId());
    if (manager.getOwner() == null) manager.reset();
  }

  /** Ends the event's talk there if its player has left it. */
  function ended(event) {
    const talk = talkOf(event);
    if (!over(event.player, talk)) return false;
    event.handled = true;
    event.end = true;
    return true;
  }

  /** The last word on each event: what follows its Continue is checked again as the player continues. */
  function hold(name, event) {
    if (!event.player || !ours(event)) return;
    const { player } = event, talk = talkOf(event);
    if (ended(event) && name !== "npc-dialogue:line") return void close(player, talk);
    const checked = (then) => () => (over(player, talk) ? close(player, talk) : then?.());
    // A line is built a few lines before it shows, so it is looked at again there.
    if (name === "npc-dialogue:line") event.before = checked(event.before);
    if (name === "npc-dialogue:line" || event.kind === "message") event.after = checked(event.after);
  }

  return {
    /** Plays a transcript with an owner of its own, by NpcDialogues' named playback. */
    play(player, npcId, variant, select, npc = null) {
      const talk = { serial: player.getTeleportSerial?.() };
      opening.set(player, talk);
      const request = { player, npc, npcId, variant, select, exact: true, handled: false };
      api.emitCustomEvent("npc-dialogue:start", request);
      opening.delete(player);
      if (!request.handled) return false;
      talk.cancel = request.cancel;
      talk.owner = player.getDialogueManager().getOwner() ?? player.getPacketSender().getChatboxOwner();
      return true;
    },
    /** The quest's way to a dialogue event: silent for a talk that is over. */
    listen(name, handler) {
      api.onCustomEvent(name, (event) => {
        if (event.player) talkOf(event);
        if (event.player && ours(event) && ended(event)) return;
        handler(event);
      });
    },
    /** For a step the quest answers on another quest's page (Family Pest's "Gauntlets"): whether its player is still in the talk. */
    ended,
    /** Registered after the quest's own listeners. */
    holdAll() {
      for (const name of NAMES) api.onCustomEvent(name, hold.bind(null, name));
    },
  };
};
