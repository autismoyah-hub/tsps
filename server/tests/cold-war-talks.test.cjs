// Run after `yarn build`: node --test tests/cold-war-talks.test.cjs
// Cold War's talks from their first box to their last as the recordings have them: who speaks, the words and the head's chat
// animation, read from the packets. data/cold-war-recorded-talks.json is cut from rsprox.com recordings by tick, apart from the
// plugin's own data/lines.json. Real players, packets, dialogue and plugins.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const { h, setup, ready, play, PLAYED } = require("./helpers/cold-war.cjs");
const TALKS = new Map(require("./data/cold-war-recorded-talks.json").map((talk) => [talk.name, talk]));

before(setup);
after(() => h.teardown());

/** Larry tells one of two stories as they board; the recordings have each once with the same head (A t1488, 6ea42b7d t4772). */
const STORIES = ["On the way I'll tell you the 42 ways penguins can torture you using a feather...",
  "On the way I'll tell you how I learned to teleport. Well, this one time I got stuck in a wall..."];

for (const [name, { boxes, from }] of TALKS) {
  test(`${name}: every box, its words and its head as recorded`, async (t) => {
    const how = PLAYED[name];
    const f = await ready(t, how);
    const said = await play(f, how.start, how.picks);
    // Ours: "No.", to stay for the check instead of leaving.
    if (how.last) assert.equal(said.pop()[2], how.last);
    if (how.story) {
      assert.ok(STORIES.includes(said.at(-1)[2]));
      assert.equal(f.heads.at(-1), 828, "the head of Larry at Rellekka, as recorded");
      said.at(-1)[2] = boxes.at(-1)[2];
    }
    assert.deepEqual(said, boxes, from);
  });
}

test("a recorded talk is played for every fixture", () => {
  assert.deepEqual([...TALKS.keys()].filter((name) => !PLAYED[name]), []);
});
