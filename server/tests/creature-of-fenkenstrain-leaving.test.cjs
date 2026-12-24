// Run after `yarn build`: node --test tests/creature-of-fenkenstrain-leaving.test.cjs
//
// Our rule, no recording shows it: a dig, a brushed chimney and an opening memorial let go of a player who has died,
// teleported or been moved, on any of their ticks, and take back only their own hold. Real packets, deaths and teleports.
const { before, after, test } = require("node:test");
const { h, assert, STAGE, VARBIT, setup, enter, spadeDig, useOnLoc, clickLoc, amount, boxesSent, drop, send, said, varbitsSent, locId } = require("./creature-of-fenkenstrain-harness.cjs");

const ELSEWHERE = [3488, 3480, 0], CHIMNEY = [3544, 3555], MEMORIAL = [3578, 3527], STAR_IN_LID = 1 << 8;
/** [name, player, how it starts, its length in ticks, its reward, the tool it needs]. */
const SCENES = [
  ["the dig", { place: "torso", stage: STAGE.PARTS, items: ["SPADE"] }, spadeDig, 6, "TORSO", "SPADE"],
  ["the chimney", { place: "chimney", stage: STAGE.CONDUCTOR, items: ["EXTENDED_BRUSH_3"] }, (f) => useOnLoc(f, "EXTENDED_BRUSH_3", locId("fenk_fireplace"), CHIMNEY), 5, "CONDUCTOR_MOULD", "EXTENDED_BRUSH_3"],
  ["the memorial", { place: "memorial", stage: STAGE.PARTS, bits: STAR_IN_LID }, (f) => clickLoc(f, locId("fenk_coffin"), MEMORIAL), 3, null, null],
];
const LONGEST = 14;

before(setup);
after(h.teardown);

const busy = (f) => f.player.getPacketSender().getVarbit(VARBIT.BUSY);
const blocked = (f) => f.player.getMovementQueue().isMovementBlocked();
const tile = (f) => { const at = f.player.getLocation(); return [at.getX(), at.getY(), at.getZ()]; };
const underground = (f) => tile(f)[1] > 9000;

/** The scene under way, `wait` ticks after its first. */
async function begin(t, [, options, act], wait = 0) {
  const f = enter(t, options);
  await act(f);
  for (let i = 0; i < 3 && busy(f) !== 1; i++) h.tick(f);
  assert.equal(busy(f), 1, "under way");
  h.ticks(f, wait);
  assert.equal(busy(f), 1, `still under way ${wait} ticks on`);
  return f;
}

/** Nothing given, no box sent and nobody taken into the cave. */
function gotNothing(f, [, , , , reward]) {
  if (reward) assert.equal(amount(f, reward), 0, `no ${reward}`);
  assert.deepEqual(boxesSent(f), [], "no item or message box reached the client");
  assert.equal(underground(f), false);
}

const teleport = (f, type) => h.core.TeleportHandler.teleport(f.player, new h.core.Location(...ELSEWHERE), h.core.TeleportType[type], false);

