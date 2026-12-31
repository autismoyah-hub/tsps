"use strict";

const { gone } = require("../../world/ScopedTalks");

// Rules: Wiki Golem crafting, Golem (sunstone), Sunstone core (13 November 2026).
// Native station/rubble variables and sequences: pinned revision 242 gamevals.
const STATE_ATTRIBUTE = "golem-crafting:stations";
const COUNT_ATTRIBUTE = "golem-crafting:completed";
const SIDES = ["north", "east", "south", "west"];
const LEVEL = 60;
const STROKES = 5;
const STROKE_TICKS = 4;
const REPEATED_INPUT_TICKS = 3;
const BASE_XP = 1560;
const ACTIVE_TICKS = 30;
const FURS = [
  ["MOONLIGHT_ANTELOPE_FUR", 1200], ["SUNLIGHT_ANTELOPE_FUR", 1180],
  ["DASHING_KEBBIT_FUR", 1160], ["KYATT_FUR", 1140], ["DARK_KEBBIT_FUR", 1140],
  ["FOX_FUR", 1120], ["SPOTTED_KEBBIT_FUR", 1100], ["GRAAHK_FUR", 1080],
  ["LARUPIA_FUR", 1060], ["FELDIP_WEASEL_FUR", 1030], ["COMMON_KEBBIT_FUR", 1000],
  ["DESERT_DEVIL_FUR", 960], ["POLAR_KEBBIT_FUR", 920], ["WYRMSCRAIG_GOAT_FUR", 880],
];
/** The side a golem looks to, by how its plinth is turned. */
const FRONT = [2, 3, 0, 1];
const STATIONS = [[2596, 2257], [2595, 2253]];
let api, core;
const works = new WeakMap();
const clocks = new WeakMap();
const active = new WeakMap();
const interacting = new WeakSet();
const BUSY = 12393;

function required(id, name) {
  if (!Number.isInteger(id) || id < 0) throw new Error(`Golem crafting: missing cache ${name}`);
  return id;
}
function bit(name) { return required(core.CacheDefinitions.getVarbitId(name), name); }
function loc(name) { return required(core.CacheDefinitions.getLocId(name), name); }
function seq(name) { return required(core.CacheDefinitions.getSeqId(name), name); }
function item(name) { return required(core.ItemIdentifiers[name], name); }
function state(player, station) {
  let all = player.getAttribute(STATE_ATTRIBUTE);
  if (!all) { all = {}; player.setAttribute(STATE_ATTRIBUTE, all); }
  return all[station] ??= { started: false, progress: [0, 0, 0, 0] };
}
function stage(s) { return s.started ? 1 + s.progress.filter(n => n === STROKES).length : 0; }
function stationOf(object) {
  const id = object.getId();
  const p = object.getLocation();
  if (p.getZ() !== 0) return null;
  for (const n of [1, 2]) if (id === loc(`golem_station_${n}`)) return n;
  if (!["golem_station_empty", "golem_station_base", "golem_station_shaped_1",
    "golem_station_shaped_2", "golem_station_shaped_3", "golem_station_shaped_4"].some(n => id === loc(n))) return null;
  for (const n of [1, 2]) {
    if (core.MapObjects.get(loc(`golem_station_${n}`), p, object.getPrivateArea())) return n;
  }
  return null;
}
function sync(player, n) {
  const s = state(player, n), sender = player.getPacketSender();
  sender.sendVarbit(bit(`golem_crafting_station_${n}`), stage(s));
  SIDES.forEach((side, index) => {
    sender.sendVarbit(bit(`golem_crafting_station_${n}_${side}`), s.progress[index] === STROKES ? 1 : 0);
    sender.sendVarbit(bit(`golem_${n}_${side}_progress`), s.progress[index]);
  });
  // Like Farming, refresh the real map locs after changing their private transforms.
  // The Wiki supplies the two tiles, not which cache root owns which tile.
  // Resolve that association from the real map before refreshing its geometry.
  const origin = STATIONS.map(([x, y]) => new core.Location(x, y, 0)).find(p =>
    player.getLocation().isWithinDistance(p, 32)
      && core.MapObjects.get(loc(`golem_station_${n}`), p, player.getPrivateArea()));
  if (!origin) return;
  const cx = origin.getX(), cy = origin.getY();
  const ids = new Set([loc(`golem_station_${n}`), ...SIDES.map(side => loc(`golem_rubble_${side}_${n}`))]);
  for (let x = cx - 1; x <= cx + 1; x++) for (let y = cy - 1; y <= cy + 1; y++) {
    for (const object of core.MapObjects.getObjectsAt(new core.Location(x, y, 0), player.getPrivateArea())) if (ids.has(object.getId())) {
      sender.sendObjectRemoval(object);
      sender.sendObject(object);
    }
  }
}
// A forced move or a modal can start and finish between two area ticks.
// Keep the original baseline through repeated clicks and gameframe redraws.
function checkpoint(player) {
  const sender = player.getPacketSender();
  return {
    tile: player.getLocation().clone(),
    area: player.getPrivateArea(),
    starts: player.getTeleportStarts(),
    teleport: player.getTeleportSerial(),
    forced: player.getForceMovementGeneration(),
    blocked: player.getMovementQueue().getBlockMovementGeneration(),
    busy: sender.getBusyWrites(),
    modal: sender.getInterruptibleInterfaceOpens(),
    main: player.getInterfaceOpens(),
  };
}

