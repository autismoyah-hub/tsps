// Run after `yarn build`: node --test tests/a-ruff-situation-login.test.cjs
//
// Saves of the quest: old ones, one made in a scene or on a walk (taken up again once the game is on screen, not before), and lost puppies.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/a-ruff-situation.cjs");
const { h, each, actor, own, spot, tick, until, says, pack, varbit, logout, free, text } = X;
const VERSION = "a-ruff-situation:stage-version";
let I, core;

before(async () => { ({ I, core } = await X.setup()); });
after(h.teardown);
const api = () => h.PM.createApi("RuffLogin");
const bootstrap = (f) => api().emitCustomEvent("player:bootstrap-complete", { player: f.player });
const play = (f) => X.send(f, { type: "widget_action", widgetId: (378 << 16) | 72, groupId: 378, childId: 72, buttonNum: 1, slot: -1, itemId: -1 });
const settle = async (f) => { await Promise.resolve(); tick(f); };

test("an old completed save is complete, and not rewarded again", (t) => {
  const f = actor(t), crafting = () => f.player.getSkillManager().getExperience(core.Skill.CRAFTING), before_ = crafting();
  for (const [key, value] of Object.entries({ "quest.a_ruff_situation.stage": 10, [VERSION]: 0, "quest.points": 9 })) f.player.setAttribute(key, value);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  assert.deepEqual([h.stage(f), f.player.getAttribute("quest.points"), crafting()], [120, 9, before_]);
});

/** Stage -> what is taken up at the login: the scene's first line, or the dog walking. */
const RESUMED = { 40: "Grrrrr...", 85: "Look what we got 'ere.", 95: "Are you okay, little guy?" };
for (const [stage, words] of Object.entries(RESUMED)) {
  test(`stage ${stage}: the scene waits for the welcome screen's Play, then plays from its start`, async (t) => {
    const f = actor(t, { stage: Number(stage), at: X.CAMP });
    bootstrap(f);
    await settle(f);
    tick(f, 10);
    assert.equal(varbit(f, X.BUSY), 0, "nothing behind the welcome screen");
    await play(f);
    await settle(f);
    assert.equal(varbit(f, X.BUSY), 1);
    await until(f, says(words));
  });
}

test("a mobile client has no welcome screen, and a logout first leaves nothing to take up", async () => {
  await each(async (t) => {
    const f = actor(t, { stage: 85, at: X.CAMP, attributes: { "mobile-client": true } });
    bootstrap(f);
    await settle(f);
    await until(f, says(RESUMED[85]));
  });
  await each(async (t) => {
    const f = actor(t, { stage: 85, at: X.CAMP, attributes: { "mobile-client": true } });
    bootstrap(f);
    logout(f);
    await Promise.resolve();
    tick(f, 10);
    assert.equal(varbit(f, X.BUSY), 0);
    free(f, "logged out");
  });
});

test("a walk goes on from its start after a login", async (t) => {
  for (const [stage, tile, at] of [[20, [3180, 3419], X.BANK], [35, [3198, 3421], X.DEN], [80, [3129, 3441], X.GOBLINS]]) {
    const f = actor(t, { stage, at });
    await play(f);
    await settle(f);
    tick(f, 14);
    assert.deepEqual(spot(own(f, 16504)), tile, `stage ${stage}`);
  }
});

test("a save made between the trade and the goblins leaving finds them gone and the puppy there", async (t) => {
  const f = actor(t, { stage: 66, at: X.GOBLINS });
  assert.equal(h.stage(f), 70);
  assert.equal(own(f, 16523), undefined);
  assert.ok(own(f, 16516));
});

test("a puppy let go of runs to the den, and is fetched there: not with a full pack", async (t) => {
  const f = actor(t, { stage: 55, at: X.DEN, items: [I.STRAY_PUPPY] });
  await X.send(f, { type: "widget_action", widgetId: 149 << 16, groupId: 149, childId: 0, buttonNum: 7, opId: 7, option: "Release", slot: f.player.getInventory().getItems().findIndex((item) => item?.getId() === I.STRAY_PUPPY), itemId: I.STRAY_PUPPY });
  tick(f);
  await X.send(f, { type: "dialogue_continue", widgetId: 584 << 16, childIndex: 1 }); // the client's own question first: Yes
  tick(f, 2);
  assert.deepEqual([pack(f, I.STRAY_PUPPY), varbit(f, 15894)], [0, 1]);
  f.player.getInventory().adds(I.BRONZE_DAGGER, f.player.getInventory().getFreeSlots());
  await X.click(f, 16515, 1, 6);
  assert.equal(pack(f, I.STRAY_PUPPY), 0);
  assert.equal(f.messages.at(-1).text, "You don't have enough inventory space to pick up the stray puppy.");
  f.player.getInventory().deleteNumber(I.BRONZE_DAGGER, 1);
  await X.click(f, 16515, 1, 6);
  assert.deepEqual([pack(f, I.STRAY_PUPPY), varbit(f, 15894), text(f)], [1, 0, null]);
});
