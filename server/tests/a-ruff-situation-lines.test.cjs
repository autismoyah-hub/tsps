// Run after `yarn build`: node --test tests/a-ruff-situation-lines.test.cjs
//
// The whole quest with real clicks, every plugin and the real transcripts: every chat box the client gets, against the recorded run.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/a-ruff-situation.cjs");
const RECORDED = require("./helpers/a-ruff-situation-lines.cjs");
const { h, actor, click, clickLoc, combine, choose, goOn, until, follow, go, beat, own, tick, varbit, pack } = X;
let I;

before(async () => { ({ I } = await X.setup()); });
after(h.teardown);
const quiet = (f) => !h.shown(f);
const stage = (value) => (f) => h.stage(f) === value;

async function play(f) {
  await click(f, 16486);
  await until(f, stage(10), ["Yes."]);
  await until(f, quiet);
  go(f, X.GERTRUDE);
  await click(f, h.spawn(f, 3500, [3152, 3413, 0]));
  await until(f, (it) => stage(15)(it) && quiet(it), ["Ask about lost dogs."]);
  go(f, [3179, 3426, 0]);
  await click(f, 16504);
  await until(f, (it) => stage(20)(it) && quiet(it));
  await click(f, 16504);
  await until(f, quiet);
  follow(f, 25);
  go(f, [3196, 3414, 0]);
  for (const [id, tile] of [[62489, [3195, 3413]], [62486, [3197, 3413]]]) {
    await clickLoc(f, id, tile);
    await until(f, quiet);
  }
  await clickLoc(f, 62483, [3195, 3416]);
  await until(f, (it) => stage(35)(it) && quiet(it));
  follow(f, 40);
  await until(f, (it) => stage(55)(it) && quiet(it));
  go(f, X.GOBLINS);
  await click(f, 16523);
  await until(f, (it) => stage(60)(it) && quiet(it));
  for (const id of [I.GRAIN, I.BEAR_FUR, I.NEEDLE, I.THREAD]) f.player.getInventory().adds(id, 1);
  await combine(f, I.GRAIN, I.BEAR_FUR);
  await until(f, (it) => stage(65)(it) && quiet(it), ["Yes."]);
  await click(f, 16523);
  await until(f, stage(75));
  await click(f, 16504);
  await until(f, (it) => stage(80)(it) && quiet(it));
  follow(f, 85);
  await until(f, stage(90));
  beat(f, 16527);
  beat(f, 16528);
  await until(f, stage(120));
}

test("every box of the quest is the recorded one: interface, head, animation, name and words", async (t) => {
  const f = actor(t);
  await play(f);
  const shown = f.boxes.filter(([, , , , words]) => words);
  // The box a line is held in first is the same one again, with its continue.
  const said = shown.filter((row, i) => !(i && shown[i - 1].join() === row.join()));
  for (const [i, row] of RECORDED.entries()) assert.deepEqual(said[i], row, `box ${i}`);
  assert.equal(said.length, RECORDED.length);
});

test("the stages, the pack and the scroll of a whole run", async (t) => {
  const f = actor(t);
  await play(f);
  const stages = f.log.filter(([, kind, id]) => kind === "varbit" && id === X.STAGE).map(([, , , value]) => value);
  assert.deepEqual([...new Set(stages)], [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 66, 70, 75, 80, 85, 90, 95, 100, 105, 110, 115, 120]);
  assert.deepEqual([I.NEEDLE, I.THREAD, I.GRAIN, I.BEAR_FUR, I.STUFFED_DOG, ...X.PUPPIES()].map((id) => pack(f, id)), [1, 1, 0, 0, 0, 0, 0, 0]);
  assert.equal(varbit(f, 15899), 0, "no longer on the hunt");
  assert.equal(varbit(f, 15911), 1, "Talia's introduction was heard");
  assert.equal(f.player.getInterfaceId(), 153, "the completion scroll");
  assert.deepEqual(f.log.filter(([, kind]) => kind === "jingle").map((row) => row.slice(2)), [[154, 5869]]);
  // The scroll and its rewards come six ticks after the last line is continued and the stage's varbit (669f0e7b t3473, t3479).
  const done = f.log.find(([, kind, id, value]) => kind === "varbit" && id === X.STAGE && value === 120)[0];
  assert.equal(f.log.find(([, kind, id]) => kind === "interface" && id === 153)[0] - done, 6);
});
