// Run after `yarn build`: node --test tests/priest-in-peril-monks.test.cjs
//
// The Monks of Zamorak in Paterdomus: who stands where, what they cast, and the hooded one who is gone once he has given
// up his key, against eight public rsprox.com recordings on normal worlds (docs/quests/priest-in-peril/README.md). Real
// packets in real world ticks, every plugin, the real cache and map.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const LESSER = 3484, LEAST = 3485, HOODED = 3486;
const LEADER_DEAD = 15615;
const GOLDEN_KEY = 2944, IRON_KEY = 2945;
const INSIDE = [3412, 3488, 0], OUTSIDE = [3408, 3488, 0], BESIDE = [3412, 3489, 0];
const DOOR = { type: "object_option", id: 3490, x: 3408, y: 3488, clickType: 1 };
const KEY_DROP = "<col=ef1020>Untradeable drop: Golden key</col>";
const STAGE_TOLD_KING = 30, STAGE_CELL_UNLOCKED = 43;
// Cast animations: human_castweaken, human_castconfuse, human_castcurse, human_caststrike (Fire Bolt).
const WEAKEN = 11426, CONFUSE = 11424, CURSE = 11428, FIRE_BOLT = 9144;
let core;

before(async () => {
  h.key = "priest_in_peril";
  await h.setup([[3412, 3488]], { definitions: true });
  core = h.core;
  h.tick = (f) => {
    f.tick++;
    core.World.process();
  };
});
after(() => h.teardown());

function actor(t, { stage = STAGE_TOLD_KING, tile = INSIDE, items = [], attributes = {} } = {}) {
  const f = h.actor(t, { stage, at: tile, items, attributes, done: [] });
  f.player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets());
  for (const skill of [core.Skill.ATTACK, core.Skill.STRENGTH, core.Skill.HITPOINTS, core.Skill.DEFENCE]) {
    f.player.getSkillManager().setMaxLevels(skill, 99);
    f.player.getSkillManager().setCurrentLevel(skill, 99, false);
  }
  h.ticks(f, 8); // a fresh login is busy for its first ticks
  return f;
}
const leaderDead = (f) => f.calls.filter(({ name, args }) => name === "sendVarbit" && args[0] === LEADER_DEAD).map(({ args }) => args[1]);
const attack = (f, npc) => f.connection.dispatch([{ type: "npc_option", index: npc.getIndex(), clickType: 2 }]);
async function killLeader(f) {
  const leader = h.spawn(f, HOODED, BESIDE);
  leader.setHitpoints(1);
  f.player.getEquipment().setItem(core.Equipment.WEAPON_SLOT, new core.Item(core.ItemIdentifiers.DRAGON_SCIMITAR, 1));
  await attack(f, leader);
  for (let i = 0; i < 300 && !f.messages.some(({ text }) => text === KEY_DROP); i++) h.tick(f);
  assert.ok(f.messages.some(({ text }) => text === KEY_DROP));
}

// Every recording has the same ten: b63de824bdba4e69aa92d65753388aa8, 3fcb0403010546d3b54fd899e04a13cc, ff298b272aa3422bacb43862f3a02bec,
// fa1a85db5eac42f38cefcc2750ca4b91, 6128eda81d784b418a1c97bb20e92d65, e17eda3ce5a24aaea111ee7aba5d8353, cd06b7e1b28f4a0b89f455018a1cbbd6
// and fe1eb0e6708f4afc83d109e92ec258de.
test("one hooded monk, on the ground floor; two and two below, three and two above", () => {
  const spawns = require("../data/definitions/npc-spawns.json").filter(({ x, y, id }) =>
    [LESSER, LEAST, HOODED].includes(id) && x >= 3408 && x <= 3419 && y >= 3483 && y <= 3494);
  const count = (level) => [LESSER, LEAST, HOODED].map((id) => spawns.filter((spawn) => spawn.level === level && spawn.id === id).length);
  assert.deepEqual([count(0), count(1)], [[2, 2, 1], [3, 2, 0]]);
});

test("all three cast Weaken, Confuse and Curse, and only the hooded one Fire Bolt", async (t) => {
  for (const [id, spells] of [[LESSER, [CONFUSE, WEAKEN, CURSE]], [LEAST, [CONFUSE, WEAKEN, CURSE]], [HOODED, [CONFUSE, WEAKEN, CURSE, FIRE_BOLT]]]) {
    const f = actor(t);
    f.player.setAutoRetaliate(false);
    const monk = h.spawn(f, id, BESIDE);
    const seen = new Set();
    const animate = monk.performAnimation.bind(monk);
    monk.performAnimation = (animation) => { seen.add(animation.getId()); return animate(animation); };
    monk.getCombat().attack(f.player);
    for (let i = 0; i < 1600; i++) {
      f.player.setHitpoints(99);
      h.tick(f);
    }
    const casts = [...seen].filter((animation) => [CONFUSE, WEAKEN, CURSE, FIRE_BOLT].includes(animation));
    assert.deepEqual(casts.sort((a, b) => a - b), [...spells].sort((a, b) => a - b), `monk ${id}`);
  }
});

// b63de824 tick 919, ff298b27 18275, cd06b7e1 862, fe1eb0e6 889.
test("the hooded monk is gone for a player who has had his key, and only for them", async (t) => {
  const f = actor(t), other = actor(t);
  assert.ok(!leaderDead(f).includes(1));
  await killLeader(f);
  assert.equal(leaderDead(f).at(-1), 1);
  assert.equal(f.messages.find(({ text }) => text === KEY_DROP).tick, f.calls.findLast(({ name, args }) => name === "sendVarbit" && args[0] === LEADER_DEAD).tick);

  const leader = h.spawn(f, HOODED, BESIDE);
  assert.equal(leader.getCurrentDefinition(f.player), undefined, "hidden by the cache's own transform");
  assert.ok(leader.getCurrentDefinition(other.player), "there for another player");
  await attack(f, leader);
  h.ticks(f, 6);
  assert.notEqual(f.player.getCombat().getTarget(), leader);
  assert.notEqual(leader.getCombat().getTarget(), f.player, "nor does he attack them");
});

test("the login keeps him gone, also for a save from before this that has the cell unlocked", (t) => {
  for (const [stage, attributes, value] of [
    [STAGE_TOLD_KING, {}, 0], [STAGE_CELL_UNLOCKED, {}, 1], [60, {}, 1], [40, { "priest-in-peril:leader-dead": true }, 1],
  ]) {
    const f = actor(t, { stage, attributes, items: [IRON_KEY] });
    f.calls.length = 0;
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
    assert.equal(leaderDead(f).at(-1), value, `stage ${stage}`);
  }
});

// Ours: no public recording shows a lost key.
test("a player who has lost both keys finds him again at the temple door, and one who has a key does not", async (t) => {
  for (const [items, value] of [[[], 0], [[GOLDEN_KEY], 1], [[IRON_KEY], 1]]) {
    const f = actor(t, { tile: OUTSIDE, items, attributes: { "priest-in-peril:leader-dead": true } });
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername() });
    f.player.setAttribute("priest-in-peril:leader-dead", true);
    f.player.getPacketSender().sendVarbit(LEADER_DEAD, 1);
    await f.connection.dispatch([DOOR]);
    h.ticks(f, 4);
    assert.equal(leaderDead(f).at(-1), value, `carrying ${items}`);
  }
});
