"use strict";
const { taken } = require("../../world/Landing");

/**
 * Elemental Workshop II's message and item boxes, lines and menus, the workbench's make menu, and busy (varbit 12393) while one is up.
 *
 * Each has an owner, so a Continue or a choice counts only while that box is still what the chat shows and its player has not
 * been taken away from it: dead, teleporting, in a forced move or moved elsewhere. Another feature's box in its place, a window or
 * a creation menu opened over it, or a prompt for an amount or a name ends it and is left as it is. Ours: no public recording
 * shows any of these. A walk closes the chat by itself.
 *
 * Live says busy from the box to its answer, and through it when another follows on the same tick (rsprox.com
 * a1475de85bcb4b23befb314fd5aed33f t1272-1277, t272-281). For a box that a click on a loc opens at once it says so a tick after
 * the box (t348-349, t747-748, t1279 is a tick after its pull), for any other with it (t272, t836, t1028).
 */
const MAIN_MODAL = (161 << 16) | 16; // toplevel_osrs_stretch:mainmodal
const CHAT_MODAL = (162 << 16) | 568; // chatbox:chatmodal
const CREATION_MENU = 270; // skillmulti
/** Mount types that take the place of what is open; an overlay leaves it. */
const MODAL_TYPES = new Set([0, 3]);

