"use strict";

const { taken, onTheWay, aboard } = require("../../world/Landing");
const CHAT_MODAL = (162 << 16) | 568;
const CREATION_MENU = 270;
const BOX = { DOUBLE: 11, ITEM: 193, PLAYER: 217, MENU: 219, STATEMENT: 229, NPC: 231 };
const MODAL_TYPES = new Set([0, 3]);

/** The quest can carry a talk home. All other departures end it, even if nobody presses Continue. */
module.exports = function createTalks(api, page) {
  const { Task, TaskManager, ActionDialogue, DialogueChainBuilder, MultiChatboxPrompt } = api.core;
  const active = new WeakMap(), owners = new WeakSet();
  const displaced = new WeakMap();
  const settled = (player) => player.isRegistered?.() !== false && !taken(player) && player.getForceMovement?.() == null;
  const here = (player) => {
    const sameTile = aboard(player), sameTrip = onTheWay(player);
    return () => settled(player) && sameTrip() && sameTile();
  };

  function covered(player) {
    const sender = player.getPacketSender();
    return player.getInterfaceId?.() > 0 || sender.hasInputPrompt() || player.getCreationMenu?.() != null
      || sender.getOpenSubInterfaces().some(({ groupId, type }) => groupId !== sender.getChatboxGroupId() && MODAL_TYPES.has(type));
  }

  const busy = (player) => !settled(player) || player.getPacketSender().getChatboxGroupId() >= 0 || covered(player);
  const replaced = (sender) => sender.getSubInterfaceAt(CHAT_MODAL)?.groupId === CREATION_MENU;
  function over(player, talk) {
    const sender = player.getPacketSender();
    return talk.ended || !talk.here() || covered(player)
      || (sender.getChatboxGroupId() >= 0 && sender.getChatboxOwner() !== talk.owner);
  }

  function end(player, talk) {
    if (!talk || talk.ended) return;
    talk.ended = true;
    if (active.get(player) === talk) active.delete(player);
    const sender = player.getPacketSender(), manager = player.getDialogueManager();
    // A Continue already in flight can have exactly the replacement's widget id.
    // Keep that one reply out of the new box through the next input turn.
    if (talk.group >= 0 && sender.getChatboxOwner() !== talk.owner && sender.getChatboxGroupId() === talk.group) {
      displaced.set(player, { group: talk.group, cycle: api.core.World.getProcessCycle() });
    }
    if (sender.getChatboxOwner() === talk.owner && replaced(sender)) {
      // Skillmulti took the mount without clearing the old box. Drop the pending choice
      // while a chain is active, as Witch's House does. Closing the mount would take both.
      const drop = { execute() { MultiChatboxPrompt.getPending(player); manager.reset(); } };
      manager.startDialogues(new DialogueChainBuilder().add(new ActionDialogue(0, drop)), talk.owner);
    } else talk.cancel();
  }

  function play(player, npcId, variant, select, npc = null) {
    const talk = { here: here(player) };
    const request = { player, npcId, npc, variant: { page, variant }, exact: true, select, handled: false };
    displaced.delete(player);
    active.set(player, talk);
    api.emitCustomEvent("npc-dialogue:start", request);
    if (!request.handled || !request.cancel) {
      active.delete(player);
      return request.handled;
    }
    const sender = player.getPacketSender(), manager = player.getDialogueManager();
    talk.cancel = request.cancel;
    talk.owner = manager.getOwner() ?? sender.getChatboxOwner();
    if (!talk.owner) {
      active.delete(player);
      return true;
    }
    owners.add(talk.owner);
    talk.group = sender.getChatboxGroupId();
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, talk, false); }
      execute() {
        if (!over(player, talk) && (manager.getOwner() === talk.owner || sender.getChatboxOwner() === talk.owner)) {
          talk.group = sender.getChatboxGroupId();
          return;
        }
        end(player, talk);
        this.stop();
      }
    })());
    return true;
  }

  function windowOpened({ player }) {
    const talk = active.get(player);
    if (talk?.owner && over(player, talk)) end(player, talk);
  }

  // Before MultiChatboxPrompt can clear the window or dispatch a choice.
  function answered(input) {
    const { player, packet } = input;
    if (packet?.type !== "dialogue_continue") return;
    const sender = player.getPacketSender(), talk = active.get(player);
    const matches = packet.widgetId >>> 16 === sender.getChatboxGroupId();
    if (matches && owners.has(sender.getChatboxOwner()) && replaced(sender)) input.handled = true;
    if (talk?.owner && over(player, talk)) {
      if (matches && sender.getChatboxOwner() === talk.owner) input.handled = true;
      end(player, talk);
    }
    const old = displaced.get(player);
    if (!old) return;
    displaced.delete(player);
    if (matches && old.group === packet.widgetId >>> 16 && api.core.World.getProcessCycle() <= old.cycle + 1) input.handled = true;
  }

  function endsAt(event) {
    const talk = active.get(event.player);
    if (!talk?.owner || !over(event.player, talk)) return false;
    event.handled = event.end = true;
    end(event.player, talk);
    return true;
  }

  function hold(event) {
    if (event.playing?.page !== page || event.end || event.skip) return;
    const { player } = event, talk = active.get(player);
    if (!talk) return;
    const checked = (run) => () => over(player, talk) ? end(player, talk) : run?.();
    if (event.kind === "message") {
      talk.group = event.box?.items?.length === 2 ? BOX.DOUBLE : event.box?.items ? BOX.ITEM : BOX.STATEMENT;
    } else {
      talk.group = event.step?.player ? BOX.PLAYER : BOX.NPC;
      event.before = checked(event.before);
    }
    event.after = checked(event.after);
  }

  function check(event) {
    if (event.playing?.page !== page || endsAt(event)) return;
    const talk = active.get(event.player);
    if (talk) talk.group = BOX.MENU;
  }

  function carried({ player }) {
    const talk = active.get(player);
    if (talk) talk.here = here(player);
  }

  function cancel(player, owner) {
    const talk = active.get(player);
    if (talk?.owner === owner) end(player, talk);
  }

  return { play, carried, cancel, settled, busy, covered, here, endsAt, hold, check, windowOpened, answered };
};
