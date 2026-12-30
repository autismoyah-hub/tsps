// What the cold-war-* tests share: a player at any stage, in the suit or not, and each of the quest's recorded talks from its
// first box, played with real packets, dialogue and plugins.
const assert = require("node:assert/strict");
const h = require("../quest-capture-harness.cjs");
require("./clean-hook-log.cjs");

h.key = "cold_war";
const SUIT = 10595, PENGUIN = 846;
const ZOO = [2595, 3266, 0], ICEBERG = [2666, 3985, 1], FARM = [3211, 3263, 0], BARDS = [2667, 10396, 0];

/** The world tick, with every region the quest plays in. */
async function setup() {
  h.tick = h.worldTick;
  await h.setup([[2660, 3989], [2706, 3735], [2595, 3266], [3205, 3265], [3189, 3274], [2660, 10397], [2645, 10424], [2675, 10418],
    [2656, 10423], [2650, 10384], [2643, 4033], [2635, 4055], [2630, 4013], [2650, 4040], [2655, 4070], [3222, 3218]], { definitions: true });
}

function actor(t, { stage, tile, suit = false, carry = [], attributes = {}, done = ["between_a_rock", "enlightened_journey"] }) {
  const f = h.actor(t, { stage, at: tile, done, attributes: { "cold-war:save-version": 2, "cold-war:greeting": "4,1,6", "cold-war:kgp": 1, ...attributes } });
  for (const [key, value] of Object.entries(attributes)) f.player.setAttribute(key, value);
  for (const [id, amount] of carry) f.player.getInventory().adds(id, amount);
  const skills = f.player.getSkillManager();
  for (const skill of [h.core.Skill.HUNTER, h.core.Skill.AGILITY, h.core.Skill.CRAFTING, h.core.Skill.CONSTRUCTION, h.core.Skill.THIEVING]) {
    skills.setMaxLevels(skill, 50);
    skills.setCurrentLevel(skill, 50, false);
  }
  f.player.getInventory().adds(995, 1);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  h.PM.emitCustomEvent("gravestones:met-death", { player: f.player });
  h.ticks(f, 2);
  if (suit) f.dress = tile;
  return f;
}
/** Into the suit with Larry beside the player, wherever they are. */
async function dress(f) {
  if (!f.player.getInventory().getAmount(SUIT)) f.player.getInventory().adds(SUIT, 1);
  const { player } = f, [x, y, z] = f.dress, id = z === 0 && y < 5000 && x > 3000 ? 1980 : z === 0 && y < 5000 ? 827 : 829;
  const larry = h.spawn(f, id, [x, y - 1, z]);
  await h.talk(f, larry, 3);
  for (let i = 0; i < 30 && player.getNpcTransformationId() !== PENGUIN; i++) h.shown(f) ? await h.continueLine(f) : h.tick(f);
  assert.equal(player.getNpcTransformationId(), PENGUIN);
}
const EMOTES = [4, 1, 6];
/** Plays a talk to its end: every Continue, `picks` for its menus and the greeting on the emote tab when it is asked for. */
async function play(f, start, picks = []) {
  const queue = [...picks], moves = [...EMOTES];
  await start(f);
  for (let i = 0, idle = 0; i < 400 && idle < 16; i++) {
    const line = h.shown(f);
    idle = line ? 0 : idle + 1;
    if (line?.who === "menu") {
      if (!queue.length) break;
      await h.choose(f, queue.shift());
    } else if (line) await h.continueLine(f);
    else if (f.player.getPacketSender().getVarbit(3308) === 1) {
      const child = moves.shift();
      await h.dispatch(f, { type: "widget_action", widgetId: (223 << 16) | child, groupId: 223, childId: child, buttonNum: 1, opId: 1, slot: -1 });
    } else h.tick(f);
  }
}
const npc = (id, [x, y, z], clickType = 1) => (f) => h.talk(f, h.spawn(f, id, [x + 1, y, z]), clickType);
const LAP = { "cold-war:penguin-lap-state": 3 };

