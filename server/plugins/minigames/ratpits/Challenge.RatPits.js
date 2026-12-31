/**
 * Rat Pits challenge requests and the catspeak tactic dialogue.
 *
 * Source: Wiki "Rat Pits" rules and Transcript:Book (Ratpits) / Transcript:Kitten. The
 * challenger right-clicks another player and chooses Challenge; both players must be in
 * the same pit, meet the Ratcatchers stage, be non-Ironman, follow the pit's cat type and
 * carry at least 100 coins. Before bidding, each player who understands cats picks one of
 * the four tactics in the transcript dialogue. The challenge accept/decline prompt and
 * notices are implementation wording (no capture exists for this flow).
 */
const Common = require("./Common.RatPits");

const INVITE_TICKS = 100; // one minute; no capture fixes the retail timeout
const invites = new Map(); // challenger -> { challenger, target, pit, strategy, cat, expiresAt, task }
const preparing = new Map(); // player -> dialogue owner token
const busyChecks = [];
const acceptedListeners = [];

let api;
let core;

function now() {
  return core?.World?.getProcessCycle?.() ?? 0;
}

function stopInviteTask(invite) {
  if (!invite?.task) return;
  try { invite.task.stop?.(); } catch { /* already stopped */ }
  invite.task = null;
}


function closePrompt(invite) {
  const sender = invite.target.getPacketSender();
  if (sender.getChatboxOwner() !== invite) return;
  core.MultiChatboxPrompt.forget(invite.target);
  sender.closeChatboxFor(invite, invite.mount);
}

function closeTactic(player) {
  const token = preparing.get(player);
  if (!token) return;
  preparing.delete(player);
  const sender = player.getPacketSender();
  sender.closeChatboxFor(token);
  if (player.getDialogueManager().getOwner() === token) player.getDialogueManager().reset();
}

function cancelAll() {
  for (const player of preparing.keys()) closeTactic(player);
  for (const invite of invites.values()) removeInvite(invite);
}

function input(event) {
  const { player, clickedMount } = event;
  if (Common.retiredLine(player, clickedMount)) event.handled = true;
  const token = preparing.get(player);
  if (!token) return;
  if (player.getDialogueManager().getOwner() !== token ||
      player.getPacketSender().getChatboxOwner() !== token || !token.valid()) closeTactic(player);
}

function expireInvite(invite) {
  if (!invite || invites.get(invite.challenger) !== invite) return false;
  stopInviteTask(invite);
  invites.delete(invite.challenger);
  closePrompt(invite);
  closeTactic(invite.target);
  for (const player of [invite.challenger, invite.target]) {
    if (player?.isRegistered?.()) player.sendMessage(Common.MESSAGES.challengeExpired);
  }
  return true;
}

function pruneInvites() {
  const cycle = now();
  for (const invite of [...invites.values()]) {
    if (invite.expiresAt > cycle) continue;
    expireInvite(invite);
  }
}

function scheduleInviteExpiry(invite) {
  stopInviteTask(invite);
  const task = new (class extends core.Task {
    constructor() {
      super(INVITE_TICKS, invite, false);
    }
    execute() {
      this.stop();
      expireInvite(invite);
    }
  })();
  invite.task = task;
  core.TaskManager.submit(task);
}

function pendingFor(player) {
  pruneInvites();
  const outgoing = invites.get(player) ?? null;
  if (outgoing) return outgoing;
  for (const invite of invites.values()) if (invite.target === player) return invite;
  return null;
}

function isBusy(player, ignoreInvite = null) {
  if (!player) return true;
  const token = preparing.get(player);
  if (token) {
    if (player.getDialogueManager?.().getOwner?.() === token) return true;
    preparing.delete(player);
  }
  const pending = pendingFor(player);
  if (pending && pending !== ignoreInvite) return true;
  if (player.getHitpoints?.() <= 0 || player.isRegistered?.() === false) return true;
  for (const check of busyChecks) if (check(player)) return true;
  return false;
}

/**
 * Adds a session-busy check (Match/Betting in later sections). Returns an unsubscribe.
 */
function addBusyCheck(fn) {
  if (typeof fn !== "function") return () => {};
  busyChecks.push(fn);
  return () => {
    const index = busyChecks.indexOf(fn);
    if (index >= 0) busyChecks.splice(index, 1);
  };
}

/** Adds a listener for a completed two-player challenge: { pit, players, strategies, cats }. */
function onAccepted(fn) {
  if (typeof fn !== "function") return () => {};
  const entry = { fn };
  acceptedListeners.push(entry);
  return () => {
    const index = acceptedListeners.indexOf(entry);
    if (index >= 0) acceptedListeners.splice(index, 1);
  };
}

function notifyAccepted(session) {
  let handled = false;
  for (const listener of [...acceptedListeners]) {
    if (listener.fn(session) === true) handled = true;
  }
  if (!handled) {
    for (const player of session?.players ?? []) {
      if (player?.isRegistered?.()) player.sendMessage(Common.MESSAGES.challengeUnavailable);
    }
  }
}

