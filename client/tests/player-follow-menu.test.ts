import assert from "node:assert/strict";
import { ClientState } from "../game/ClientState";
import { handleInboundWorld } from "../network/serverConnection/handlers/inboundWorld";
import { buildPlayerActionEntries } from "../render/render/interact/playerMenu";

// The player right-click menu always offers Follow in OPPLAYER3 and it sits below
// Walk here (the server sends Follow without priority, like live OSRS).
const calls: Array<[string, number]> = [];
const actions = {
    option: (serverId: number, slot: number) => calls.push([`option${slot}`, serverId]),
    follow: (serverId: number) => calls.push(["follow", serverId]),
    trade: (serverId: number) => calls.push(["trade", serverId]),
    attack: (serverId: number) => calls.push(["attack", serverId]),
};
const entries = buildPlayerActionEntries({
    sid: 42,
    playerLabel: "Bob",
    targetCombatLevel: 3,
    localCombatLevel: 3,
    targetTeam: 0,
    localTeam: 0,
    targetIsClanMember: false,
    canAttackPlayers: false,
    localX: 10,
    localY: 12,
    actions,
});
const follow = entries.find((entry) => entry.option === "Follow");
const trade = entries.find((entry) => entry.option === "Trade with");
assert.ok(follow, "players must have a Follow option");
assert.ok(trade, "players keep Trade with");
assert.equal(follow.actionIndex, 2, "Follow is OPPLAYER3");
assert.equal(follow.deprioritized, true, "Follow stays below Walk here");
assert.equal(trade.actionIndex, 1, "Trade with is OPPLAYER2");
assert.equal(follow.onClick !== undefined, true);

follow.onClick?.();
assert.deepEqual(calls, [["follow", 42]], "clicking Follow starts the client follow state");

// All Settings "Player Trade options" off: no Trade with; Follow stays.
const withoutTrade = buildPlayerActionEntries({
    sid: 42, playerLabel: "Bob", targetCombatLevel: 3, localCombatLevel: 3,
    targetTeam: 0, localTeam: 0, targetIsClanMember: false, canAttackPlayers: false,
    showTradeOption: false, localX: 10, localY: 12, actions,
});
assert.equal(withoutTrade.some((entry) => entry.option === "Trade with"), false, "Trade with is hidden by the setting");
assert.ok(withoutTrade.some((entry) => entry.option === "Follow"));

// A server-sent Follow option keeps its own priority and opcode.
const previous = new Map(ClientState.playerOptions);
try {
    ClientState.playerOptions.set(3, { option: "Follow", priority: true, opcode: 46 });
    const sent = buildPlayerActionEntries({
        sid: 7, playerLabel: "Alice", targetCombatLevel: 3, localCombatLevel: 3,
        targetTeam: 0, localTeam: 0, targetIsClanMember: false, canAttackPlayers: false,
        localX: 1, localY: 1, actions,
    }).find((entry) => entry.option === "Follow");
    assert.ok(sent);
    assert.equal(sent.actionIndex, 2);
    assert.equal(sent.opcode, 46, "the server's opcode is carried through");
    assert.equal(sent.deprioritized, false, "a prioritised server option stays prioritised");
} finally {
    ClientState.playerOptions.clear();
    for (const [slot, option] of previous) ClientState.playerOptions.set(slot, option);
}

// The Emir's Arena's menu, as the server sends it: 1 Challenge, 2 empty, 4 Trade with or Load-outs.
const arena = (showTradeOption?: boolean) => buildPlayerActionEntries({
    sid: 7, playerLabel: "Alice", targetCombatLevel: 3, localCombatLevel: 3,
    targetTeam: 0, localTeam: 0, targetIsClanMember: false, canAttackPlayers: false,
    showTradeOption, localX: 1, localY: 1, actions,
});
const send = (slot: number, option: string) => handleInboundWorld({ type: "player_option", payload: { slot, option, priority: false } });
const shown = (showTradeOption?: boolean) => arena(showTradeOption).map((entry) => `${entry.actionIndex! + 1} ${entry.option}`).reverse();
try {
    send(1, "Challenge"); send(2, ""); send(4, "Trade with");
    assert.deepEqual(shown(), ["1 Challenge", "3 Follow", "4 Trade with"]);
    assert.deepEqual(shown(false), ["1 Challenge", "3 Follow"], "the setting hides Trade with in slot 4 too");
    calls.length = 0;
    arena().find((entry) => entry.option === "Trade with")!.onClick?.();
    assert.deepEqual(calls, [["trade", 7]], "the same click as Trade with in slot 2");
    send(4, "Load-outs");
    assert.deepEqual(shown(false), ["1 Challenge", "3 Follow", "4 Load-outs"]);
    send(1, ""); send(2, "Trade with"); send(4, "");
    assert.deepEqual(shown(), ["3 Follow", "2 Trade with"]);
    assert.deepEqual(shown(false), ["3 Follow"]);
    send(2, "");
    ClientState.reset();
    assert.deepEqual(shown(), ["3 Follow", "2 Trade with"], "a new login starts with the client's own Trade with");
} finally {
    ClientState.playerOptions.clear();
    for (const [slot, option] of previous) ClientState.playerOptions.set(slot, option);
}

console.log("player follow menu test passed");
