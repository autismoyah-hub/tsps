// Run after `yarn build`: node --test tests/underground-pass-stale-lines.test.cjs
// Underground Pass's talks left behind: the player is moved, sets off on a teleport or dies with a line, menu or item box
// still up, or a box of another feature takes its place, and then answers. No stage, item or line may follow. Real clicks
// on the NPCs, real packets, plugins, cache and map; the rule is ours (no public recording continues such a line).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const BITS = "quest.underground_pass.ibanmulti", LUMBRIDGE = [3222, 3218, 0];
/** Who, the stage, the tile, the answers to its menus. */
const TALKS = {
  "King Lathas, the start": { npc: 9228, stage: 0, at: [2579, 3292, 1], picks: ["I am. What's our plan?", "Yes."] },
  "King Lathas, the end": { npc: 9228, stage: 10, at: [2579, 3292, 1], picks: ["Sounds good. See you later."] },
  "Koftik outside": { npc: 4528, stage: 1, at: [2435, 3314, 0], picks: ["Tell me more..."] },
  "Koftik at the bridge": { npc: 4529, stage: 2, at: [2448, 9716, 0], picks: [] },
  "Sir Jerro": { npc: 9210, stage: 5, at: [2423, 9719, 0], picks: [] },
  "Niloof": { npc: 4551, stage: 6, at: [2315, 9801, 0], picks: [] },
  "Klank": { npc: 4552, stage: 7, at: [2319, 9807, 0], picks: [] },
};

before(async () => {
  h.key = "underground_pass";
  await h.setup([...Object.values(TALKS).map(({ at }) => at), LUMBRIDGE]);
});
after(() => h.teardown());

const spot = (tile) => new h.core.Location(...tile);
const LEAVES = {
  "moved away": (f) => f.player.moveTo(spot(LUMBRIDGE)),
  "moved away and back": (f, at) => { f.player.moveTo(spot(LUMBRIDGE)); f.player.moveTo(spot(at)); },
  "setting off on a teleport": (f) => h.core.TeleportHandler.teleport(f.player, spot(LUMBRIDGE), h.core.TeleportType.NORMAL, false),
  "dying": (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
  "another box in its place": (f) => h.core.StatementDialogue.send(f.player, "Another feature's box."),
};
const state = (f) => JSON.stringify([h.stage(f), Number(f.player.getAttribute(BITS)) | 0,
  f.player.getInventory().getItems().map((item) => [item.getId(), item.getAmount()])]);

function answer(f, picks) {
  const menu = h.MultiChatboxPrompt.getPending(f.player);
  if (menu) {
    const pick = Math.max(0, menu.options.findIndex((option) => picks.includes(option)));
    return { type: "dialogue_continue", widgetId: h.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: pick + 1 };
  }
  const group = f.player.getPacketSender().getChatboxGroupId();
  const child = [231, 217].includes(group) ? 5 : group === 229 ? 4 : 0;
  return { type: "dialogue_continue", widgetId: (group << 16) | child, childIndex: -1 };
}
const send = async (f, packet) => { await f.connection.dispatch([packet]); h.tick(f); };

/** The talk played to its `step`th line, menu or box; null when it ends sooner. */
async function playTo(t, talk, step) {
  const [x, y, z] = talk.at;
  const f = h.actor(t, { stage: talk.stage, at: [x + 1, y, z], done: ["biohazard"],
    attributes: { [BITS]: 0, "quest.underground_pass.schema": 1 } });
  for (const skill of [h.core.Skill.RANGED, h.core.Skill.CRAFTING, h.core.Skill.THIEVING, h.core.Skill.AGILITY]) {
    f.player.getSkillManager().setMaxLevels(skill, 60).setCurrentLevel(skill, 60, false);
  }
  await h.talk(f, h.spawn(f, talk.npc, talk.at));
  for (let i = 0; i < step; i++) {
    if (!h.shown(f)) return null;
    await send(f, answer(f, talk.picks));
  }
  return h.shown(f) ? f : null;
}

for (const [name, talk] of Object.entries(TALKS)) test(`${name}: a line left behind is the last`, async (t) => {
  const start = await playTo(t, talk, 0);
  assert.ok(start, "the talk opens");
  let changes = 0;
  for (let step = 0; step < 60; step++) {
    const stays = await playTo(t, talk, step);
    if (!stays) break;
    // Only the steps whose answer changes the player's state are left behind, and the first and every fifth.
    const had = state(stays);
    await send(stays, answer(stays, talk.picks));
    const changed = state(stays) !== had;
    if (changed) changes++;
    if (!changed && step % 5) continue;
    for (const [way, leave] of Object.entries(LEAVES)) {
      const f = await playTo(t, talk, step), packet = answer(f, talk.picks), before = state(f), line = h.shown(f).text;
      await leave(f, talk.at);
      await send(f, packet);
      await send(f, packet);
      if (way === "dying") assert.deepEqual([h.stage(f), h.shown(f)], [JSON.parse(before)[0], null], `${way}: ${line}`);
      else assert.deepEqual([h.shown(f), state(f)], [null, before], `${way}: ${line}`);
    }
  }
  assert.ok(changes > 0, "an answer of the talk changes something");
});
