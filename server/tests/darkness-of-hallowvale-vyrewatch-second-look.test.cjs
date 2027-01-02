// Run after `yarn build`: node --test tests/darkness-of-hallowvale-vyrewatch-second-look.test.cjs
//
// Second look at 5b11ef02a7. Every test fails there. The places and ticks are the recordings' own; clicks are client bytes.
const assert = require("node:assert/strict");
const { after, before, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { STAGE, VARBIT, VARS_ATTRIBUTE, SAVE_VERSION_ATTRIBUTE, impliedVarbits } = require("../plugins/quests/hallowvale/State.DarknessOfHallowvale");
const { AreaManager } = require("../dist/game/model/areas/AreaManager");
const { decodeClientPackets } = require("../dist/net/protocol/ClientProtocol");

before(() => h.setup([[3607, 3199], [3623, 3224], [3629, 3244], [3222, 3218]], { definitions: true }));
after(() => h.teardown());

const u8 = (v) => (v & 255).toString(16).padStart(2, "0");
const le = (v) => u8(v) + u8(v >> 8), leAdd = (v) => u8(v >> 8) + u8(v + 128), beAdd = (v) => u8(v + 128) + u8(v >> 8);
const int = (v) => (v >>> 0).toString(16).padStart(8, "0");
const frame = {
  object: (id, x, y) => `60${beAdd(x)}${le(y)}00${leAdd(id)}`, // the object's first option
  proceed: (group) => `3e${leAdd(0xffff)}${int((group << 16) | 5)}`,
  choose: (n) => `3e${leAdd(n)}${int((219 << 16) | 1)}`,
};
const send = (f, hex) => f.connection.dispatch(decodeClientPackets(Buffer.from(hex, "hex")));
const at = (f) => { const l = f.player.getLocation(); return [l.getX(), l.getY(), l.getZ()]; };
const varbit = (f, id) => f.player.getPacketSender().getVarbit(id);
const text = (f) => h.shown(f)?.text ?? null;
function dice(value, fn) { const random = Math.random; Math.random = () => value; try { return fn(); } finally { Math.random = random; } }

/** A player beside the 3x3 of a flying vyrewatch (its south-west tile is `vyre`), up to the question. */
function asked(t, where, vyre, done = []) {
  h.key = "darkness_of_hallowvale";
  const stage = STAGE.COMPLETE;
  const f = h.actor(t, { at: where, stage, done, attributes: { [SAVE_VERSION_ATTRIBUTE]: 1, [VARS_ATTRIBUTE]: impliedVarbits(stage) } });
  const skills = f.player.getSkillManager(), { THIEVING } = h.core.Skill;
  skills.setMaxLevels(THIEVING, 99);
  skills.setCurrentLevel(THIEVING, 99, false);
  f.npc = h.spawn(f, 3730, vyre);
  dice(0, () => { AreaManager.process(f.player); AreaManager.process(f.player); });
  for (let i = 0; i < 20 && h.shown(f)?.who !== "menu"; i++) h.tick(f);
  assert.equal(h.shown(f)?.who, "menu");
  return f;
}

test("rsprox.net 395 t9646-9670: a distraction that works ends seven tiles from the vyre, with its message and 2580 = 2", async (t) => {
  const f = asked(t, [3607, 3199, 0], [3607, 3196, 0]);
  const random = Math.random;
  Math.random = () => 0; // fooled
  try { await send(f, frame.choose(3)); h.tick(f); } finally { Math.random = random; }
  await send(f, frame.proceed(217));
  h.tick(f);
  h.ticks(f, 5); // t9665 -> t9670
  assert.equal(at(f)[1], 3203, "where the recording's player is too");
  assert.equal(f.messages.at(-1)?.text, "You manage to distract the vampyre and sneak away.");
  assert.equal(varbit(f, VARBIT.VAMP_HASSLE), 2);
});

for (const [name, where, vyre, door] of [
  ["rsprox.com 712c716e t1613-1614", [3623, 3224, 0], [3624, 3224, 0], [18057, 3625, 3223]],
  ["rsprox.com 71a7dfc3 t5300", [3629, 3244, 0], [3627, 3245, 0], [17600, 3628, 3250]],
]) {
  test(`${name}: a door clicked on the question is answered as a walk click is, and nobody moves`, async (t) => {
    const f = asked(t, where, vyre);
    await send(f, frame.object(...door));
    h.tick(f);
    assert.deepEqual(at(f), where, "the player stays");
    assert.match(String(text(f)), /^Hey, food sack, what's the rush\?/, "in the click's own tick");
    assert.equal(varbit(f, VARBIT.IGNORE_COUNT), 1);
  });
}

test("a ladder at hand is no way out of the question: nobody climbs away from the vyre (the same click)", async (t) => {
  const f = asked(t, [3623, 3218, 0], [3623, 3219, 0]);
  await send(f, frame.object(17974, 3622, 3218));
  h.ticks(f, 3);
  assert.deepEqual(at(f), [3623, 3218, 0]);
  assert.match(String(text(f)), /^Hey, food sack/);
});

/** The distraction taken, its line clicked, and the run: 8 ticks on the player is free. */
async function escaped(f, where) {
  const random = Math.random;
  let calls = 0;
  Math.random = () => (calls++ === 0 ? 0 : random()); // fooled; every later roll is a real one
  try {
    await send(f, frame.choose(3));
    h.tick(f);
    await send(f, frame.proceed(217));
    h.tick(f);
    h.ticks(f, 6);
  } finally { Math.random = random; }
  const [x, y] = at(f);
  return [x - where[0], y - where[1]];
}

test("rsprox.net 395 t1791-1796, 401 t5362-5367, 395 t9665-9670: an escape is no fixed line away from the vyre", async (t) => {
  // Live's six: -4,-2 (past the vyre), -4,+1, +1,+4, +4,0, 0,+4 and -3,+4: always four tiles, four times off the eight straight lines.
  const ends = new Set();
  for (let i = 0; i < 12; i++) {
    const where = [3597, 3186, 0];
    const f = asked(t, where, [3595, 3183, 0]);
    const moved = await escaped(f, where);
    assert.equal(Math.max(...moved.map(Math.abs)), 4);
    ends.add(moved.join());
    h.leave(f);
  }
  assert.ok(ends.size > 1, `twelve escapes, one end: ${[...ends].join(" ")}`);
});

test("rsprox.net 395 t9670-9986: the time left alone does not run out under an open chatbox", async (t) => {
  const f = asked(t, [3597, 3186, 0], [3595, 3183, 0]);
  await escaped(f, [3597, 3186]);
  for (let i = 0; i < 5 && varbit(f, VARBIT.VAMP_HASSLE) !== 2; i++) h.tick(f);
  assert.equal(varbit(f, VARBIT.VAMP_HASSLE), 2);
  h.ticks(f, 251); // t9921: a citizen's menu opens
  h.core.MultiChatboxPrompt.showPrompt("second-look", f.player, "Select an option", ["What do you do here?", () => {}, "Okay, thanks.", () => {}]);
  assert.equal(h.shown(f)?.who, "menu");
  h.ticks(f, 60);
  assert.equal(h.shown(f)?.who, "menu", "still open");
  assert.equal(varbit(f, VARBIT.VAMP_HASSLE), 2, "t9981, 311 ticks on");
});

test("rsprox.com 0df91603 t3625-4225: the rest ends 600 ticks after the bite for a player who spent 277 of them in the town", async (t) => {
  const f = asked(t, [3597, 3186, 0], [3595, 3183, 0]);
  await send(f, frame.choose(1));
  for (let i = 0; i < 20 && varbit(f, VARBIT.VAMP_HASSLE) !== 2; i++) h.tick(f);
  assert.equal(varbit(f, VARBIT.VAMP_HASSLE), 2);
  const stay = (ticks, where) => dice(0.99, () => { // 0.99: nobody is noticed
    if (where) f.player.moveTo(new h.core.Location(...where));
    h.ticks(f, ticks);
  });
  stay(275); // t3900: down to the hideout
  assert.equal(varbit(f, VARBIT.VAMP_HASSLE), 2);
  stay(323, [3222, 3218, 0]); // t4223: back
  assert.equal(varbit(f, VARBIT.VAMP_HASSLE), 2, "not while away");
  stay(3, [3607, 3199, 0]);
  assert.equal(varbit(f, VARBIT.VAMP_HASSLE), 0);
});

test("rsprox.net 395 t1790, 401 t5356: 2582 is back to 0 in the tick a distraction is picked", async (t) => {
  const f = asked(t, [3597, 3186, 0], [3595, 3183, 0]);
  await dice(0, () => send(f, frame.choose(3)));
  h.ticks(f, 3); // main sets it a tick later
  assert.equal(varbit(f, VARBIT.CHAT_VALUE), 0);
});

test("rsprox.net 401 t5348, 395 t1781: after A Taste of Hope the question has the fight, third of four", (t) => {
  const f = asked(t, [3597, 3186, 0], [3595, 3183, 0], ["taste_of_hope"]);
  assert.match(JSON.stringify(h.shown(f)), /Fight to the death/);
});

test("rsprox.net 401 t5885: after Sins of the Father a Talk-to offers the fight, second of three", async (t) => {
  h.key = "darkness_of_hallowvale";
  const stage = STAGE.COMPLETE;
  const f = h.actor(t, { at: [3597, 3186, 0], stage, done: ["taste_of_hope", "sins_of_the_father"], attributes: { [SAVE_VERSION_ATTRIBUTE]: 1, [VARS_ATTRIBUTE]: impliedVarbits(stage) } });
  const npc = h.spawn(f, 3730, [3595, 3183, 0]);
  const said = await dice(0.99, () => h.converse(f, () => h.talk(f, npc))); // 0.99: nobody is noticed
  assert.match(said.at(-1) ?? "", /Let's fight, you evil bloodsucker!/, JSON.stringify(said));
});