for (const scene of SCENES) {
  const [name, , , length, reward, tool] = scene;
  const each = async (check) => { for (let wait = 0; wait < length - 1; wait++) await check(wait); };

  test(`${name}: a player moved away on any tick stays there, free to walk, with nothing`, async (t) => {
    await each(async (wait) => {
      const f = await begin(t, scene, wait);
      f.player.moveTo(new h.core.Location(...ELSEWHERE));
      assert.deepEqual([busy(f), blocked(f)], [0, false], "let go as they are moved");
      h.ticks(f, LONGEST);
      assert.deepEqual(tile(f), ELSEWHERE);
      gotNothing(f, scene);
    });
  });

  test(`${name}: a player who dies on any tick gets nothing, stays held where they fell, and respawns free`, async (t) => {
    await each(async (wait) => {
      const f = await begin(t, scene, wait);
      const start = tile(f);
      f.player.setHitpoints(0);
      f.player.appendDeath();
      for (let i = 0; i < 30 && f.player.isDyingReturn(); i++) {
        h.tick(f);
        if (!f.player.isDyingReturn()) break;
        assert.deepEqual([tile(f), blocked(f)], [start, true], `held on death tick ${i}`);
      }
      assert.equal(f.player.isDyingReturn(), false, "respawned");
      assert.notDeepEqual(tile(f), start);
      h.ticks(f, LONGEST);
      gotNothing(f, scene);
      assert.deepEqual([busy(f), blocked(f)], [0, false]);
    });
  });

  for (const type of ["TELE_TAB", "NORMAL", "ANCIENT"]) {
    test(`${name}: a teleport (${type}) on any tick keeps its own lock and busy varbit until it lands`, async (t) => {
      await each(async (wait) => {
        const f = await begin(t, scene, wait);
        const from = f.tick;
        teleport(f, type);
        for (let i = 0; i < 12 && f.player.isTeleportingReturn(); i++) {
          assert.deepEqual([busy(f), blocked(f)], [1, true], `tick ${i} of the teleport`);
          h.tick(f);
        }
        assert.deepEqual([tile(f), busy(f), blocked(f)], [ELSEWHERE, 0, false], "landed and free");
        const landed = f.tick;
        assert.ok(varbitsSent(f, VARBIT.BUSY, from).every(([tick, value]) => value === 1 || tick === landed), "not cleared before the landing");
        // A scene where they landed has them now.
        f.player.getMovementQueue().setBlockMovement(true);
        f.player.getPacketSender().sendVarbit(VARBIT.BUSY, 1);
        h.ticks(f, LONGEST);
        assert.deepEqual([busy(f), blocked(f)], [1, true], "a later scene's hold is left alone");
        gotNothing(f, scene);
      });
    });
  }

  test(`${name}: another scene that takes the player on any tick keeps its lock and varbit`, async (t) => {
    await each(async (wait) => {
      const f = await begin(t, scene, wait);
      f.player.getMovementQueue().setBlockMovement(true);
      f.player.getPacketSender().sendVarbit(VARBIT.BUSY, 1);
      f.player.moveTo(new h.core.Location(...ELSEWHERE));
      h.ticks(f, LONGEST);
      assert.deepEqual([busy(f), blocked(f)], [1, true]);
      gotNothing(f, scene);
    });
  });

  test(`${name}: Escape and a walk click change nothing; a log-out gives nothing`, async (t) => {
    await each(async (wait) => {
      const f = await begin(t, scene, wait);
      const [x, y] = tile(f);
      await send(f, { type: "interface_close" });
      await send(f, { type: "move", worldX: x, worldY: y - 1, modifierFlags: 0 });
      if (blocked(f)) assert.deepEqual(tile(f).slice(0, 2), [x, y], "held");
      h.ticks(f, LONGEST);
      assert.deepEqual([busy(f), blocked(f)], [0, false]);
      if (reward) assert.equal(amount(f, reward), 1);
      else assert.ok(underground(f));
      const g = await begin(t, scene, wait);
      g.player.onLogout();
      h.ticks(g, LONGEST);
      gotNothing(g, scene);
    });
  });

  test(`${name}: left alone it still finishes`, async (t) => {
    const f = await begin(t, scene);
    h.ticks(f, LONGEST);
    assert.deepEqual([busy(f), blocked(f)], [0, false]);
    if (reward) assert.deepEqual([amount(f, reward), boxesSent(f)], [1, [193]], `${said(f)}`);
    else assert.ok(underground(f));
  });

  if (tool) {
    test(`${name}: the tool dropped on any tick, nothing is found`, async (t) => {
      await each(async (wait) => {
        const f = await begin(t, scene, wait);
        await drop(f, tool);
        assert.equal(amount(f, tool), 0, "dropped");
        h.ticks(f, LONGEST);
        gotNothing(f, scene);
        assert.deepEqual([busy(f), blocked(f)], [0, false]);
      });
    });
  }
}