function uninterrupted(player, start) {
  const sender = player.getPacketSender();
  return player.getLocation().equals(start.tile)
    && player.getPrivateArea() === start.area
    && player.getTeleportStarts() === start.starts
    && player.getTeleportSerial() === start.teleport
    && player.getForceMovementGeneration() === start.forced
    && player.getMovementQueue().getBlockMovementGeneration() === start.blocked
    && sender.getBusyWrites() === start.busy
    && sender.getInterruptibleInterfaceOpens() === start.modal
    && player.getInterfaceOpens() === start.main;
}

function available(player) {
  const sender = player.getPacketSender();
  return !core.Server.isShuttingDown() && !gone(player) && !player.isLeavingWorld?.()
    && !player.busy() && !player.getMovementQueue().isMovementBlocked()
    && !sender.getVarbit(BUSY) && !sender.hasInputPrompt() && !sender.hasModalInterface();
}

function gate(player, tell = true) {
  if (!available(player)) return false;
  const q = { player, key: "fallen_from_grace", complete: false };
  api.emitCustomEvent("quest:is-complete", q);
  let refusal = null;
  if (!q.complete) refusal = "You must complete Fallen From Grace to craft golems.";
  else if (player.getSkillManager().getMaxLevel(core.Skill.CRAFTING) < LEVEL
    || player.getSkillManager().getCurrentLevel(core.Skill.CRAFTING) < LEVEL) refusal = "You need a Crafting level of 60 to craft golems.";
  else if (!["CHISEL", "JEWELLERS_CHISEL"].some(name => player.getInventory().contains(item(name)))
    || !["HAMMER", "IMCANDO_HAMMER", "IMCANDO_HAMMER_OFF_HAND_"].some(name => {
      const id = core.ItemIdentifiers[name];
      return Number.isInteger(id) && (player.getInventory().contains(id) || player.getEquipment().contains(id));
    })) refusal = "You need a chisel and a hammer to craft a golem.";
  if (refusal && tell) player.sendMessage(refusal);
  return !refusal;
}
function sideOf(player, object) {
  const p = player.getLocation(), o = object.getLocation();
  if (p.getZ() !== o.getZ()) return -1;
  const dx = p.getX() - o.getX(), dy = p.getY() - o.getY();
  if (dx === 0 && dy === 1) return 0;
  if (dx === 1 && dy === 0) return 1;
  if (dx === 0 && dy === -1) return 2;
  if (dx === -1 && dy === 0) return 3;
  return -1;
}
function cancel({ player }) { works.delete(player); }
function worldInput({ player, packet }) {
  const w = works.get(player);
  // A click names its option by number or, from the player SDK, by its text: a plinth has but one.
  if (w && packet?.type === "object_option" && (packet.clickType ?? 1) === 1
    && packet.x === w.object.getLocation().getX() && packet.y === w.object.getLocation().getY()
    && sideOf(player, w.object) === w.side
    && (packet.id === w.object.getId() || packet.id === core.ObjectDefinition.forPlayer(w.object.getId(), player)?.id)) return;
  cancel({ player });
}
// The plinth selects materials, so pin its choices before asking other plugins
// about storage and XP. Never substitute a different copy after those calls.
function materials(inventory, id, count) {
  const result = [];
  for (let slot = 0; slot < inventory.capacity() && result.length < count; slot++) {
    if (!inventory.isSlotOccupied(slot)) continue;
    const piece = inventory.getItems()[slot];
    if (piece.getId() === id && piece.getAmount() === 1) result.push({ slot, piece, id });
  }
  return result;
}

