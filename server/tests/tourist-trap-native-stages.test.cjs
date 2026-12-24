// Run after `yarn build`: node --test tests/tourist-trap-native-stages.test.cjs
//
// desertrescue (varp 197) as five live playthroughs send it (rsprox 923978 ticks 4245-7081; 970705, 970707, 923641, 970021).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { Stage } = require("../plugins/quests/touristtrap/Stages.TouristTrap");

const VARP = 197;

before(async () => {
  h.key = "the_tourist_trap";
  await h.setup([[3274, 3028]]);
});
after(() => h.teardown());

test("each saved stage is live's value", (t) => {
  const f = h.actor(t, { at: [3274, 3026, 0], done: [] });
  const sent = () => f.calls.findLast((c) => c.name === "sendConfig" && c.args[0] === VARP)?.args[1];
  const stages = Object.values(Stage).sort((a, b) => a - b);
  assert.deepEqual(stages.map((stage) => { h.quest().setStage(f.player, stage); return sent(); }), stages);
});
