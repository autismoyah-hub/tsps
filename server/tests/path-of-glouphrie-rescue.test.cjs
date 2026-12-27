"use strict";

/** The Path of Glouphrie: the guards, their trap and Hazelmere's rescue follow the last bird's death, as rsprox.net 1694 times them (4255 to 4399). */
const { after, before, test } = require("node:test");
const assert = require("node:assert/strict");
const h = require("./quest-capture-harness.cjs");
const s = require("./helpers/path-of-glouphrie-scenes.cjs");
const { refusesTeleports } = require("./helpers/eyes-of-glouphrie-teleports.cjs");

const BIRDS = [12499, 12500, 12501], AT = [1512, 4318, 1], HOUSE = [2677, 3086, 1];
const LAMPS = [28587, 28588, 28589, 28590];
const G21 = "Terrorbird Guard 21", G72 = "Terrorbird Guard 72", HAZELMERE = "Hazelmere";
const GUARDS = [
  [G21, "So, how did you get", 8], [G72, "I think it's a punishment", 6824], [G21, "What for?", 8], [G72, "I fell asleep", 6824],
  [G21, "You fell asleep?", 9], [G72, "I dunno, maybe I'm defective.", 6824], [G21, "Outside?!", 9], [G21, "Still, at least you got", 7],
  [G72, "You'd have thought the masters", 6824], [G21, "You'd think so", 8], [G72, "True.", 8], [G72, "Wait! Did you hear", 9],
  [G21, "Calm down", 8], [G72, "There's someone outside!", 9], [G21, "Press the red button! Quickly!", 9], [G72, "They told us to never", 9],
  [G21, "Unless it's an emergency!", 9], [G72, "Don't panic!", 9], [G21, "I'm not panicking", 9],
];
const TRAP = [
  ["PLAYER", "This might be a problem...", 575], ["PLAYER", "Yup, that's a problem!", 571], ["PLAYER", "Oh good. Now I'm stuck!", 571],
  ["PLAYER", "Gas as well? Wonderful!", 571], ["PLAYER", "Feeling dizzy...", 575], ["PLAYER", "This is it.", 13967],
  ["PLAYER", "Help! Someone", 13967], [HAZELMERE, "What are you doing, stupid human?", 13982],
  ["PLAYER", "Are you Death?", 13967], [HAZELMERE, "You're not dead yet", 13982], ["PLAYER", "Hazelmere?", 13967],
];
const SAVED = [
  [HAZELMERE, "Pull yourself together!", 588], [HAZELMERE, "Argento's last gift", 589], ["PLAYER", "Wow, that's some trick!", 571],
  [HAZELMERE, "Megal!", 571], [HAZELMERE, "It seems I have made my choice.", 588], ["PLAYER", "What did you say?", 571],
  [HAZELMERE, "Nothing you need to worry about", 589],
];

h.key = "the_path_of_glouphrie";
before(() => h.setup([[1512, 4318], [1392, 4383], [2677, 3086]], { definitions: true }));
after(() => h.teardown());

const kill = (f, npc) => h.PM.emitNpcDeath({ npc, killer: f.player });
/** In the depths with every bird dead: the scene starts on that tick. */
function lastBird(t) {
  const f = h.actor(t, { at: AT, stage: 44, done: ["tree_gnome_village"], attributes: { "the-path-of-glouphrie:migration": 2 } });
  h.ticks(f, 2);
  const birds = [...h.core.World.getNpcs()].filter((npc) => npc?.getOwner?.() === f.player && BIRDS.includes(npc.getId()));
  assert.equal(birds.length, 3);
  s.watch(f);
  kill(f, birds[0]);
  kill(f, birds[1]);
  h.ticks(f, 3);
  assert.deepEqual([h.stage(f), f.player.getPrivateArea()], [44, null]);
  kill(f, birds[2]);
  f.start = f.tick;
  assert.equal(h.stage(f), 46);
  return f;
}

test("the last bird's death plays the guards, the trap and the rescue, tick for tick", async (t) => {
  const f = lastBird(t);
  assert.deepEqual(await s.play(f, GUARDS), [6, ...Array(18).fill(0)]); // 4261
  assert.deepEqual(await s.play(f, TRAP), [6, 4, 6, 7, 0, 3, 0, 0, 0, 0, 0]); // 4281 to 4287, 4288 to 4292, 4293 to 4299, 4303 to 4310, 4314 to 4317
  assert.deepEqual(await s.play(f, SAVED), [7, 3, 4, 5, 0, 0, 3]); // 4328 to 4335, 4337 to 4340, 4343 to 4347, 4349 to 4354, 4357 to 4360
  const last = f.tick;
  while (h.stage(f) === 46 && f.tick < last + 30) h.tick(f);
  assert.equal(f.tick - last, 5, "48 as they go (4361 to 4366)");
  h.ticks(f, 4);
  assert.deepEqual(s.where(f.player), HOUSE);
  h.ticks(f, 2);
  assert.deepEqual([s.varbit(f, s.CUTSCENE), f.player.getMovementQueue().isMovementBlocked()], [0, false]);
  s.until(f, "Phew, that was a close one!");
  assert.equal(f.tick - last, 13, "4374");
});