function stillHeld(inventory, { slot, piece, id }) {
  return inventory.isSlotOccupied(slot) && inventory.getItems()[slot] === piece
    && piece.getId() === id && piece.getAmount() === 1;
}

function canCraft(player, xp) {
  if (player.getSkillManager().canGainExperience(core.Skill.CRAFTING, xp)) return true;
  player.sendMessage("You can't gain Crafting experience right now.");
  return false;
}

function start(player, object, n) {
  const s = state(player, n);
  if (s.started) return;
  if (active.get(player)?.some(entry => entry.station === n)) {
    player.sendMessage("You should let the station clear before starting another golem."); return;
  }
  const before = checkpoint(player);
  const inventory = player.getInventory();
  const stones = materials(inventory, item("SUNSTONE"), 4);
  if (stones.length !== 4) {
    player.sendMessage("You don't have enough sunstone to assemble a golem."); return;
  }
  // The fur bonus is unknown until Insert-core. Check again then with the full award.
  if (!canCraft(player, BASE_XP) || !readyToPay(player, object, before)
    || !stones.every(stone => stillHeld(inventory, stone))) return;
  for (const stone of stones) inventory.deleteAtSlot(stone.slot, 1, false);
  inventory.refreshItems();
  s.started = true;
  sync(player, n);
}
function shape(player, object, n) {
  const s = state(player, n), side = sideOf(player, object);
  if (!s.started || side < 0) return;
  if (s.progress[side] === STROKES) {
    player.sendMessage("You've already crafted this side of the golem."); return;
  }
  const strokeStart = clocks.get(player) ?? 0;
  const work = { station: n, side, object, start: checkpoint(player),
    strokeStart, due: strokeStart + STROKE_TICKS };
  works.set(player, work);
  player.setPositionToFace(object.getLocation());
  animateStroke(player, work);
}
// Golem crafting (Wiki oldid=15429189): source takes precedence over
// quality. Keep the existing best-first order within each source.
function selectFur(player) {
  let loose;
  for (const [name, bonus] of FURS) {
    const id = item(name);
    const request = { player, itemId: id, amount: 0 };
    try {
      api.emitCustomEvent("storage:amount", request);
    } catch {
      return null;
    }
    if (!request.answered || !Number.isSafeInteger(request.amount) || request.amount < 0) return null;
    if (request.amount > 0) return { id, bonus, pouch: true };
    if (!loose) {
      const [held] = materials(player.getInventory(), id, 1);
      if (held) loose = { id, bonus, held, pouch: false };
    }
  }
  return loose;
}

// Recheck after the synchronous storage and XP queries, including a
// departure and return to the same tile or a plinth removed by another plugin.
function readyToPay(player, object, before) {
  return available(player) && uninterrupted(player, before)
    && core.MapObjects.stillStands(player, object.getId(), object.getLocation(), object, true);
}

function payForGolem(player, object, n, { before, station, stone, fur, xp }) {
  const inventory = player.getInventory(), undo = [];
  if (!stillHeld(inventory, stone)) return false;
  try {
    if (fur.pouch) {
      const request = { player, itemId: fur.id, amount: 1, taken: 0, undo };
      api.emitCustomEvent("storage:take", request);
      if (request.taken !== 1) return false;
    }
    if (!canCraft(player, xp) || !readyToPay(player, object, before) || state(player, n) !== station || stage(station) !== 5
      || !stillHeld(inventory, stone) || (!fur.pouch && !stillHeld(inventory, fur.held))) return false;

    // The actual award runs its own gate. A partial gain at the cap still counts.
    const skills = player.getSkillManager(), previous = skills.getExperience(core.Skill.CRAFTING);
    skills.addExperiences(core.Skill.CRAFTING, xp);
    if (skills.getExperience(core.Skill.CRAFTING) <= previous) return false;
    // XP is irreversible. Finish once even if its listeners replaced a material.
    for (const restore of undo) restore.commit();
    undo.length = 0;
    if (stillHeld(inventory, stone)) inventory.deleteAtSlot(stone.slot, 1, false);
    if (!fur.pouch && stillHeld(inventory, fur.held)) inventory.deleteAtSlot(fur.held.slot, 1, false);
    inventory.refreshItems();
    return true;
  } finally {
    for (const restore of undo) restore();
  }
}

