// Run after `yarn build`: node --test tests/enlightened-journey-flight-interrupts.test.cjs
//
// Every balloon flight, broken off on each tick: a real death, a teleport, a move by something else, a logout, and the
// clicks that must do nothing. The quest's flight and, after it, each one that opens a route.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, Controls, LUMBRIDGE, INTERRUPTIONS, at, mounted, lastVarbit, musicHeld, each, left, clean } = require("./helpers/enlightened-journey-interrupts.cjs");
const Common = require("../plugins/world/balloontransport/Common.BalloonTransport");

const BESIDE = [2809, 3355, 0], RUN_VARP = 173;
/** Past Death's tutorial, which takes a first death's respawn. */
const ONBOARDED = { "account:onboarded": true };
const PICCARD = 2868, ZEP_QUEST = 2866;
const BAILED = "You bail, but land safely on Entrana.";
const BUTTONS = { S: "zep_btn_sandbags", L: "zep_btn_logs", R: "zep_btn_relax", N: "zep_btn_tug", E: "zep_btn_tug_emerg" };
/** The recorded flights (docs/quests/enlightened-journey/README.md). */
const FLIGHTS = {
  taverley: "S1 L1 R9 E1 R2 N1 R5 L1 R1 L1 R10 L1 R12 E1 N1 R3 L1 R4 N1",
  gnome: "R7 N1 R12 L1 N1 L1 N1 L1 R2 L1 N1 R2 S1 R2 E1 R1 N1 R2 L3 R2 N1 L1 R5 E1 R1 E1 N1 R2",
  craft: "R3 L2 R2 E1 R4 L1 E1 R2 N1 R1 L1 R2 N1 R1 L1 R4 N1 R3 L1 R8 S1 R6 E1 R3 N1 R3 N1",
  castle: "S2 L1 R5 E1 L1 R3 E1 R1 L2 R3 L1 R1 E1 N1 R8 S1 R2 E1 L1 N1 R1 L1 R1 N1 R4 L1 E1 R4 S1 E1 R2 N1",
  varrock: "L4 R2 N3 R2 N1 L1 R2 N1 L2 R8 L2 R1 E2 R3 S1 R7 S1 R1 N2 S1 R1 N2 S1 R1 E1 R2 E1 N1",
};
const LOGS = { taverley: "LOGS", gnome: "MAGIC_LOGS", craft: "OAK_LOGS", castle: "YEW_LOGS", varrock: "WILLOW_LOGS" };
/** The first screen of the flight, then straight down: the crash past Entrana. */
const CRASH = "S1 L1 R9 E1 R2 N1 R5 E5";
let I, FIREMAKING;

before(async () => {
  h.key = "enlightened_journey";
  await h.setup([[2808, 3355], [2938, 3421], [2925, 3303], [3298, 3482], [2461, 3108], [2478, 3459], LUMBRIDGE, [1800, 4893], [2920, 3303]], { definitions: true });
  I = h.core.ItemIdentifiers;
  FIREMAKING = h.core.Skill.FIREMAKING;
});
after(h.teardown);

/** At the controls to `key`: the quest's flight, or after the quest one that opens a route. */
function takeOff(t, key) {
  const quest = key === "taverley";
  const f = h.actor(t, { at: BESIDE, done: [], stage: quest ? 90 : 200, items: Array(10).fill(I[LOGS[key]]), attributes: ONBOARDED });
  const skills = f.player.getSkillManager();
  skills.setMaxLevels(FIREMAKING, 80, false).setCurrentLevel(FIREMAKING, 80, false).setExperience(FIREMAKING, 2_000_000);
  h.ticks(f, 2);
  const station = Common.data.stations.find((entry) => entry.key === key);
  f.station = station;
  f.xp = skills.getExperience(FIREMAKING);
  assert.equal(Controls.takeOff(f.player, station, station.unlockLogs ?? 10, "inventory", { opensRoute: !quest }), true, key);
  return f;
}

async function click(f, name) {
  const widgetId = h.core.CacheDefinitions.getComponentId(`zep_interface_side:${name}`);
  await f.connection.dispatch([{ type: "widget_action", widgetId, groupId: widgetId >>> 16, childId: widgetId & 0xffff, buttonNum: 1 }]);
}