const PLAYED = {
  "the start": { stage: 0, tile: ZOO, start: npc(827, ZOO), picks: ["Yes."] },
  "off to the iceberg": { stage: 5, tile: ZOO, carry: [[8778, 10], [1539, 10], [2347, 1]], start: npc(827, ZOO), picks: ["Yes, I have all the materials.", "No"] },
  "the observation": { stage: 10, tile: ICEBERG, attributes: { "cold-war:hide": 2 }, start: npc(829, ICEBERG) },
  "the plan": { stage: 15, tile: ICEBERG, start: npc(829, ICEBERG), picks: ["That's crazy!"] },
  "the book": { stage: 20, tile: [2706, 3734, 0], start: npc(828, [2706, 3734, 0]) },
  "the suit shown": { stage: 25, tile: ZOO, carry: [[SUIT, 1]], start: npc(827, ZOO), picks: ["Yes, I have it.", "Yes"] },
  "the destroyed hide": { stage: 30, tile: ICEBERG, start: npc(829, ICEBERG), picks: ["It looks like a warning message to keep us away."] },
  "the zoo greeting": { stage: 35, tile: ZOO, suit: true, start: npc(845, ZOO) },
  "Larry's warning": { stage: 45, tile: ZOO, suit: true, start: npc(827, ZOO) },
  "the zoo's report": { stage: 45, tile: ZOO, start: npc(827, ZOO) },
  "the sheep greeting": { stage: 45, tile: FARM, suit: true, start: npc(731, FARM, 3) },
  "the phrase": { stage: 50, tile: ZOO, suit: true, carry: [[341, 1]], start: npc(845, ZOO),
    picks: ["The penguins in Lumbridge refuse to talk to me.", "I must have left the outpost before they gave out the phrase.", "Sure!"] },
  "the walrus": { stage: 55, tile: FARM, suit: true, start: npc(731, FARM, 3) },
  "Fred": { stage: 60, tile: [3189, 3274, 0], start: npc(732, [3189, 3274, 0]), picks: ["I need to talk to you about penguins.", "Bully Fred"] },
  "the sheep's report": { stage: 65, tile: FARM, suit: true, start: npc(731, FARM, 3), picks: ["The Farmer is harmless."] },
  "the outpost found": { stage: 70, tile: FARM, attributes: { "cold-war:farmer": 1 }, start: npc(1980, FARM), picks: ["No"] },
  "the entrance guard": { stage: 70, tile: ICEBERG, suit: true, start: npc(841, ICEBERG) },
  "Noodle": { stage: 75, tile: ICEBERG, suit: true, start: npc(844, ICEBERG) },
  "Noodle's trade": { stage: 80, tile: ICEBERG, suit: true, carry: [[1939, 1], [314, 5]], start: npc(844, ICEBERG), picks: ["Yeah, I got it."] },
  "the way in": { stage: 85, tile: ICEBERG, suit: true, carry: [[10600, 1]], start: npc(841, ICEBERG) },
  "the debriefing": { stage: 90, tile: ICEBERG, suit: true, move: [2650, 10384, 0], carry: [[10597, 1], [10598, 1], [10599, 1]], start: npc(841, [2650, 10384, 0]) },
  "the instructor": { stage: 100, tile: ICEBERG, suit: true, move: [2652, 4037, 1], attributes: LAP, start: npc(847, [2652, 4037, 1]) },
  "the army": { stage: 105, tile: ICEBERG, start: npc(829, ICEBERG) },
  "the booth guard": { stage: 110, tile: ICEBERG, suit: true, move: [2655, 10406, 0], start: npc(1983, [2655, 10406, 0]) },
  "the bards' errand, of Pong": { stage: 110, tile: ICEBERG, suit: true, move: BARDS, start: npc(840, BARDS) },
  "the bards' errand, of Ping": { stage: 110, tile: ICEBERG, suit: true, move: BARDS, start: npc(839, BARDS) },
  "the song, of Ping": { stage: 115, tile: ICEBERG, suit: true, move: BARDS, carry: [[10592, 1], [10593, 1]], start: npc(839, BARDS), picks: ["Yes."] },
  "Pescaling Pax": { stage: 120, tile: ICEBERG, suit: true, move: [2671, 10418, 0], attributes: { "cold-war:kgp": 2 }, start: (f) => f.player.moveTo(new h.core.Location(2673, 10418, 0)) },
  "the end": { stage: 130, tile: ICEBERG, start: npc(829, ICEBERG) },
};
/** The player the talk is had by, dressed and in place. */
async function ready(t, how) {
  const f = actor(t, how);
  if (how.suit) await dress(f);
  if (how.move) {
    f.player.moveTo(new h.core.Location(...how.move));
    h.ticks(f, 2);
  }
  return f;
}

const MAIN_MODAL = (161 << 16) | 16;
/** Windows another feature opens over a chat, by its own calls, and whether it is still up. */
const WINDOWS = {
  "the bank": [(f) => f.player.getBank(0).open(), (f) => f.player.getInterfaceId() === 12],
  "a main modal": [(f) => f.player.getPacketSender().sendSubInterface(MAIN_MODAL, 259, 0), (f) => f.player.getPacketSender().getSubInterfaceAt(MAIN_MODAL)?.groupId === 259],
  "a creation menu": [(f) => f.player.getPacketSender().sendCreationMenu(new h.core.CreationMenu("How many?", [1205], { execute() {} })),
    (f) => f.player.getCreationMenu() !== null && f.player.getPacketSender().isSubInterfaceOpen(270)],
  "an amount prompt": [(f) => { f.player.setEnteredAmountAction({ execute() {} }); f.player.getPacketSender().sendEnterAmountPrompt("How many?"); },
    (f) => f.player.getEnteredAmountAction() !== null],
  "a name prompt": [(f) => { f.player.setEnteredSyntaxAction({ execute() {} }); f.player.getPacketSender().sendEnterInputPrompt("What name?"); },
    (f) => f.player.getEnteredSyntaxAction() !== null],
};
function force(f) {
  const { ForceMovement, ForceMovementTask, Location, TaskManager } = h.core;
  TaskManager.submit(new ForceMovementTask(f.player, 3, new ForceMovement(f.player.getLocation().clone(), new Location(0, -1, 0), 0, 60, 2, -1)));
}

/** The real server stop with its shutdown hooks, called off because its saves fail. */
async function stopCalledOff() {
  const { Server } = require("../../dist/Server");
  const { GameConstants } = require("../../dist/game/GameConstants");
  const saves = GameConstants.PLAYER_PERSISTENCE, { refusedAtShutdown } = saves, { error } = console;
  let refused = 0;
  saves.refusedAtShutdown = () => { refused++; return Promise.reject(new Error("write failed")); };
  // Only the failure made here is kept from the hook log.
  console.error = (...args) => { if (!String(args[0]).startsWith("[shutdown] Persistence failed")) error(...args); };
  try {
    await Server.gracefulShutdown("test");
  } finally {
    saves.refusedAtShutdown = refusedAtShutdown;
    console.error = error;
  }
  assert.deepEqual([refused, Server.isShuttingDown()], [1, false], "stopped and called off");
}

module.exports = { stopCalledOff, h, WINDOWS, force, SUIT, PENGUIN, ZOO, ICEBERG, FARM, BARDS, setup, actor, dress, ready, play, npc, PLAYED };