function rewardId() {
  if (Math.random() < 1 / 300) return item("JEWELLERS_CHISEL");
  const roll = Math.floor(Math.random() * 23);
  return item(roll < 15 ? "UNCUT_SAPPHIRE" : roll < 20 ? "UNCUT_EMERALD" : roll < 22 ? "UNCUT_RUBY" : "UNCUT_DIAMOND");
}
function finish(player, object, n) {
  const s = state(player, n);
  if (stage(s) !== 5) { player.sendMessage("You must shape all four sides of the golem first."); return; }
  // A loc's quarter-turn rotates the model's south-facing front with it.
  const front = FRONT[object.getFace() & 3];
  if (sideOf(player, object) !== front) {
    player.sendMessage("You can't insert a sunstone core from this side of the golem."); return;
  }
  const before = checkpoint(player);
  const [stone] = materials(player.getInventory(), item("SUNSTONE_CORE"), 1);
  if (!stone) {
    player.sendMessage("You need a sunstone core to finish the golem."); return;
  }
  const fur = selectFur(player);
  if (fur === null) return;
  if (!fur) { player.sendMessage("You need to dress the golem in furs from hunted creatures."); return; }
  const xp = BASE_XP + fur.bonus;
  if (!canCraft(player, xp) || !readyToPay(player, object, before)) return;
  const activation = seq("human_golem_activate");
  const npc = api.spawnNpc({ id: required(core.NpcIdentifiers.GOLEM_4, "sunstone golem"),
    x: object.getLocation().getX(), y: object.getLocation().getY(), z: 0,
    owner: player, ownerOnly: true, wanderRadius: 0 });
  if (!npc) throw new Error("Golem crafting: could not create completed golem");
  npc.__skipDefaultRespawn = true;
  let paid = false;
  try {
    paid = readyToPay(player, object, before)
      && payForGolem(player, object, n, { before, station: s, stone, fur, xp });
  } finally {
    if (!paid) api.removeNpc(npc);
  }
  if (!paid) return;
  npc.performAnimation(new core.Animation(activation));
  const reward = rewardId(), gather = { player, itemId: reward, amount: 1, stored: 0, announce: true };
  api.emitCustomEvent("storage:gather", gather);
  if (!gather.stored) {
    core.ItemOnGroundManager.registers(player, new core.Item(reward, 1));
    player.sendMessage(`<col=00ff00>As you complete the golem it leaves a gift on the ground for you: ${core.ItemDefinition.forId(reward)?.getName() ?? "gift"}.</col>`);
  }
  // The Jeweller's chisel is in the collection log, wherever the gift went.
  api.emitCustomEvent("collection-log:obtain", { player, itemId: reward, amount: 1 });
  const count = (Number(player.getAttribute(COUNT_ATTRIBUTE)) || 0) + 1;
  player.setAttribute(COUNT_ATTRIBUTE, count);
  player.getPacketSender().sendVarbit(bit("golem_crafting_count"), Math.min(65535, count));
  player.sendMessage(`<col=00ff00>You have crafted ${count} golems on Wyrmscraig.</col>`);
  s.started = false; s.progress = [0, 0, 0, 0];
  sync(player, n);
  const entries = active.get(player) ?? [];
  entries.push({ station: n, npc, until: (clocks.get(player) ?? 0) + ACTIVE_TICKS });
  active.set(player, entries);
  api.emitCustomEvent("persistence:save", { player, reason: "golem-crafting" });
}
function interact(event) {
  const n = stationOf(event.object);
  if (!n) return;
  event.handled = true;
  const { player } = event;
  // Storage, XP and saving all call other plugins synchronously. A nested
  // interaction cannot spend a second set of materials on this same stage.
  if (interacting.has(player)) return;
  interacting.add(player);
  try {
    usePlinth(event, n);
  } finally {
    interacting.delete(player);
  }
}

function animateStroke(player, w) {
  w.animation = new core.Animation(seq("human_golem_chisel"));
  w.generation = player.getAnimationGeneration() + 1;
  player.performAnimation(w.animation);
}

function ownsStroke(player, w) {
  if (!uninterrupted(player, w.start)) return false;
  // A queued request supersedes the outgoing pose. Only one application
  // belongs to this stroke, even if another action reuses the same object.
  const generation = player.getAnimationGeneration();
  if (!player.isArrivalAnimation(null)) {
    return player.isArrivalAnimation(w.animation) && generation === w.generation - 1;
  }
  return player.isLastAppliedAnimation(w.animation) && generation === w.generation;
}