test("the cameras, the cast and the player's steps", async (t) => {
  const f = lastBird(t);
  await s.play(f, GUARDS);
  assert.ok(s.cast(f, 12484) && s.cast(f, 12485), "the guards panic");
  await s.play(f, TRAP.slice(0, 2));
  s.until(f, "Oh good.");
  assert.deepEqual([s.where(f.player), s.where(s.cast(f, 12484))], [[1386, 4383, 1], [1399, 4382, 1]]);
  await s.play(f, [...TRAP.slice(2), SAVED[0]]);
  assert.deepEqual(s.where(s.cast(f, 12473)), [1385, 4383, 1]);
  assert.deepEqual(s.sent(f, f.start, "move").map(([, ...what]) => what), [
    ["move", 1392, 4381, 420], ["move", 1390, 4383, 700], ["move", 1395, 4383, 500], ["move", 1389, 4389, 300], ["move", 1387, 4389, 400],
  ]);
  assert.deepEqual(f.cut.filter(([, kind]) => kind === "loc").map(([, , ...what]) => what), [[49762, 10431], [49762, 10431], [49680, 10493], [49680, 10493]]);
});

test("Hazelmere's talk ends the quest with the four lamps", async (t) => {
  const f = lastBird(t);
  await s.play(f, [...GUARDS, ...TRAP, ...SAVED]);
  s.until(f, "Phew, that was a close one!");
  await h.converse(f, () => {});
  assert.equal(h.stage(f), 50);
  assert.deepEqual(LAMPS.map((id) => f.player.getInventory().getAmount(id)), [1, 1, 1, 1]);
});

test("a player who leaves his house before the end of that talk hears it again from him", async (t) => {
  const f = lastBird(t);
  await s.play(f, [...GUARDS, ...TRAP, ...SAVED]);
  s.until(f, "Phew, that was a close one!");
  f.player.moveTo(new h.core.Location(3222, 3218, 0));
  h.ticks(f, 3);
  await h.continueLine(f);
  h.ticks(f, 3);
  assert.equal(h.stage(f), 48);
  f.player.moveTo(new h.core.Location(...HOUSE));
  h.ticks(f, 3);
  const said = await h.converse(f, () => h.talk(f, h.spawn(f, 1422, [2678, 3086, 1])));
  assert.ok(said.some((line) => line.includes("Consider it a thank you for helping that spirit tree.")), said[0]);
  assert.equal(h.stage(f), 50);
});

for (const way of s.WAYS_OUT) for (const [when, lines] of [["among the guards", GUARDS.slice(0, 2)], ["in the tar", [...GUARDS, ...TRAP.slice(0, 3)]]]) {
  test(`${way} ${when} lets the player go, and the door shows it again`, async (t) => {
    const f = lastBird(t);
    await s.play(f, lines);
    s.takeOut(f, way);
    assert.equal(h.stage(f), 46);
    f.player.moveTo(new h.core.Location(1520, 4319, 1));
    h.ticks(f, 3);
    await h.clickObject(f, 49909, [1521, 4319]);
    s.until(f, "So, how did you get");
  });
}

test("a player who is not in the depths when the last bird dies is left where they are", (t) => {
  const f = h.actor(t, { at: AT, stage: 44, done: ["tree_gnome_village"], attributes: { "the-path-of-glouphrie:migration": 2 } });
  h.ticks(f, 2);
  const birds = [...h.core.World.getNpcs()].filter((npc) => npc?.getOwner?.() === f.player && BIRDS.includes(npc.getId()));
  f.player.moveTo(new h.core.Location(3222, 3218, 0));
  h.ticks(f, 2);
  for (const bird of birds) kill(f, bird);
  h.ticks(f, 10);
  assert.deepEqual([h.stage(f), s.where(f.player)], [46, [3222, 3218, 0]]);
  s.assertFree(f);
});

test("another feature's box over a line of the scene is that box's: its Continue does not move the scene on, and the line comes back", async (t) => {
  const f = lastBird(t);
  await s.play(f, GUARDS.slice(0, 1));
  s.until(f, GUARDS[1][1]);
  for (const wait of [0, 2]) {
    h.core.StatementDialogue.send(f.player, "Somebody else's box.");
    h.ticks(f, wait);
    assert.equal(f.player.getPacketSender().getChatboxGroupId(), 229);
    await h.continueLine(f);
    h.ticks(f, 2);
    s.until(f, GUARDS[1][1]);
    assert.equal(f.player.getPacketSender().getChatboxGroupId(), 231);
  }
  await s.play(f, GUARDS.slice(1, 3));
});

for (const [how, leave] of [
  ["teleporting away", (f) => h.core.TeleportHandler.teleport(f.player, new h.core.Location(3222, 3218, 0), h.core.TeleportType.NORMAL, false)],
  ["dying", (f) => { f.player.setHitpoints(0); f.player.appendDeath(); }],
]) test(`a player who is ${how} as the last bird dies is not taken into the scene`, (t) => {
  const f = h.actor(t, { at: AT, stage: 44, done: ["tree_gnome_village"], attributes: { "the-path-of-glouphrie:migration": 2 } });
  h.ticks(f, 2);
  const birds = [...h.core.World.getNpcs()].filter((npc) => npc?.getOwner?.() === f.player && BIRDS.includes(npc.getId()));
  leave(f);
  for (const bird of birds) kill(f, bird);
  assert.deepEqual([h.stage(f), f.player.getPrivateArea(), s.varbit(f, s.CUTSCENE)], [46, null, 0]);
  h.ticks(f, 12);
  assert.deepEqual([h.stage(f), f.player.getPrivateArea(), s.varbit(f, s.CUTSCENE)], [46, null, 0]);
  f.player.setHitpoints(10);
});

test("teleports are refused, and a logout is saved in the depths with the door to look through", async (t) => {
  const f = lastBird(t);
  await s.play(f, GUARDS.slice(0, 1));
  await refusesTeleports(f, h.tick);
  assert.deepEqual([s.logOut(f), h.stage(f)], [AT, 46]);
});