/** Flies `moves`, one a tick; returns on the tick the controls close. */
async function fly(f, moves) {
  for (const step of moves.split(" ")) {
    for (let i = 0; i < Number(step.slice(1)); i++) {
      await click(f, BUTTONS[step[0]]);
      if (!mounted(f, h.core.CacheDefinitions.getInterfaceId("zep_interface"))) return f;
      // Only the balloon moves: the world's tick without the rest of the player's part.
      f.tick++;
      h.core.World.processCycle++;
      h.core.TaskManager.process();
      f.connection.processTurnPackets();
    }
  }
  return f;
}

/** Whether what a landing gives is all there, or none of it. */
function advanced(f, key, given, what) {
  const route = f.station.bit & (Number(f.player.getAttribute(Common.ROUTES_ATTRIBUTE)) || 0);
  const xp = f.player.getSkillManager().getExperience(FIREMAKING) - f.xp;
  if (key === "taverley") {
    assert.equal(h.stage(f), given ? 100 : 90, what);
    assert.equal(lastVarbit(f, ZEP_QUEST), given ? 100 : 90, what);
    assert.equal(lastVarbit(f, PICCARD) ?? 0, given ? 1 : 0, what);
    assert.equal(route, 0, what);
    assert.equal(xp, 0, what);
  } else {
    assert.equal(route !== 0, given, `${what}: the route`);
    assert.equal(xp > 0, given, `${what}: ${xp} XP`);
    assert.equal(f.player.getSkillManager().getMaxLevel(FIREMAKING) >= 80, true, what);
  }
}

const ARRIVES_AT = 4, OVER_AT = 8;
for (const key of Object.keys(FLIGHTS)) {
  for (const [name, interrupt] of Object.entries(INTERRUPTIONS)) {
    test(`the flight to ${key}, ${name} on each tick of its landing: advanced only if set down there, and nothing left over`, async (t) => {
      for (let ticks = 0; ticks <= OVER_AT + 1; ticks++) await each(async (t) => {
        const f = await fly(takeOff(t, key), FLIGHTS[key]);
        h.ticks(f, ticks);
        const what = `${name} at T+${ticks}`;
        assert.deepEqual(at(f), ticks >= ARRIVES_AT ? f.station.land : BESIDE.slice(0, 2), what);
        interrupt(f);
        left(f, what);
        advanced(f, key, ticks >= ARRIVES_AT, what);
      });
    });
  }

  test(`the flight to ${key}, a logout on each tick of its landing: saved there with all it gives; dying or teleporting, with none`, async (t) => {
    for (let ticks = 0; ticks <= OVER_AT; ticks++) await each(async (t) => {
      const f = await fly(takeOff(t, key), FLIGHTS[key]);
      h.ticks(f, ticks);
      h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
      assert.deepEqual(at(f), f.station.land, `T+${ticks}`);
      advanced(f, key, true, `logout at T+${ticks}`);
      assert.equal(musicHeld(f), false);
      for (const name of ["death", "teleport"]) await each(async (t) => {
        const g = await fly(takeOff(t, key), FLIGHTS[key]);
        h.ticks(g, ticks);
        INTERRUPTIONS[name](g);
        const from = at(g);
        h.PM.emitPlayerLogout({ player: g.player, username: g.player.getUsername() });
        assert.deepEqual(at(g), from, `${name}, then a logout at T+${ticks}`);
        advanced(g, key, ticks >= ARRIVES_AT, `${name}, then a logout at T+${ticks}`);
      });
    });
  });

  test(`the flight to ${key}: nobody walks, teleports or clicks away until the overlay closes (live: busy), then they can`, async (t) => {
    const f = await fly(takeOff(t, key), FLIGHTS[key]);
    for (let ticks = 0; ticks < OVER_AT; ticks++) {
      const before = at(f);
      // One sent on the last of them is answered as the overlay closes.
      if (ticks < OVER_AT - 1) await f.connection.dispatch([{ type: "move", worldX: before[0] + 1, worldY: before[1], modifierFlags: 0 }]);
      await f.connection.dispatch([{ type: "varp_transmit", varpId: RUN_VARP, value: ticks % 2 }]);
      await f.connection.dispatch([{ type: "interface_close" }]);
      assert.equal(h.core.TeleportHandler.checkReqs(f.player, new h.core.Location(...LUMBRIDGE, 0)), false, `T+${ticks}`);
      h.tick(f);
      assert.deepEqual(at(f), ticks + 1 >= ARRIVES_AT ? f.station.land : before, `T+${ticks + 1}`);
      if (ticks === 0) advanced(f, key, true, "shown at T+1, as recorded");
    }
    clean(f, "over");
    advanced(f, key, true, "over");
    assert.equal(f.messages.filter(({ text }) => text === Controls.data().routes[key].arrive).length, 1);
    assert.equal(h.core.TeleportHandler.checkReqs(f.player, new h.core.Location(...LUMBRIDGE, 0)), true);
  });
}