function catName(player) {
  const cat = Common.followerCat(player);
  const npc = cat?.npc;
  if (npc?.getDefinition?.()?.getName?.()) return npc.getDefinition().getName();
  return undefined;
}

/**
 * Transcript:Kitten Rat Pits section: player question, cat's question, then the four
 * options, followed by the player's confirmation line and the end of the dialogue.
 * The chain carries an owner token so a closed/replaced dialogue never leaves the
 * player (or the accepting target) marked busy.
 */
function askTactic(player, pit, cat, onChosen) {
  if (!Common.understandsCats(player)) {
    onChosen(Common.STRATEGIES.none);
    return;
  }
  const { DialogueChainBuilder, PlayerDialogue, NpcDialogue, OptionDialogue, ActionDialogue } = core;
  const unchanged = Common.checkpoint(player);
  const token = { valid: () => unchanged() && player.getInterfaceId() < 0 &&
    !player.getPacketSender().getSubInterfaceAt(Common.MAIN) };
  const finish = (picked) => {
    if (preparing.get(player) !== token || !token.valid()) return closeTactic(player);
    closeTactic(player);
    onChosen(picked);
  };
  const chain = new DialogueChainBuilder();
  chain.add(Common.line(new PlayerDialogue(0, Common.MESSAGES.strategyPlayer)));
  const catNpcId = cat?.npc?.getId?.();
  if (Number.isInteger(catNpcId)) {
    chain.add(Common.line(new NpcDialogue(1, catNpcId, Common.MESSAGES.strategyCat, catName(player))));
  }
  chain.add(new OptionDialogue(2, {
    executeOption(option) {
      if (preparing.get(player) !== token || !token.valid()) return closeTactic(player);
      const picked = Common.STRATEGY_OPTIONS[Number(option) - 1];
      if (!picked) {
        finish(null);
        return;
      }
      const confirmation = new DialogueChainBuilder();
      confirmation.add(Common.line(new PlayerDialogue(0, picked.option)));
      confirmation.add(new ActionDialogue(1, {
        execute() {
          finish(picked);
        },
      }));
      player.getDialogueManager().startDialogues(confirmation, token);
    },
  }, ...Common.STRATEGY_OPTIONS.map((strategy) => strategy.option)).setTitle(Common.MESSAGES.strategyTitle));
  preparing.set(player, token);
  player.getDialogueManager().startDialogues(chain, token);
}

function removeInvite(invite, message) {
  if (!invite || invites.get(invite.challenger) !== invite) return false;
  stopInviteTask(invite);
  invites.delete(invite.challenger);
  closePrompt(invite);
  if (message) {
    if (invite.challenger?.isRegistered?.()) invite.challenger.sendMessage(message);
  }
  return true;
}

function cancelFor(player, message = Common.MESSAGES.challengeCancelled) {
  if (!player) return;
  closeTactic(player);
  let changed = false;
  for (const invite of [...invites.values()]) {
    if (invite.challenger !== player && invite.target !== player) continue;
    const other = invite.challenger === player ? invite.target : invite.challenger;
    stopInviteTask(invite);
    invites.delete(invite.challenger);
    closePrompt(invite);
    closeTactic(invite.target);
    if (message && other?.isRegistered?.()) other.sendMessage(message);
    changed = true;
  }
  return changed;
}

/** Whether someone is there to answer the challenge ("player:can-answer"). */
function canAnswer(player) {
  const query = { player, canAnswer: true };
  api.emitCustomEvent("player:can-answer", query);
  return query.canAnswer;
}

function validatePair(player, target, ignoreInvite = null) {
  const pit = Common.playerPit(player);
  if (!pit || Common.playerPit(target) !== pit) return { ok: false, message: Common.MESSAGES.samePitOnly };
  // A world mode may shut the matches (Deadman): neither side may be closed, whoever challenged and whoever answers.
  const shut = Common.closedLine(player);
  if (shut) return { ok: false, message: shut };
  if (Common.closedLine(target)) return { ok: false, message: Common.MESSAGES.opponentUnavailable };
  if (player === target) return { ok: false, message: Common.MESSAGES.opponentUnavailable };
  if (![player, target].every(Common.available)) return { ok: false, message: Common.MESSAGES.opponentUnavailable };
  if (!canAnswer(target)) return { ok: false, message: Common.MESSAGES.opponentUnavailable };
  if (isBusy(player, ignoreInvite)) return { ok: false, message: Common.MESSAGES.opponentUnavailable };
  if (isBusy(target, ignoreInvite)) return { ok: false, message: Common.MESSAGES.opponentUnavailable };
  const own = Common.playerEligibility(player, pit);
  if (!own.ok) return own;
  const other = Common.playerEligibility(target, pit);
  if (!other.ok) return { ok: false, message: Common.MESSAGES.opponentUnavailable };
  return { ok: true, pit, ownCat: own.cat, otherCat: other.cat };
}

