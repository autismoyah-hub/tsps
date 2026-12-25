/**
 * Every talk of The Fremennik Trials ends when a teleport, a death or any other move takes the player out of it: the
 * line, menu or box still on screen then goes on to nothing. A walk closes the chat by itself.
 * Ours: no public recording continues such a line.
 */
const { taken } = require("../../world/Landing");

/** Called as a talk or a step starts: the check for its end, whether nothing (a death, a teleport, a move) has taken the player since. */
function staying(player) {
  const serial = player.getTeleportSerial?.();
  return () => !taken(player) && player.getTeleportSerial?.() === serial;
}

/** The chat heads' interfaces: the player's (or a speaker's on the right) and an NPC's. */
const LINE_GROUPS = new Set([217, 231]);
/** Whether a line is what the player continues, not a box another plugin has laid over it. */
const onLine = (player) => LINE_GROUPS.has(player.getPacketSender().getChatboxGroupId());

/** Ends the talk on screen. */
function endTalk(player) {
  player.getDialogueManager().reset();
  player.getPacketSender().sendInterfaceRemoval();
}

/** `guards(page)`: whether that transcript page is this guard's. */
function createTalkGuard(guards) {
  /** A talk (`playing`, one object for all its dialogue events) -> its {@link staying}. */
  const talks = new WeakMap();
  /** Player -> the talk they had last: a hook event does not name its own. */
  const last = new WeakMap();

  /** Whether the talk of this dialogue event has lost its player; the talk's first event notes where it stands. */
  function lost({ player, playing }) {
    if (!player || !guards(playing?.page)) return false;
    if (!talks.has(playing)) talks.set(playing, staying(player));
    last.set(player, playing);
    return !talks.get(playing)();
  }

  /** First of the choice and action handlers: true when the talk ends there. */
  function endsAt(event) {
    if (!lost(event)) return false;
    event.handled = true;
    event.end = true;
    return true;
  }

  /** The same for a hook, which belongs to the player's last talk. */
  function endsHook(event) {
    const playing = last.get(event.player);
    if (!playing || talks.get(playing)()) return false;
    event.end = true;
    return true;
  }

  /** First of the line handlers: true when the line is not said. */
  function skips(event) {
    if (!lost(event)) return false;
    event.skip = true;
    return true;
  }

  /** Last of the line handlers: whatever they set to follow the line's continue waits for the check. */
  function holdLine(event) {
    if (event.skip || !event.player || !guards(event.playing?.page)) return;
    const { after } = event;
    event.after = () => {
      if (lost(event) || !onLine(event.player)) endTalk(event.player);
      else after?.();
    };
  }

  /** The same for a talk whose last line another plugin follows itself (a ferryman's): each line checks as its turn comes. */
  function checkLine(event) {
    if (event.skip || !event.player || !guards(event.playing?.page)) return;
    const { before } = event;
    event.before = () => {
      if (lost(event)) endTalk(event.player);
      else before?.();
    };
  }

  /** A menu is not drawn, nor a long one's next page. */
  function holdMenu(event) {
    if (!lost(event)) return;
    event.handled = true;
    endTalk(event.player);
  }

  return { lost, endsAt, endsHook, skips, holdLine, checkLine, holdMenu };
}

module.exports = { createTalkGuard, staying, endTalk };
