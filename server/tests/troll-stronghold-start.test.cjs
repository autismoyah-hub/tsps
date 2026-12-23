// Run after `yarn build`: node --test tests/troll-stronghold-start.test.cjs
//
// Denulth's start of the quest, against the four public rsprox.com recordings (docs/quests/troll-stronghold/README.md):
// ddea51bff7a64971af5b0ad9cd810bb4 t316-327, eccb0e8991794333b2b680e655c7bfc1 t269-280,
// 13e499ba511e42998cd4ae7c54da083c t7191-7203, 6246aaf50a0b49e09046af97d38ae021 t21732-21746. Real packets, every plugin.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const QUEST_VARP = 317;
const HELP = "Is there anything I can do to help?", PROMISE = "I'll get Godric back!";
const LUMBRIDGE = [3222, 3218, 0];
let core;

before(async () => {
  h.key = "troll_stronghold";
  await h.setup([[2896, 3528]], { definitions: true });
  core = h.core;
});
after(() => h.teardown());

const stages = (f) => f.calls.filter(({ name, args }) => name === "sendConfig" && args[0] === QUEST_VARP).map(({ tick, args }) => [tick, args[1]]);
const started = (f) => f.messages.filter(({ text }) => text.startsWith("You've started"))
  .map(({ tick, text }) => [tick, text.replace(/<[^>]*>/g, "")]);
const lineShown = (f) => h.shown(f)?.text;
/** Talks to Denulth and answers "Yes.": the chat shows the player's offer of help. */
async function sayYes(t, { agility = 99, combat = 99 } = {}) {
  const f = h.actor(t, { at: [2896, 3528, 0], done: ["death_plateau"] });
  f.player.getSkillManager().setMaxLevels(core.Skill.AGILITY, agility);
  f.player.getSkillManager().setCurrentLevel(core.Skill.AGILITY, agility, false);
  for (const skill of [core.Skill.ATTACK, core.Skill.STRENGTH, core.Skill.DEFENCE, core.Skill.HITPOINTS]) {
    f.player.getSkillManager().setMaxLevels(skill, combat);
    f.player.getSkillManager().setCurrentLevel(skill, combat, false);
  }
  const denulth = h.spawn(f, core.NpcIdentifiers.DENULTH, [2896, 3529, 0]);
  await h.talk(f, denulth);
  f.calls.length = f.messages.length = 0;
  for (const pick of ["How goes your fight with the trolls?", "Yes."]) {
    for (let i = 0; i < 12 && h.shown(f)?.who !== "menu"; i++) await h.continueLine(f);
    await h.choose(f, pick);
  }
  assert.equal(lineShown(f), HELP);
  return f;
}

// The recordings show head 614 on this line; the default is sent here (docs/quests/troll-stronghold/README.md).
test("the quest starts with \"I'll get Godric back!\", not with Yes", async (t) => {
  const f = await sayYes(t);
  assert.deepEqual([h.stage(f), stages(f)], [0, []]);
  await h.continueLine(f);
  assert.match(lineShown(f), /^The way to the stronghold is treacherous/);
  assert.deepEqual([h.stage(f), stages(f)], [0, []]);
  await h.continueLine(f);
  assert.equal(lineShown(f), PROMISE);
  assert.deepEqual(stages(f), [[f.tick, 10]]);
  assert.deepEqual(started(f), [[f.tick, "You've started a new quest: Troll Stronghold"]]);
  await h.continueLine(f);
  assert.match(lineShown(f), /^God speed friend!/);
  assert.equal(stages(f).length, 1);
});

test("leaving before that line starts nothing", async (t) => {
  const f = await sayYes(t);
  f.player.moveTo(new core.Location(...LUMBRIDGE));
  f.player.closeInterruptibleInterfaces();
  h.ticks(f, 5);
  assert.deepEqual([h.stage(f), stages(f)], [0, []]);
});

test("leaving after it keeps the quest started", async (t) => {
  const f = await sayYes(t);
  await h.continueLine(f);
  await h.continueLine(f);
  f.player.closeInterruptibleInterfaces();
  h.ticks(f, 3);
  assert.equal(h.stage(f), 10);
});

// The Wiki's Troll Stronghold page: 15 Agility is "not required to start"; its transcript warns the player instead.
const SKILLS = "Before starting this quest, be aware that one or more of your skill levels are lower than what is required to fully complete it.";
for (const [agility, combat, expected] of [
  [14, 99, SKILLS],
  [14, 1, `${SKILLS} Your combat level is also lower than the recommended level of 50.`],
  [15, 1, "Before starting this quest, be aware that your combat level is lower than the recommended level of 50."],
  [15, 99, null],
]) {
  test(`${agility} Agility and combat skills at ${combat}: ${expected ? "a warning, and " : ""}the quest starts`, async (t) => {
    const f = await sayYes(t, { agility, combat });
    assert.deepEqual(f.said.map(({ text }) => text).filter((text) => text.startsWith("Before starting")), expected ? [expected] : []);
    assert.ok(!f.messages.some(({ text }) => text.startsWith("You need")), "no refusal");
    await h.continueLine(f);
    await h.continueLine(f);
    assert.equal(h.stage(f), 10);
  });
}
