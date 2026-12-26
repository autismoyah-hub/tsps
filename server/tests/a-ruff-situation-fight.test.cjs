// Run after `yarn build`: node --test tests/a-ruff-situation-fight.test.cjs
//
// The outlaws' fight as both recordings have it (669f0e7b t3164-3238, 88801563 t1483-1525).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/a-ruff-situation.cjs");
const { h, each, actor, own, owned, spot, tick, until, says, goOn, beat, varbit, click, text, logout, free, LUMBRIDGE } = X;
const FIRST = 16527, SECOND = 16528, DOG = 16530, PUPPY = 16533;
const PLEAS = ["Stop it!", "Come on, I don't want to attack a dog.", "Why did I give up my firemaking apprenticeship for this!", "Get off me!",
  "Can I get a hand over here?", "Leave me alone!"];
let core;

before(async () => { ({ core } = await X.setup()); });
after(h.teardown);

/** At the camp as the light comes back: tick 0 is the one the four of them are there on. */
async function fighting(t, options) {
  const f = actor(t, { stage: 85, at: X.CAMP, ...options });
  await click(f, 16504, 1, 0);
  await until(f, says("You'll 'av to take 'em from us."));
  await goOn(f);
  tick(f, 2);
  assert.equal(h.stage(f), 90);
  return f;
}
/** The outlaws' own combat, as World.process has it. */
const live = (f, count) => { for (let i = 0; i < count; i++) { tick(f); for (const id of [FIRST, SECOND]) own(f, id)?.process(); } };
const said = (f, id, from) => f.log.filter(([at, kind, who]) => at >= from && kind === "say" && who === id).map(([at, , , words]) => [at - from, words]);

test("the four of them, her growl, a bark every six ticks, and the second outlaw's answer two ticks after each", async (t) => {
  const f = await fighting(t), zero = f.tick;
  assert.deepEqual([FIRST, SECOND, DOG, PUPPY].map((id) => spot(own(f, id))), [[3136, 3475], [3135, 3475], [3135, 3471], [3137, 3476]]);
  const second = own(f, SECOND);
  const worst = [];
  for (let i = 0; i < 33; i++) { live(f, 1); worst.push(second.getHitpoints()); }
  assert.deepEqual(said(f, DOG, zero), [[1, "Grrr"], [6, "Bark bark"], [12, "Bark bark"], [18, "Bark bark"], [24, "Bark bark"], [30, "Bark bark"]]);
  const answers = said(f, SECOND, zero);
  assert.deepEqual(answers.map(([at]) => at), [8, 14, 20, 26, 32]);
  assert.ok(answers.every(([, words]) => PLEAS.includes(words)));
  assert.deepEqual(spot(own(f, DOG)), [3135, 3474], "she stands before him");
  assert.deepEqual(spot(second), [3135, 3475], "he stays where he is");
  assert.ok(Math.min(...worst) >= 18, `bitten for ${20 - Math.min(...worst)} at most`);
  assert.deepEqual([own(f, FIRST).getMaxHitpoints(), second.getMaxHitpoints()], [20, 20]);
  assert.equal(own(f, FIRST).getCombat().getTarget(), f.player, "the first outlaw is the player's to fight");
  assert.deepEqual(f.log.filter(([at, kind, id]) => at >= zero && kind === "synth" && id === 12127).map(([at]) => at - zero), [1]);
});

test("the second outlaw is let be once the player turns on him, and she goes on barking", async (t) => {
  const f = await fighting(t);
  beat(f, FIRST);
  await X.send(f, { type: "npc_option", index: own(f, SECOND).getIndex(), clickType: 2 });
  live(f, 2);
  const from = f.tick;
  live(f, 24);
  assert.equal(said(f, SECOND, from).length, 0);
  assert.equal(said(f, DOG, from).filter(([, words]) => words === "Bark bark").length, 4);
});

test("the outlaws' swings and parries are the recorded ones", () => {
  for (const id of [FIRST, SECOND]) {
    const definition = core.NpcDefinition.forId(id);
    assert.deepEqual([definition.getAttackAnim(), definition.getDefenceAnim(), definition.getDeathAnim()], [390, 388, 836]);
  }
});

test("both beaten, in either order and whatever gets the kill: the scene begins as the last one's body goes", async () => {
  for (const order of [[FIRST, SECOND], [SECOND, FIRST]]) await each(async (t) => {
    const f = await fighting(t);
    // No one has hit either: no killer to credit, as with a ring of recoil.
    beat(f, order[0]);
    tick(f, 10);
    assert.equal(h.stage(f), 90);
    assert.equal(varbit(f, X.BUSY), 0, "one is not enough");
    own(f, order[1]).setHitpoints(0);
    for (let i = 0; i < 12 && own(f, order[1]); i++) tick(f);
    tick(f);
    assert.equal(varbit(f, X.BUSY), 1);
    tick(f, 3);
    assert.equal(h.stage(f), 95);
    assert.deepEqual([own(f, FIRST), own(f, SECOND)], [undefined, undefined]);
    await until(f, says("Are you okay, little guy?"));
  });
});

test("one beaten stays beaten through a login, and one killed as the player leaves is not fought again", async (t) => {
  const f = await fighting(t);
  beat(f, FIRST);
  logout(f);
  assert.equal(owned(f).length, 0);
  f.player.setRegistered(true);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  tick(f, 2);
  assert.equal(own(f, FIRST), undefined);
  assert.ok(own(f, SECOND) && own(f, DOG) && own(f, PUPPY));
});

test("a player who is dead or gone as the last outlaw falls has the rest from the dog at the camp", async () => {
  for (const [way, leave] of Object.entries(X.AWAY)) await each(async (t) => {
    const f = await fighting(t);
    beat(f, FIRST);
    own(f, SECOND).setHitpoints(0);
    tick(f, 1);
    await leave(f);
    tick(f, 16);
    free(f, way);
    if (h.stage(f) === 105) return;
    assert.equal(h.stage(f), 95, way);
    assert.deepEqual(spot(own(f, 16504)), [3136, 3467], way);
    if (way === "a death") return;
    X.go(f, X.CAMP);
    await click(f, 16504, 1, 0);
    await until(f, says("Are you okay, little guy?"));
  });
});

test("the fight's four go with a logout", async (t) => {
  const f = await fighting(t);
  tick(f, 7);
  logout(f);
  tick(f, 8);
  assert.equal(owned(f).length, 0);
  assert.equal(text(f), null);
  assert.ok(LUMBRIDGE);
});
