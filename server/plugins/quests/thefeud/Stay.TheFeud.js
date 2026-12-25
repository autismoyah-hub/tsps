/**
 * Whether the player is still where a talk or an act of The Feud left them. Ours, as no public recording cuts one short:
 *
 * - a talk ends when they are taken out of it (moved, teleporting or dead): the line, box or menu still up then goes on to
 *   nothing. It goes by where it began and by the player, never by the NPC, who may have left the world. Another chatbox up
 *   in its place, of whatever kind, ends it too, and is left as it is;
 * - an act of some ticks (hiding, turning the dial, a pocket) ends the same way, and by default when any box or window has
 *   opened since. One held to its tile (`reach` 0) ends with a walk begun, too. Each says so with the check `act` returns.
 */
const { onTheWay, taken } = require("../../world/Landing");
const { PAGE } = require("./Script.TheFeud");

/** A talk begins while the last step of the walk to it is still being made. */
const TALK_REACH = 3;
/** Whether something else has the player: a death, a teleport, or a forced movement not landed yet. */
const swept = (player) => taken(player) || player.getForceMovement?.() != null;
const NAMES = ["line", "menu", "choice", "hook", "action", "condition"].map((name) => `npc-dialogue:${name}`);

module.exports = function createStay(api) {
  const { Task, TaskManager } = api.core;
  /** A talk (the `playing` its events share, or its `startedOn` where they have none) -> { stayed, owner, watched, ended }. */
  const talks = new WeakMap();

  /** From now on, whether the player is alive, not leaving, moved by nothing and within `reach` tiles of `tile`, in the same copy of the map. */
  function stays(player, reach, tile = player.getLocation()) {
    const moved = onTheWay(player);
    const from = tile.clone();
    const area = player.getPrivateArea?.() ?? null;
    return () => {
      const at = player.getLocation();
      return player.isRegistered?.() !== false && moved() && !swept(player) && (player.getPrivateArea?.() ?? null) === area
        && at.getZ() === from.getZ() && Math.max(Math.abs(at.getX() - from.getX()), Math.abs(at.getY() - from.getY())) <= reach;
    };
  }

  /** The check for an act begun now: `reach` and `tile` as in `stays`, and (`boxes: false` leaves it out) no box or window opened since. */
  function act(player, { reach = 0, tile, boxes = true } = {}) {
    const near = stays(player, reach, tile);
    const stayed = () => near() && (reach > 0 || player.getMovementQueue().size() === 0);
    const sender = player.getPacketSender();
    const opens = sender.getInterruptibleInterfaceOpens();
    return () => stayed() && (!boxes || (sender.getInterruptibleInterfaceOpens() === opens && !sender.hasModalInterface()));
  }

  const ours = ({ playing }) => playing?.page === PAGE;

  function talkOf({ player, playing, startedOn }) {
    const key = playing ?? startedOn;
    let talk = talks.get(key);
    if (!talk) talks.set(key, talk = { stayed: stays(player, TALK_REACH), owner: undefined, watched: false, ended: false });
    return talk;
  }

  /** Whether a chatbox that is not the talk's is up; a talk with no owner yet can't tell. */
  function displaced(player, talk) {
    const sender = player.getPacketSender();
    return talk.owner !== undefined && sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== talk.owner;
  }

  /** Whether the talk may not go on: also in the very tick another box came up, before `watch` has seen it. */
  const lost = (player, talk) => talk.ended || !talk.stayed() || displaced(player, talk);

  function drop(player, talk) {
    talk.ended = true;
    const dialogues = player.getDialogueManager();
    if (dialogues.getOwner() === talk.owner) dialogues.reset();
  }

  /** Ends the talk and closes its own chatbox; whatever else is open stays. */
  function close(player, talk) {
    talk.ended = true;
    talk.owner ??= player.getDialogueManager().getOwner();
    if (talk.owner === undefined) return;
    drop(player, talk);
    player.getPacketSender().closeChatboxFor(talk.owner);
  }

  /** On every tick from its first box on: a talk its player has left, or whose chat another box has taken, is over. */
  function watch(player, talk) {
    const dialogues = player.getDialogueManager();
    talk.owner ??= dialogues.getOwner();
    if (talk.owner === undefined || talk.watched) return;
    talk.watched = true;
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, talk, false); }
      execute() {
        if (!talk.stayed()) close(player, talk);
        else if (displaced(player, talk)) drop(player, talk);
        const on = dialogues.getOwner() === talk.owner || player.getPacketSender().getChatboxOwner() === talk.owner;
        if (!on || player.isRegistered?.() === false) this.stop();
      }
      stop() { talk.watched = false; super.stop(); }
    })());
  }

  function over(event) {
    if (!event.player || !ours(event) || !lost(event.player, talkOf(event))) return false;
    event.handled = true;
    event.end = true;
    return true;
  }

  /** After the units' own handlers: the same check when a line comes up, and when a line or box is continued. */
  function hold(event, name) {
    if (!event.player || !ours(event)) return;
    const { player, before, after } = event;
    const talk = talkOf(event);
    const line = name === "npc-dialogue:line";
    if (over(event) && !line) return void close(player, talk);
    const checked = (then) => () => {
      if (lost(player, talk)) return close(player, talk);
      watch(player, talk);
      return then?.();
    };
    if (line) event.before = checked(before);
    else if (name === "npc-dialogue:menu" || name === "npc-dialogue:action") watch(player, talk);
    if (line || event.kind === "message") event.after = checked(after);
    // A box continued under another one: with a pause to wait for, NpcDialogues looks whether the chat is still the talk's
    // before it goes on, and leaves the other box; with none it would play the next step over it.
    if (event.kind === "message" && event.box) event.box = { ...event.box, get pauseTicks() { return lost(player, talk) ? 1 : undefined; } };
  }

  /** For a pause in the talk of `event`: whether it is still held open for its player. */
  function going(event) {
    const { player } = event;
    const talk = talkOf(event);
    const dialogues = player.getDialogueManager();
    const owner = dialogues.getOwner();
    talk.owner ??= owner;
    return () => dialogues.isActive() && dialogues.getOwner() === owner && !lost(player, talk);
  }

  return {
    act,
    swept,
    going,
    /** The quest's way to a dialogue event: silent for a talk that is over. */
    listen: (name, handler) => api.onCustomEvent(name, (event) => { if (!over(event)) handler(event); }),
    /** Registered once, after every handler of the quest. */
    holdAll() { for (const name of NAMES) api.onCustomEvent(name, (event) => hold(event, name)); },
  };
};
