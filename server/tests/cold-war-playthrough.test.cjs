// Run after `yarn build`: node --test tests/cold-war-playthrough.test.cjs
// Cold War from Larry's first word to the reward by one player, with real packets, dialogue, maps and plugins. Between the
// quest's places the player is put down by a move, and the suit and the cowbells, made elsewhere, are given. A talk that ends
// before its stage counts as a retry: there must be none, and nothing may leave the player held.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const { h, SUIT, PENGUIN, setup } = require("./helpers/cold-war.cjs");

/** peng_observer_cabin_multiloc, the bird hide's one loc. */
const HIDE = 21246;
const STONES = [[21126, 2631, 4057], [21128, 2631, 4059], [21129, 2633, 4059], [21130, 2635, 4059], [21131, 2635, 4061], [21132, 2635, 4063], [21133, 2635, 4065]];

/** A way over the slippery ice, tile by tile, down to the slope. */
const ICE = [[21148, 2665, 4077], [21149, 2665, 4076], [21150, 2665, 4075], [21151, 2665, 4074], [21152, 2665, 4073], [21153, 2665, 4072],
  [21153, 2664, 4072], [21154, 2664, 4071], [21155, 2664, 4070], [21156, 2664, 4069]];

before(async () => {
  h.key = "cold_war";
  await setup();
});
after(() => h.teardown());

