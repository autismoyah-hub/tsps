// Run after `yarn build`: node --test tests/death-on-the-isle-scenes.test.cjs
//
// Death on the Isle's scenes tick by tick, as two full runs on normal worlds have them: rsprox.net 1695 (world 367) and
// rsprox.com f56c6e47712843e9a9e87cd26aec2db0 (world 310). Real packets, every plugin, the real transcripts.
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/death-on-the-isle.cjs");
const { h, assert, at, tick, actor, varbit, has } = X;

let core, I;
before(async () => { ({ core, I } = await X.setup()); });
after(h.teardown);

/** Reads on until `text` is on screen. */
async function readUntil(f, text, picks = []) {
  for (let i = 0; i < 200 && !h.shown(f)?.text?.startsWith(text); i++) if (!await X.goOn(f, picks)) tick(f);
  assert.ok(h.shown(f)?.text?.startsWith(text), `"${text}" comes, not "${h.shown(f)?.text}"`);
}
const xp = (f, skill) => f.player.getSkillManager().getExperience(core.Skill[skill]);
/** Ticks on until `done`, and says how many it took. */
function until(f, done, limit = 20) {
  for (let i = 0; i <= limit; i++) { if (done()) return i; tick(f); }
  assert.fail("it never comes");
}

// 1695 t5943-5961, f56c6e47712843e9a9e87cd26aec2db0 the same.
test("the window: a squeeze, then a tick later the move, a chat message and 1 Agility XP, in and out", async (t) => {
  const f = actor(t, { stage: 4, at: [1401, 2966, 0] });
  for (const [to, stage] of [[[1401, 2967, 0], 6], [[1401, 2966, 0], 6]]) {
    const was = xp(f, "AGILITY"), before = f.messages.length, animations = f.animations.length;
    await X.click(X.LOC.WINDOW, [1401, 2967])(f);
    until(f, () => f.animations.length > animations);
    assert.equal(f.animations.at(-1).id, 828);
    assert.equal(f.sounds.at(-1).id, 9527);
    until(f, () => at(f)[1] === to[1], 1);
    assert.deepEqual(at(f), to);
    assert.equal(h.stage(f), stage);
    assert.deepEqual(f.messages.slice(before).map(({ text }) => text), ["It's a tight fit, but you manage to squeeze through the boards covering the window."]);
    assert.equal(xp(f, "AGILITY") - was, 1, "XP");
    tick(f, 2);
    assert.equal(h.shown(f), null, "no box");
    assert.equal(f.player.getPacketSender().getChatboxGroupId(), -1);
  }
});

// 1695 t5950.
test("the wardrobe: the uniform, its sound and a box with both pieces", async (t) => {
  const f = actor(t, { stage: 6, at: [1401, 2968, 0] });
  await X.click(X.LOC.WARDROBE, [1399, 2969])(f);
  until(f, () => h.shown(f)?.text);
  assert.equal(h.shown(f).text, "You steal a uniform from the wardrobe.");
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), 11, "objectbox_double");
  assert.deepEqual([X.pack(f, I.BUTLERS_UNIFORM_3), X.pack(f, I.BUTLERS_UNIFORM_5)], [1, 1]);
  assert.deepEqual(f.sounds.map(({ id }) => id), [9529]);
});

// 1695 t5982-5988, f56c6e47712843e9a9e87cd26aec2db0 t431-439.
test("Adala heads inside: her box shows through the fade, and Patzi goes on after it", async (t) => {
  const f = actor(t, { stage: 6, items: X.UNIFORM });
  await X.talkTo("ADALA")(f);
  await readUntil(f, "Just good fortune.");
  await X.send(f, X.packetFor(f));
  until(f, () => X.chatbox(f) === 229, 1);
  const from = f.tick;
  assert.deepEqual(X.watch(f, 4).map(([, stage, , , box, ready]) => [stage, box, ready]),
    [[6, 229, false], [6, 229, false], [6, 229, false], [8, 229, false], [8, 229, true]]);
  assert.equal(h.shown(f).text, "Adala heads inside.");
  assert.deepEqual(X.fadesSince(f, from), [[0, "out"], [4, "in"]]);
  await X.proceed(f);
  assert.equal(h.shown(f).text, "Oh, she's in a rush, isn't she?");
  await readUntil(f, "I'll bet Adala went through it.");
  await X.proceed(f);
  assert.equal(h.stage(f), 10);
});
