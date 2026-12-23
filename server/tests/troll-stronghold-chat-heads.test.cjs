// Run after `yarn build`: node --test tests/troll-stronghold-chat-heads.test.cjs
//
// The chat heads of Troll Stronghold, as the talks in the public rsprox.com recordings on
// docs/quests/troll-stronghold/README.md show them (Denulth; Dad; Eadgar / Godric; Dunstan):
// ddea51bff7a64971af5b0ad9cd810bb4 t292-327; t506, t515, t611-619; t1090 / t1191; t1268-1277.
// eccb0e8991794333b2b680e655c7bfc1 t241-280; t467, t479, t601-613; t1196 / t1301; t1490-1499.
// 13e499ba511e42998cd4ae7c54da083c t7165-7203; t7426, t7433, t7476; t8203 / t8196; t8269-8278.
// 6246aaf50a0b49e09046af97d38ae021 t21696-21746; t22021, t22032, t22137; t22885 / t22878; t22954-22964.
// Real packets, every plugin, the real transcripts.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const NPC_HEAD = (231 << 16) | 2;
const PLAYER_HEAD = (217 << 16) | 2;
const DEFAULT_HEAD = 589;
let N, I;

before(async () => {
  h.key = "troll_stronghold";
  await h.setup([[2897, 3529], [2900, 3619], [2830, 10080], [2919, 3572]], { definitions: true });
  N = h.core.NpcIdentifiers;
  I = h.core.ItemIdentifiers;
});
after(h.teardown);

function actor(t, options) {
  const f = h.actor(t, { done: ["death_plateau"], ...options });
  const { Skill } = h.core;
  f.player.getSkillManager().setMaxLevels(Skill.AGILITY, 60);
  f.player.getSkillManager().setCurrentLevel(Skill.AGILITY, 60, false);
  f.heads = {};
  const sender = f.player.getPacketSender();
  const animate = sender.sendInterfaceAnimation.bind(sender);
  sender.sendInterfaceAnimation = (uid, animation) => { f.heads[uid] = animation; return animate(uid, animation); };
  return f;
}

/** Reads the open talk to its end, or to a menu without a pick; every line as [head, speaker, text]. */
async function read(f, picks = []) {
  const lines = [];
  for (let idle = 0, i = 0; i < 80 && idle < 4; i++) {
    const line = h.shown(f);
    if (!line) { idle++; h.tick(f); continue; }
    idle = 0;
    if (line.who === "menu") {
      if (!picks.length) break;
      await h.choose(f, picks.shift());
      continue;
    }
    lines.push([f.heads[line.who === "PLAYER" ? PLAYER_HEAD : NPC_HEAD], line.who, line.text]);
    await h.continueLine(f);
  }
  return lines;
}

test("Denulth's start", async (t) => {
  const f = actor(t, { stage: 0, at: [2897, 3528, 0] });
  // The levels the quest recommends: below them the talk has a warning box as well.
  for (const skill of [h.core.Skill.AGILITY, h.core.Skill.ATTACK, h.core.Skill.STRENGTH, h.core.Skill.DEFENCE, h.core.Skill.HITPOINTS]) {
    f.player.getSkillManager().setMaxLevels(skill, 70);
    f.player.getSkillManager().setCurrentLevel(skill, 70, false);
  }
  await h.talk(f, h.spawn(f, N.DENULTH, [2897, 3529, 0]));
  assert.deepEqual(await read(f, ["How goes your fight with the trolls?", "Yes."]), [
    [567, "PLAYER", "Hello!"],
    [567, "Denulth", "Welcome back friend!"],
    [588, "PLAYER", "How goes your fight with the trolls?"],
    [611, "Denulth", "I'm afraid I have bad news. We made our attack as planned, but we met unexpected resistance."],
    [588, "PLAYER", "What happened?"],
    [613, "Denulth", "We were ambushed by trolls coming from the north. They captured Dunstan's son, Godric, who we enlisted at your request; we tried to follow but we were repelled at the foot of their stronghold."],
    [588, "PLAYER", "Is there anything I can do to help?"],
    [612, "Denulth", "The way to the stronghold is treacherous, friend. Even if you manage to climb your way up, there will be many trolls defending the stronghold."],
    [614, "PLAYER", "I'll get Godric back!"],
    [568, "Denulth", "God speed friend! I would send some of my men with you, but none of them are brave enough to follow."],
  ]);
});

test("Dad's challenge and surrender", async (t) => {
  const f = actor(t, { stage: 10, at: [2897, 3619, 0] });
  const dad = h.spawn(f, N.DAD, [2898, 3618, 0]);
  await h.talk(f, dad);
  const challenge = await read(f, ["I accept your challenge!"]);
  assert.deepEqual(challenge[0], [614, "Dad", "No human pass through arena without defeating Dad!"]);
  assert.deepEqual(challenge.at(-1), [567, "Dad", "Tiny human brave. Dad squish!"]);
  dad.getCombat().addDamage(f.player, 1);
  assert.equal(h.PM.emitNpcBeforeDeath({ npc: dad }), true, "he gives in instead of dying");
  assert.deepEqual(await read(f, ["I'll be going now."]), [
    [596, "Dad", "Stop! You win. Not hurt Dad."],
    [567, "PLAYER", "I'll be going now."],
  ]);
});

test("the prisoners' thanks", async (t) => {
  const f = actor(t, { stage: 40, at: [2832, 10083, 0], items: [I.CELL_KEY_1, I.CELL_KEY_2] });
  h.ticks(f, 6);
  await h.clickObject(f, h.core.ObjectIdentifiers.CELL_DOOR_4, [2832, 10082]);
  assert.deepEqual(await read(f), [[567, "Eadgar", "Thanks! I'm off back home!"]]);
  await h.clickObject(f, h.core.ObjectIdentifiers.CELL_DOOR_5, [2832, 10078]);
  assert.deepEqual(await read(f), [[567, "Godric", "Thank you, my friend."]]);
});

test("Dunstan's reward", async (t) => {
  const f = actor(t, { stage: 45, at: [2919, 3572, 0] });
  await h.talk(f, h.spawn(f, N.DUNSTAN, [2918, 3572, 0]));
  assert.deepEqual(await read(f), [
    [588, "PLAYER", "Has Godric returned home?"],
    [567, "Dunstan", "He is safe and sound, thanks to you my friend!"],
    [567, "PLAYER", "I'm glad to hear it."],
    [570, "Dunstan", "I have very little to offer you in way of thanks, but perhaps you will accept this family heirloom. It was found by my great-great-grandfather, but we still don't have any idea what it does."],
  ]);
});

test("a line no recording shows keeps the default head", async (t) => {
  const f = actor(t, { stage: 10, at: [2919, 3572, 0] });
  await h.talk(f, h.spawn(f, N.DUNSTAN, [2918, 3572, 0]));
  const heads = (await read(f)).filter(([, who]) => who === "Dunstan").map(([head]) => head);
  assert.deepEqual(heads, [DEFAULT_HEAD, DEFAULT_HEAD]);
});

test("the shared line \"Hello!\" keeps its head on other pages", (t) => {
  const { player } = actor(t, { at: [2897, 3528, 0] });
  const head = (page) => {
    const request = { player, npcId: N.DENULTH, step: { player: "Hello!" }, text: "Hello!", playing: { page } };
    h.PM.emitCustomEvent("npc-dialogue:line", request);
    return request.expression;
  };
  assert.deepEqual([head("Troll Stronghold"), head("Denulth")], [567, 588]);
});