test("the whole quest, start to finish, with no talk had twice", async (t) => {
  const f = h.actor(t, { stage: 0, at: [2595, 3266, 0], done: [], attributes: { "cold-war:save-version": 2 } });
  const { player } = f, pack = player.getInventory(), skills = player.getSkillManager(), { Skill, Location } = h.core;
  for (const skill of [Skill.HUNTER, Skill.AGILITY, Skill.CRAFTING, Skill.CONSTRUCTION, Skill.THIEVING, Skill.HITPOINTS]) {
    skills.setMaxLevels(skill, 60);
    skills.setCurrentLevel(skill, 60, false);
  }
  player.setAttribute("account:onboarded", true);
  h.PM.emitPlayerLogin({ player, username: player.getUsername(), isNewAccount: false });
  h.ticks(f, 2);
  let retries = 0;
  const at = () => [player.getLocation().getX(), player.getLocation().getY(), player.getLocation().getZ()];
  const held = () => player.getMovementQueue().isMovementBlocked();
  const go = (x, y, z) => {
    player.moveTo(new Location(x, y, z));
    h.ticks(f, 5); // away from Larry the suit takes three to come off
  };
  const wait = (done, what, limit = 60) => {
    for (let i = 0; i < limit; i++) {
      if (done()) return;
      h.tick(f);
    }
    assert.fail(`${what}: at ${at()}, stage ${h.stage(f)}, held ${held()}`);
  };
  const emotes = () => String(player.getAttribute("cold-war:greeting")).split(",").map(Number);
  /** Has a talk to its end, the greeting made when it is asked for; again, as a retry, if `stage` was not reached. */
  async function talk(id, stage, picks = [], clickType = 1) {
    for (let attempt = 0; attempt < 3; attempt++) {
      const queue = [...picks], moves = emotes(), [x, y, z] = at(), npc = h.spawn(f, id, [x + 1, y, z]);
      await h.talk(f, npc, clickType);
      for (let i = 0, idle = 0; i < 400 && idle < 22; i++) {
        const line = h.shown(f);
        idle = line ? 0 : idle + 1;
        if (line?.who === "menu") await h.choose(f, queue.shift() ?? assert.fail(`${id} at ${h.stage(f)}: no pick for ${line.text}`));
        else if (line) await h.continueLine(f);
        else if (player.getPacketSender().getVarbit(3308) === 1) {
          const child = moves.shift();
          await h.dispatch(f, { type: "widget_action", widgetId: (223 << 16) | child, groupId: 223, childId: child, buttonNum: 1, opId: 1, slot: -1 });
        } else h.tick(f);
      }
      h.core.World.getNpcs().remove(npc);
      assert.equal(held(), false, `${id}: let go`);
      if (h.stage(f) >= stage) break;
      retries++;
    }
    assert.equal(h.stage(f), stage, `after ${id}`);
  }
  const click = (id, x, y) => h.dispatch(f, { type: "object_option", id, x, y, clickType: 1 });
  const slot = (id) => pack.getItems().findIndex((item) => item?.getId() === id);
  const use = (itemId, objectId, x, y) => h.dispatch(f, { type: "item_on_object", itemId, slot: slot(itemId), widgetId: 149 << 16, objectId, x, y });
  const intoSuit = async (larry) => {
    if (player.getNpcTransformationId() === PENGUIN) return;
    await talk(larry, h.stage(f), [], 3);
    assert.equal(player.getNpcTransformationId(), PENGUIN, "in the suit");
  };

  // The start, the bird hide and the observation.
  await talk(827, 5, ["Yes."]);
  for (const [id, amount] of [[8778, 10], [1539, 10], [2347, 1], [952, 1]]) pack.adds(id, amount);
  await talk(827, 5, ["Yes, I have all the materials.", "Yes"]);
  assert.deepEqual(at(), [2660, 3989, 1], "on the iceberg");
  go(2667, 3990, 1);
  await use(8778, HIDE, 2664, 3990);
  wait(() => player.getAttribute("cold-war:hide") === 1 && !held(), "the frame");
  await use(952, HIDE, 2664, 3990);
  wait(() => h.stage(f) === 10 && !held(), "the snow");
  await talk(829, 15);
  await talk(829, 20, ["That's crazy!"]);
  go(2657, 3988, 1);
  await click(21175, 2654, 3985);
  wait(() => at().join() === "2706,3735,0" && !held(), "the boat to Rellekka");

  // The suit, the zoo, the sheep and Fred.
  await talk(828, 25);
  pack.adds(SUIT, 1);
  go(2595, 3266, 0);
  await talk(827, 30, ["Yes, I have it.", "Yes"]);
  assert.deepEqual(at(), [2660, 3989, 1], "by boat from the zoo");
  await talk(829, 35, ["I don't think it was the penguins.", "Yes"]);
  assert.deepEqual(at(), [2595, 3266, 0], "by Larry's teleport");
  await talk(827, 35);
  assert.equal(player.getNpcTransformationId(), PENGUIN, "in the suit after Larry's story");
  await talk(845, 45);
  assert.equal(pack.getAmount(10597), 1);
  go(3211, 3263, 0);
  await intoSuit(1980);
  await talk(731, 50, [], 3);
  go(2595, 3266, 0);
  await intoSuit(827);
  pack.adds(341, 1);
  await talk(845, 55, ["The penguins in Lumbridge refuse to talk to me.", "I must have left the outpost before they gave out the phrase.", "Sure!"]);
  go(3211, 3263, 0);
  await intoSuit(1980);
  await talk(731, 60, [], 3);
  await talk(1980, 60, [], 3);
  await talk(732, 65, ["I need to talk to you about penguins.", "Bully Fred"]);
  await intoSuit(1980);
  await talk(731, 70, ["The Farmer is harmless."], 3);

  // The outpost.
  go(2638, 4010, 1);
  await intoSuit(829);
  await talk(841, 75);
  await talk(844, 80);
  pack.adds(1939, 1);
  pack.adds(314, 5);
  await talk(844, 85, ["Yeah, I got it."]);
  await talk(841, 90);
  await click(21158, 2638, 4011);
  wait(() => at().join() === "2658,10371,0" && !held(), "the hall");
  go(2650, 10384, 0);
  await talk(841, 100);
  assert.deepEqual([10597, 10598, 10599].map((id) => pack.getAmount(id)), [0, 0, 0]);

  // The course, with no fall.
  go(2633, 10403, 0);
  await click(21169, 2633, 10404);
  wait(() => at().join() === "2643,4033,1" && !held(), "the course");
  const chance = t.mock.method(Math, "random", () => 0.3);
  go(2637, 4055, 1);
  await h.dispatch(f, { type: "move", worldX: 2637, worldY: 4054, modifierFlags: 0, run: false });
  wait(() => at()[2] === 0, "the pool");
  for (let i = 0; i < 6 && at()[2] === 0; i++) {
    await h.dispatch(f, { type: "move", worldX: 2629, worldY: 4057, modifierFlags: 0, run: false });
    h.ticks(f, 6);
  }
  assert.equal(player.getAttribute("cold-war:penguin-lap-state"), 1, "the pool is swum");
  for (const [id, x, y] of STONES) {
    await click(id, x, y);
    wait(() => at().join() === `${x},${y},1` && !held(), `the stone ${x},${y}`);
  }
  assert.equal(player.getAttribute("cold-war:penguin-lap-state"), 2, "the stones are jumped");
  for (const [x, y] of [[2644, 4083], [2652, 4080], [2658, 4083], [2662, 4083]]) {
    go(x - 1, y, 1);
    await click(21134, x, y);
    wait(() => at()[0] === x + 1 && !held(), `the icicle ${x}`);
  }
  go(2665, 4078, 1);
  for (const [id, x, y] of ICE) {
    h.ticks(f, 2);
    await click(id, x, y);
    wait(() => !held() && (id === 21156 || at().join() === `${x},${y},1`), `the ice ${id} ${x},${y}`);
  }
  assert.equal(player.getAttribute("cold-war:penguin-lap-state"), 3, "the ice is crossed");
  wait(() => at().join() === "2657,4038,1" && !held(), "the slope");
  chance.mock.restore();
  await talk(847, 105);

  // Out again, Larry, and the bards.
  go(2643, 4033, 1);
  await click(21170, 2643, 4032);
  wait(() => at().join() === "2633,10403,0" && !held(), "off the course");
  go(2658, 10371, 0);
  await click(21171, 2658, 10370);
  wait(() => at().join() === "2638,4010,1" && !held(), "outside");
  await talk(829, 105, [], 3);
  await talk(829, 110);
  await intoSuit(829);
  await click(21158, 2638, 4011);
  wait(() => at().join() === "2658,10371,0" && !held(), "the hall again");
  go(2667, 10396, 0);
  await talk(840, 115);
  pack.adds(10593, 1);
  pack.adds(8782, 1);
  pack.adds(1741, 1);
  await h.dispatch(f, { type: "inventory_use_on", slot: slot(8782), itemId: 8782, target: { kind: "inventory", slot: slot(1741), itemId: 1741 } });
  h.ticks(f, 3);
  assert.equal(pack.getAmount(10592), 1, "the bongos");
  await talk(840, 120, ["Yes."]);
  assert.deepEqual(at(), [2662, 10396, 0]);

  // The booth, Pescaling Pax, the Icelords and the war plans.
  go(2655, 10408, 0);
  await click(21055, 2655, 10407);
  wait(() => at().join() === "2658,10410,0" && !held(), "the blast door");
  await click(21160, 2671, 10418);
  wait(() => at().join() === "2671,10418,0", "the war room's door");
  h.ticks(f, 2);
  await h.dispatch(f, { type: "move", worldX: 2673, worldY: 10418, modifierFlags: 0, run: false });
  for (let i = 0; i < 90 && !(h.stage(f) === 125 && !held()); i++) h.shown(f) ? await h.continueLine(f) : h.tick(f);
  assert.deepEqual([h.stage(f), ...at()], [125, 2645, 10424, 0]);
  assert.equal(pack.getAmount(SUIT), 0);
  const icelord = h.spawn(f, 852, [2646, 10424, 0]);
  icelord.getCombat().addDamage(player, icelord.getHitpoints());
  icelord.setHitpoints(0);
  icelord.appendDeath();
  wait(() => h.stage(f) === 130, "the Icelord's death");
  go(2640, 10424, 0);
  await click(21167, 2639, 10424);
  wait(() => at()[0] === 2638 && !held(), "the pen's door");
  go(2656, 10423, 0);
  await click(21035, 2657, 10423);
  wait(() => at().join() === "2630,4013,1" && !held(), "the chasm");
  await talk(829, 135);
  assert.equal(h.quest().isComplete(player), true);
  assert.equal(player.getPrivateArea() === null, true);
  assert.equal(retries, 0, "talks had again");
});