for (const [name, interrupt] of Object.entries(INTERRUPTIONS)) {
  test(`${name} at the controls: the flight is off, the logs gone, nothing opened`, async (t) => {
    for (const key of ["taverley", "craft"]) {
      for (const moves of ["R1", "R3"]) await each(async (t) => {
        const f = await fly(takeOff(t, key), moves);
        interrupt(f);
        await click(f, BUTTONS.R);
        left(f, `${name} after ${moves}`);
        advanced(f, key, false, name);
        assert.equal(f.player.getInventory().getAmount(I[LOGS[key]]), 0);
      });
    }
  });

  test(`${name} on each tick of a crash past Entrana and of a bail over it`, async (t) => {
    for (const [moves, last] of [[CRASH, OVER_AT + 1], ["R2", 3]]) {
      for (let ticks = 0; ticks <= last; ticks++) await each(async (t) => {
        const f = await fly(takeOff(t, "taverley"), moves);
        if (moves === "R2") await click(f, "zep_btn_close");
        h.ticks(f, ticks);
        interrupt(f);
        left(f, `${name} ${ticks} ticks after ${moves}`);
        advanced(f, "taverley", false, name);
      });
    }
  });
}

test("the bail box closed by its continue, Escape, a walk or the run orb: the overlay goes with it", async (t) => {
  const ways = {
    continue: (f) => h.continueLine(f),
    escape: (f) => f.connection.dispatch([{ type: "interface_close" }]),
    walk: (f) => f.connection.dispatch([{ type: "move", worldX: 2809, worldY: 3354, modifierFlags: 0 }]),
    "run orb": (f) => f.connection.dispatch([{ type: "varp_transmit", varpId: RUN_VARP, value: f.player.isRunningReturn() ? 0 : 1 }]),
    "an interface removal": (f) => { f.player.getPacketSender().sendInterfaceRemoval(); },
  };
  for (const [name, close] of Object.entries(ways)) await each(async (t) => {
    const f = await fly(takeOff(t, "taverley"), "R2");
    await click(f, "zep_btn_close");
    h.ticks(f, 2);
    assert.equal(h.shown(f)?.text, BAILED, name);
    await close(f);
    h.ticks(f, 2);
    assert.equal(h.shown(f), null, name);
    clean(f, name);
  });
});

test("a level-up from the route's XP is taken back with it", async (t) => {
  const f = takeOff(t, "craft");
  const skills = f.player.getSkillManager();
  const level80 = 1_986_068;
  skills.setMaxLevels(FIREMAKING, 79, false).setCurrentLevel(FIREMAKING, 79, false).setExperience(FIREMAKING, level80 - 100);
  f.xp = skills.getExperience(FIREMAKING);
  await fly(f, FLIGHTS.craft);
  h.tick(f);
  assert.equal(skills.getMaxLevel(FIREMAKING), 80);
  INTERRUPTIONS.death(f);
  left(f, "death");
  assert.deepEqual([skills.getMaxLevel(FIREMAKING), skills.getCurrentLevel(FIREMAKING), skills.getExperience(FIREMAKING)], [79, 79, f.xp]);
});

test("a quest flight is not paid for by a player who dies or teleports on the tick it sets off", async () => {
  for (const name of ["death", "teleport"]) await each(async (t) => {
    const f = h.actor(t, { at: BESIDE, done: [], stage: 90, items: [I.TINDERBOX, ...Array(10).fill(I.LOGS)] });
    h.ticks(f, 2);
    Controls.questFlight({ player: f.player, station: "taverley", logs: 10, source: "inventory" });
    INTERRUPTIONS[name](f);
    h.tick(f);
    assert.equal(Controls.inFlight(f.player), false, name);
    assert.equal(f.player.getInventory().getAmount(I.LOGS), 10, name);
  });
});