function challenge(player, target) {
  if (!player || !target) return false;
  pruneInvites();
  if (!Common.playerPit(player)) return false;
  // Challenge back on an incoming request accepts it (a player who dismissed the prompt
  // can still use the right-click option).
  const incoming = invites.get(target);
  if (incoming && incoming.target === player) {
    return acceptInvite(incoming);
  }

  const pair = validatePair(player, target);
  if (!pair.ok) {
    player.sendMessage(pair.message);
    return false;
  }
  if (![player, target].every(Common.freeWindow)) return false;
  const checks = [player, target].map(Common.checkpoint);
  const valid = () => checks.every(check => check()) && Common.playerPit(player) === pair.pit &&
    Common.playerPit(target) === pair.pit && Common.followerCat(player)?.npc === pair.ownCat.npc &&
    Common.followerCat(target)?.npc === pair.otherCat.npc;
  askTactic(player, pair.pit, pair.ownCat, (strategy) => {
    if (!strategy) {
      player.sendMessage(Common.MESSAGES.challengeCancelled);
      return;
    }
    if (!valid() || ![player, target].every(Common.freeWindow)) return;
    const current = validatePair(player, target);
    if (!current.ok) {
      player.sendMessage(current.message);
      return;
    }
    const invite = {
      valid,
      challenger: player,
      target,
      pit: current.pit,
      strategy,
      cat: current.ownCat,
      expiresAt: now() + INVITE_TICKS,
    };
    invites.set(player, invite);
    scheduleInviteExpiry(invite);
    player.sendMessage(Common.MESSAGES.challenged(Common.displayName(target)));
    target.sendMessage(Common.MESSAGES.challengedYou(Common.displayName(player)));
    showInvite(invite);
  });
  return true;
}

function showInvite(invite) {
  const { challenger: player, target, valid } = invite;
  const sender = target.getPacketSender();
  const opened = sender.withChatboxOwner(invite, () => core.MultiChatboxPrompt.showPrompt(
    "RatPits", target, Common.MESSAGES.challengePrompt, [
      Common.MESSAGES.accept, () => acceptInvite(invite),
      Common.MESSAGES.decline, () => {
        if (removeInvite(invite)) player.sendMessage(Common.MESSAGES.declined(Common.displayName(target)));
      },
    ], () => {
      if (invites.get(player) === invite && valid() && Common.freeWindow(player) &&
          target.getInterfaceId() < 0 && !sender.getSubInterfaceAt(Common.MAIN)) return true;
      removeInvite(invite);
      return false;
    }
  ));
  invite.mount = sender.getSubInterfaceAt(Common.CHAT);
  if (opened === false) {
    removeInvite(invite);
    player.sendMessage(Common.MESSAGES.opponentUnavailable);
  }
}

function redraw({ player }) {
  if (!invites.size) return;
  const invite = pendingFor(player);
  if (invite?.target !== player || player.getPacketSender().getChatboxOwner() !== invite) return;
  if (invite.valid() && player.getInterfaceId() < 0 && core.MultiChatboxPrompt.getPending(player)) showInvite(invite);
  else removeInvite(invite);
}

function acceptInvite(invite) {
  pruneInvites();
  if (!invite || invites.get(invite.challenger) !== invite) return false;
  const { challenger, target } = invite;
  const pair = validatePair(challenger, target, invite);
  if (!pair.ok) {
    removeInvite(invite);
    challenger.sendMessage(pair.message);
    target.sendMessage(pair.message);
    return false;
  }
  closePrompt(invite);
  if (!invite.valid() || ![challenger, target].every(Common.freeWindow)) {
    removeInvite(invite);
    return false;
  }
  askTactic(target, pair.pit, pair.otherCat, (strategy) => {
    const current = validatePair(challenger, target, invite);
    if (!strategy) {
      removeInvite(invite);
      challenger.sendMessage(Common.MESSAGES.challengeCancelled);
      return;
    }
    if (!current.ok || !invite.valid() || ![challenger, target].every(Common.freeWindow) || invites.get(challenger) !== invite) {
      removeInvite(invite);
      challenger.sendMessage(current.message ?? Common.MESSAGES.challengeCancelled);
      target.sendMessage(current.message ?? Common.MESSAGES.challengeCancelled);
      return;
    }
    stopInviteTask(invite);
    invites.delete(challenger);
    notifyAccepted({
      pit: current.pit,
      players: [challenger, target],
      strategies: new Map([[challenger, invite.strategy], [target, strategy]]),
      cats: new Map([[challenger, current.ownCat], [target, current.otherCat]]),
    });
  });
  return true;
}

function left(player, logout) {
  cancelFor(player);
}

function attach(pluginApi) {
  api = pluginApi;
  core = api.core;
  api.onCustomEvent("player:input", input);
  api.onCustomEvent("gameframe:ready", redraw);
}

module.exports = {
  INVITE_TICKS,
  attach,
  challenge,
  acceptInvite,
  cancelFor,
  cancelAll,
  left,
  pruneInvites,
  addBusyCheck,
  onAccepted,
  isBusy,
  pendingFor,
  _test: {
    invites,
    acceptedListeners,
    askTactic,
    notifyAccepted,
    validatePair,
  },
};