function usePlinth(event, n) {
  const { player } = event;
  if (!gate(player) || sideOf(player, event.object) < 0) { cancel(event); return; }
  const s = state(player, n);
  const w = works.get(player);
  if (w?.station === n && ownsStroke(player, w) && w.side === sideOf(player, event.object)) {
    // Wiki establishes spam's 15-tick side, not the first input/XP packet phase.
    // TSPS convention: another matching click may shorten this pending stroke,
    // including the first, to three ticks. Never award progress in the input
    // handler, pull a deadline into the past, or retain credit for later strokes.
    const fastDue = w.strokeStart + REPEATED_INPUT_TICKS;
    if ((clocks.get(player) ?? 0) < fastDue) w.due = Math.min(w.due, fastDue);
    return;
  }
  cancel(event);
  if (!s.started) start(player, event.object, n);
  else if (stage(s) === 5) finish(player, event.object, n);
  else shape(player, event.object, n);
}
function pendingStroke(player, w) {
  if (!gate(player, false) || !ownsStroke(player, w)) return false;
  const s = state(player, w.station);
  return s.started && s.progress[w.side] < STROKES
    && sideOf(player, w.object) === w.side
    && core.MapObjects.stillStands(player, w.object.getId(), w.object.getLocation(), w.object, true);
}

function process(player) {
  const tick = (clocks.get(player) ?? 0) + 1;
  clocks.set(player, tick);
  const w = works.get(player);
  if (w) {
    if (!pendingStroke(player, w)) cancel({ player });
    else if (tick >= w.due) {
      const s = state(player, w.station);
      s.progress[w.side] = Math.min(STROKES, s.progress[w.side] + 1);
      sync(player, w.station);
      if (s.progress[w.side] === STROKES) {
        cancel({ player });
        player.sendMessage("You finish crafting the golem from this angle.");
        player.performAnimation(new core.Animation(seq("human_golem_chisel_end")));
      } else {
        w.strokeStart = tick;
        w.due = tick + STROKE_TICKS;
        animateStroke(player, w);
      }
    }
  }
  const entries = active.get(player);
  if (!entries) return;
  for (const entry of entries) if (tick >= entry.until) api.removeNpc(entry.npc);
  const remaining = entries.filter(entry => tick < entry.until);
  if (remaining.length) active.set(player, remaining);
  else active.delete(player);
}
function cleanup({ player }) {
  cancel({ player });
  for (const entry of active.get(player) ?? []) api.removeNpc(entry.npc);
  active.delete(player);
  clocks.delete(player);
}
// Shutdown saves online players without a logout. Drop only transient work
// and owner-only visuals, even if persistence succeeds and exit is called off.
function shutdown() {
  for (const player of core.World.getPlayers()) {
    if (player && (works.has(player) || active.has(player))) cleanup({ player });
  }
}

function login({ player }) {
  player.getPacketSender().sendVarbit(bit("golem_crafting_count"), Math.min(65535, Number(player.getAttribute(COUNT_ATTRIBUTE)) || 0));
  for (const n of [1, 2]) sync(player, n);
}
function startup() {
  // Resolve required definitions before a player can spend materials.
  for (const n of [1, 2]) {
    loc(`golem_station_${n}`); bit(`golem_crafting_station_${n}`);
    SIDES.forEach(side => { bit(`golem_${n}_${side}_progress`); bit(`golem_crafting_station_${n}_${side}`); });
  }
  const { Area, Boundary } = core;
  class GolemCraftingArea extends Area {
    /** A stroke takes four ticks. */
    runsEveryTurnForBots() { return true; }

    process(mobile) { if (mobile.isPlayer()) process(mobile.getAsPlayer()); }
    postEnter(mobile) { if (mobile.isPlayer()) login({ player: mobile.getAsPlayer() }); }
    postLeave(mobile) { if (mobile.isPlayer()) cleanup({ player: mobile.getAsPlayer() }); }
  }
  api.registerArea(new GolemCraftingArea([new Boundary(2591, 2601, 2249, 2261, 0)]));
}
function attach(value) {
  api = value; core = value.core;
  api.persistAttribute(STATE_ATTRIBUTE, {});
  api.persistAttribute(COUNT_ATTRIBUTE, 0);
  api.onServerStartup(startup);
  api.onServerShutdown(shutdown);
  api.onObjectInteraction("Empty plinth", { "Start-golem": interact });
  api.onObjectInteraction("Golem base", { "Shape-golem": interact });
  api.onObjectInteraction("Unfinished golem", { "Shape-golem": interact });
  api.onObjectInteraction("Unpowered golem", { "Insert-core": interact });
  api.onCustomEvent("player:world-input", worldInput);
  api.onPlayerLogin(login);
  api.onPlayerLogout(cleanup);
  api.onPlayerDisconnect(cleanup);
}

module.exports = { attach, FRONT, FURS, LEVEL, SIDES, STATIONS, STROKES };