module.exports = function createBoxes(api, { isHeld }) {
  const { ActionDialogue, CreationMenu, DialogueChainBuilder, OptionDialogue, Task, TaskManager } = api.core;
  /** Player -> their latest box: { player, owner, serial, prompts, under }. */
  const latest = new WeakMap();
  /** Player -> the workbench's make menu: { player, creation, serial, at, prompts, under }. */
  const making = new WeakMap();
  /** Whether a click on a loc or an NPC is being answered right now. */
  let clicked = false;

  const gone = (player) => taken(player) || player.isRegistered?.() === false || player.getForceMovement() != null;
  /** The answers an amount or a name prompt is waiting to give. */
  const promptsOf = (player) => [player.getEnteredAmountAction?.() ?? null, player.getEnteredSyntaxAction?.() ?? null];
  const prompted = ({ player, prompts }) => promptsOf(player).some((action, n) => action !== null && action !== prompts[n]);
  const chat = (player) => player.getPacketSender().getSubInterfaceAt(CHAT_MODAL)?.groupId;
  /** The windows open: a main interface by its own id, and any mounted without one. */
  const windows = (player) => [player.getInterfaceId(), ...player.getPacketSender().getOpenSubInterfaces()
    .filter(({ targetUid, type }) => targetUid !== CHAT_MODAL && MODAL_TYPES.has(type)).map(({ groupId }) => groupId)].filter((id) => id > 0);
  /** Whether a window has opened over a box or menu since it came up. */
  const covered = ({ player, under }) => windows(player).some((id) => !under.includes(id));

  /** Whether nothing is up that a box would take the place of or cover: a chatbox, a menu, a prompt, or a window but `except`. */
  const clear = (player, except = null) => chat(player) === undefined && windows(player).every((id) => id === except)
    && !player.getPacketSender().hasInputPrompt();
  /** What a box or menu is checked against until its answer. */
  const asOpened = (player) => ({ player, serial: player.getTeleportSerial(), prompts: promptsOf(player), under: windows(player) });

  /** Whether the box is what the chat has up. A creation menu takes its place without a word to the sender. */
  function up({ player, owner }) {
    const sender = player.getPacketSender();
    return sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() === owner && chat(player) === sender.getChatboxGroupId();
  }
  const over = (box) => !up(box) || gone(box.player) || box.serial !== box.player.getTeleportSerial() || covered(box) || prompted(box);

  const makingUp = ({ player, creation }) => player.getCreationMenu() === creation && chat(player) === CREATION_MENU;
  const makingOver = (menu) => !makingUp(menu) || gone(menu.player) || menu.serial !== menu.player.getTeleportSerial()
    || !menu.player.getLocation().equals(menu.at) || covered(menu) || prompted(menu);

  // ---- Busy ----

  /** Takes busy off, unless a machine, a box or a window keeps it on: a window's own close does it. */
  function idle(player) {
    const box = latest.get(player), menu = making.get(player);
    if (isHeld(player) || (box && up(box)) || (menu && makingUp(menu)) || player.getInterfaceId() > 0) return;
    player.getPacketSender().setBusyModal(false);
  }

  /** Busy while `still()`: now, or a tick from now for what a click on a loc has opened. */
  function busy(player, still) {
    if (!clicked) return void player.getPacketSender().setBusyModal(true);
    const task = new Task(1, false);
    task.execute = () => {
      task.stop();
      if (still()) player.getPacketSender().setBusyModal(true);
    };
    TaskManager.submit(task);
  }

  /** One of the quest's windows, busy while it is open; its close, by any route, ends that (PacketSender.setBusyModal). */
  function openWindow(player, id) {
    player.getPacketSender().sendInterface(id);
    busy(player, () => player.getInterfaceId() === id);
  }

  // ---- Boxes ----

  /** Closes the box and its chain, and nothing that has come in their place. */
  function close(box) {
    const { player, owner } = box, manager = player.getDialogueManager();
    if (up(box)) player.getPacketSender().closeChatboxFor(owner);
    if (manager.getOwner() === owner) manager.reset();
    idle(player);
  }

  /** The box's Continue or choice: closed, then `then` if it was still theirs to answer. Busy lasts through what `then` opens. */
  function answer(box, then) {
    const { player } = box, stale = over(box);
    player.getPacketSender().holdBusyModal(() => {
      close(box);
      if (!stale) then?.();
    });
    idle(player);
  }

  /** `look` on every tick until it is done: for what comes over a box without a word, a prompt, a move or another's box. */
  function everyTick(key, look) {
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, key, false); }
      execute() { if (look() === false) this.stop(); }
    })());
  }

  function open(player, entry) {
    const box = { ...asOpened(player), owner: {} };
    latest.set(player, box);
    player.getDialogueManager().startDialogues(entry(box), box.owner);
    busy(player, () => up(box));
    everyTick(box.owner, () => {
      const sender = player.getPacketSender();
      // Gone from the chat with the menu that took its place: the sender still has it down as open.
      if (sender.getChatboxOwner() === box.owner && chat(player) === undefined) sender.closeChatboxFor(box.owner);
      const there = up(box) || player.getDialogueManager().getOwner() === box.owner;
      if (there && !over(box)) return true;
      close(box);
      return sender.getChatboxOwner() === box.owner;
    });
  }

  // ---- The workbench's make menu ----

  /** Ends the make menu, and nothing that has come in its place. */
  function endMaking(menu) {
    const { player, creation } = menu;
    if (making.get(player) === menu) making.delete(player);
    if (makingUp(menu)) player.getPacketSender().closeCreationMenu();
    else if (player.getCreationMenu() === creation) player.setCreationMenu(null);
    idle(player);
  }

  /** A make menu of `items`; `choose(item, amount)` for a choice made with it still up and its player still there. */
  function openMaking(player, title, items, choose, options) {
    const menu = { ...asOpened(player), at: player.getLocation().clone() };
    const creation = menu.creation = new CreationMenu(title, items, { execute(itemId, amount) { endMaking(menu); choose(itemId, amount); } }, options);
    player.getPacketSender().sendCreationMenu(creation);
    making.set(player, menu);
    busy(player, () => makingUp(menu));
    everyTick(menu, () => {
      if (making.get(player) !== menu) return false;
      if (makingOver(menu)) endMaking(menu);
      return making.get(player) === menu;
    });
  }

  // ---- What comes over them ----

  /** "interface:opened": a window or a menu over a box or the make menu ends it, on the spot, and stays. */
  function windowOpened({ player, targetUid, type }) {
    if (!MODAL_TYPES.has(type) || (targetUid !== MAIN_MODAL && targetUid !== CHAT_MODAL)) return;
    const box = latest.get(player), menu = making.get(player);
    if (box && player.getDialogueManager().getOwner() === box.owner && over(box)) close(box);
    if (menu && makingOver(menu)) endMaking(menu);
  }

  /** "interface:closed": a box closed by something else, such as a click in the pack, is no longer busy. */
  function closed({ player }) {
    const box = latest.get(player);
    if (box && player.getPacketSender().isBusyModal() && !up(box)) idle(player);
  }

  /**
   * "player:input": an answer to a box or make menu that is over goes to nothing. It would otherwise carry on the chain left under
   * the box in its place, close the menu there, or make the item.
   */
  function answered(input) {
    const { player, packet } = input;
    if (packet?.type !== "dialogue_continue") return;
    const group = packet.widgetId >>> 16, sender = player.getPacketSender();
    const menu = making.get(player);
    if (menu && group === CREATION_MENU) {
      const mine = player.getCreationMenu() === menu.creation;
      if (mine && makingOver(menu)) input.handled = true;
      if (mine === false || input.handled) endMaking(menu);
      if (input.handled) return;
    }
    const box = latest.get(player);
    if (!box || !over(box)) return;
    const theirs = sender.getChatboxOwner() === box.owner && group === sender.getChatboxGroupId();
    if (theirs || player.getDialogueManager().getOwner() === box.owner) close(box);
    if (theirs) input.handled = true;
  }

  return {
    /** One box (a dialogue entry with index 0), then `then` on its Continue. */
    show: (player, dialogue, then) => open(player, (box) => new DialogueChainBuilder().add(dialogue)
      .add(new ActionDialogue(1, { execute: () => answer(box, then) }))),
    /** A menu; `choose` gets the choice, from 1. */
    menu: (player, title, options, choose) => open(player, (box) => new DialogueChainBuilder()
      .add(new OptionDialogue(0, { executeOption: (option) => answer(box, () => choose(Number(option))) }, ...options).setTitle(title))),
    make: openMaking,
    clear,
    idle,
    openWindow,
    /** A handler of a click on a loc or an NPC: the client is told busy a tick after what it opens. */
    fromClick: (handler) => (event) => {
      clicked = true;
      try { return handler(event); } finally { clicked = false; }
    },
    register() {
      api.onCustomEvent("interface:opened", windowOpened);
      api.onCustomEvent("interface:closed", closed);
      api.onCustomEvent("player:input", answered);
    },
  };
};
