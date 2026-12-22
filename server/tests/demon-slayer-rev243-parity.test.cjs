// Run after `yarn build`: node --test tests/demon-slayer-rev243-parity.test.cjs
//
// Demon Slayer against the rev 243 recordings rsprox 6b362d46, 885e3d5b and 62814c96: the start after the vision, the
// Silverlight case, the quest points, and Aris's lamps. Real plugins, players, packets and ticks (quest-capture-harness).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const ARIS = 11868, PRYSIN = 5083, LAMP = 34749, SILVERLIGHT = 2402, KEYS = [2399, 2400, 2401];
const FADE_UID = (161 << 16) | 1, POINTS_VARP = 101, STAGE_VARBIT = 2561, CASE_VARBIT = 2567, LAMPS_USED = 16777;
const CASE_KEY = 58, CASE_OPENS = 50, LAMP_SOUND = 2655;

before(async () => {
  h.key = "demon_slayer";
  await h.setup([[3203, 3424], [3204, 3472], [3227, 3369]]);
});
after(h.teardown);

const varbits = (f, id) => f.calls.filter((c) => c.name === "sendVarbit" && c.args[0] === id).map((c) => [c.tick, c.args[1]]);
const varps = (f, id) => f.calls.filter((c) => c.name === "sendConfig" && c.args[0] === id).map((c) => [c.tick, c.args[1]]);
const soundTicks = (f, id) => f.calls.filter((c) => c.name === "sendSoundEffect" && c.args[0] === id).map((c) => c.tick);
const fades = (f) => f.calls.filter((c) => c.name === "sendSubInterface" && c.args[0] === FADE_UID)
  .map((c) => [c.tick, c.args[3].postScripts[0].args[1] === 255 ? "out" : "in"]);
const at = (actor) => [actor.getLocation().getX(), actor.getLocation().getY()];
const amount = (f, id) => f.player.getInventory().getAmount(id);
const relog = (f) => {
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
};

test("the quest starts six ticks after the vision's last fade, with Aris's line and the fade in", async (t) => {
  const f = h.actor(t, { stage: 0, items: [995], at: [3203, 3423, 0], done: [] });
  for (const skill of [h.core.Skill.ATTACK, h.core.Skill.STRENGTH, h.core.Skill.DEFENCE, h.core.Skill.HITPOINTS]) f.player.getSkillManager().setMaxLevels(skill, 60, false).setCurrentLevels(skill, 60, false);
  const aris = h.spawn(f, ARIS, [3203, 3424, 0]);
  await h.talk(f, aris);
  const picks = ["Okay, where is he? I'll kill him for you!", "So how did Wally kill Delrith?"];
  for (let i = 0; i < 400 && !/^By reciting the correct/.test(h.shown(f)?.text ?? ""); i++) {
    const line = h.shown(f);
    if (!line) h.tick(f);
    else if (line.who !== "menu") await h.continueLine(f);
    else {
      const options = line.text.split("|");
      await h.choose(f, picks.find((pick) => options.includes(pick)) ?? options[0]);
    }
  }
  assert.match(h.shown(f).text, /^By reciting the correct/);
  assert.equal(h.stage(f), 0);
  await h.continueLine(f); // 62814c96 358
  const from = f.tick;
  assert.deepEqual(fades(f).at(-1), [from, "out"]);
  h.ticks(f, 4); // 362: back beside Aris, still black and not started
  assert.deepEqual(at(f.player), [3203, 3423]);
  h.tick(f);
  assert.equal(h.stage(f), 0);
  h.tick(f); // 364
  assert.equal(h.stage(f), 1);
  assert.deepEqual(varbits(f, STAGE_VARBIT).filter(([, value]) => value === 1)[0], [from + 6, 1]);
  assert.deepEqual(fades(f).at(-1), [from + 6, "in"]);
  assert.equal(h.shown(f).text, "Delrith will come forth from the stone circle again.");
  assert.ok(f.messages.some(({ tick, text }) => tick === from + 6 && /^You've started a new quest/.test(text)));
});

/** Prysin starts `steps` tiles from the case; every beat follows his arrival. */
for (const [recording, prysinAt, playerAt, steps, walk] of [
  ["6b362d46 247-268", [3203, 3474], [3202, 3474], 6, 6],
  ["62814c96 1413-1431", [3204, 3472], [3204, 3473], 3, 3],
]) {
  test(`the Silverlight case waits for Sir Prysin's ${steps}-tile walk (${recording})`, async (t) => {
    const f = h.actor(t, { stage: 2, items: KEYS, at: [...playerAt, 0], done: [] });
    const prysin = h.spawn(f, PRYSIN, [...prysinAt, 0]);
    prysin.getMovementCoordinator().setRadius(0);
    await h.talk(f, prysin);
    for (let i = 0; i < 20 && h.shown(f)?.text !== "Excellent! Now I can give you Silverlight."; i++) await h.continueLine(f);
    await h.continueLine(f); // 247 / 1413
    const from = f.tick, arrival = steps - 1;
    const path = [];
    let turned = null;
    const face = f.player.setPositionToFace.bind(f.player);
    f.player.setPositionToFace = (tile) => { if (tile?.getY?.() === 3468) turned ??= f.tick; return face(tile); };
    const animations = [];
    const animate = prysin.performAnimation.bind(prysin);
    prysin.performAnimation = (animation) => { animations.push([f.tick - from, animation.getId()]); return animate(animation); };
    for (let i = 0; i < arrival + 16; i++) {
      h.tick(f);
      prysin.getMovementQueue().process();
      path.push([f.tick - from, ...at(f.player)]);
    }
    assert.equal(f.tick - from, arrival + 16);
    assert.deepEqual(animations, [[arrival + 3, 4597], [arrival + 11, 4598], [arrival + 14, 4606], [arrival + 15, 4607], [arrival + 16, 4608]]);
    assert.deepEqual(soundTicks(f, CASE_KEY).map((tick) => tick - from), [arrival + 3]); // 255 / 1418
    assert.deepEqual(soundTicks(f, CASE_OPENS).map((tick) => tick - from), [arrival + 8]); // 260 / 1423
    assert.equal(varbits(f, CASE_VARBIT).find(([, value]) => value === 1)[0] - from, arrival + 11); // 263 / 1426
    assert.deepEqual(at(prysin), [3204, 3469]);
    // The player follows a tile a tick from the tick Prysin turns, then faces the case.
    assert.deepEqual(path.filter(([, x, y]) => x === 3204 && y === 3470)[0][0], arrival + 1 + walk);
    assert.deepEqual(path.find(([tick]) => tick === arrival + 1).slice(1), playerAt);
    assert.equal(turned - from, arrival + 2 + walk);
    assert.equal(amount(f, SILVERLIGHT), 1); // 268 / 1431
    assert.equal(h.stage(f), 29);
    assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
  });
}

test("logging out during the case walk hands nothing over and lets Sir Prysin go", async (t) => {
  const f = h.actor(t, { stage: 2, items: KEYS, at: [3202, 3474, 0], done: [] });
  const prysin = h.spawn(f, PRYSIN, [3203, 3474, 0]);
  await h.talk(f, prysin);
  for (let i = 0; i < 20 && h.shown(f)?.text !== "Excellent! Now I can give you Silverlight."; i++) await h.continueLine(f);
  await h.continueLine(f);
  h.ticks(f, 8);
  f.player.setRegistered(false);
  h.ticks(f, 20);
  assert.equal(amount(f, SILVERLIGHT), 0);
  for (const key of KEYS) assert.equal(amount(f, key), 1);
  f.player.setRegistered(true);
  await h.talk(f, prysin);
  assert.ok(h.shown(f), "he can be talked to again");
});

test("a player taken away during the case walk is not pulled back to it", async (t) => {
  const f = h.actor(t, { stage: 2, items: KEYS, at: [3202, 3474, 0], done: [] });
  const prysin = h.spawn(f, PRYSIN, [3203, 3474, 0]);
  prysin.getMovementCoordinator().setRadius(0);
  await h.talk(f, prysin);
  for (let i = 0; i < 20 && h.shown(f)?.text !== "Excellent! Now I can give you Silverlight."; i++) await h.continueLine(f);
  await h.continueLine(f);
  h.ticks(f, 9);
  assert.notDeepEqual(at(f.player), [3202, 3474], "walking");
  f.player.moveTo(new h.core.Location(3227, 3369, 0));
  h.ticks(f, 8);
  assert.deepEqual(at(f.player), [3227, 3369]);
});

test("Aris's lamps come with her line; each is counted on the choice's tick and stays counted", async (t) => {
  const { Skill } = h.core;
  const f = h.actor(t, { stage: 30, at: [3203, 3423, 0], done: [] });
  const aris = h.spawn(f, ARIS, [3203, 3424, 0]);
  await h.talk(f, aris);
  assert.match(h.shown(f).text, /^I have a little something here for you/);
  assert.equal(amount(f, LAMP), 2, "608 / 428, before Continue");
  await h.continueLine(f);
  assert.equal(h.shown(f).text, "How do you know I killed it?");
  assert.equal(amount(f, LAMP), 2);
  await h.continueLine(f);
  await h.continueLine(f);
  const start = f.player.getSkillManager().getExperience(Skill.ATTACK);
  for (const used of [1, 2]) {
    const slot = f.player.getInventory().getItems().findIndex((item) => item?.getId() === LAMP);
    await h.dispatch(f, { type: "inventory_action", slot, itemId: LAMP, widgetId: 149 << 16, option: "Rub" });
    assert.equal(h.shown(f).title, "Choose the skill you wish to gain XP in.");
    assert.equal(h.shown(f).text, "Attack.|Strength.|Defence.|Ranged.|More options..."); // 622 / 440
    await h.choose(f, "Attack.");
    assert.deepEqual(varbits(f, LAMPS_USED).at(-1), [f.tick, used]); // 626, 645 / 444, 463
    assert.equal(soundTicks(f, LAMP_SOUND).at(-1), f.tick);
    assert.equal(f.player.getSkillManager().getExperience(Skill.ATTACK) - start, 1000 * used);
    await h.continueLine(f);
  }
  relog(f);
  assert.equal(varbits(f, LAMPS_USED).at(-1)[1], 2);
  await h.talk(f, aris);
  assert.equal(amount(f, LAMP), 0, "no third lamp");
});

/** The banishment up to its last box, through the real NPC death, incantation menus and boxes. */
async function toLastBox(t) {
  const f = h.actor(t, { stage: 29, items: [], at: [3227, 3362, 0], done: [] });
  f.player.getEquipment().setItem(h.core.Equipment.WEAPON_SLOT, new h.core.Item(SILVERLIGHT, 1));
  f.player.moveTo(new h.core.Location(3227, 3367, 0));
  let delrith = null;
  for (let i = 0; i < 200 && !delrith; i++) {
    const line = h.shown(f);
    if (line && f.player.getPacketSender().getChatboxGroupId() >= 0) await h.continueLine(f); else h.tick(f);
    if (/^I've got to get out/.test(line?.text ?? "")) delrith = f.player.getPrivateArea().getNpcs().find((npc) => npc.getId() === 5079);
  }
  assert.ok(delrith, `Delrith rose; said ${JSON.stringify(f.said.slice(-4))}`);
  h.PM.emitNpcBeforeDeath({ npc: delrith, killer: f.player, preventDeath: false });
  await h.continueLine(f);
  const words = ["Carlem", "Aber", "Camerinthum", "Purchai", "Gabindo"];
  const order = f.player.getAttribute("demon-slayer:incantation") ?? words.map((_, index) => index);
  if (!f.player.getAttribute("demon-slayer:incantation")) f.player.setAttribute("demon-slayer:incantation", order);
  for (const word of order) {
    for (let i = 0; i < 10 && h.shown(f)?.who !== "menu"; i++) h.tick(f);
    await h.choose(f, words[word]);
  }
  for (let i = 0; i < 40 && !/^\.\.\.back into the dark/.test(h.shown(f)?.text ?? ""); i++) h.tick(f);
  assert.match(h.shown(f).text, /^\.\.\.back into the dark/);
  return f;
}

test("the quest points show three ticks after the stage, though they are saved with it", async (t) => {
  const f = await toLastBox(t);
  await h.continueLine(f); // 6b362d46 570, 885e3d5b 389
  const from = f.tick;
  assert.equal(h.stage(f), 30);
  assert.deepEqual(varbits(f, STAGE_VARBIT).at(-1), [from, 3]);
  assert.equal(f.player.getAttribute("quest.points"), 3, "saved at once: a logout in the scurry keeps them");
  h.ticks(f, 2);
  assert.equal(varps(f, POINTS_VARP).at(-1)[1], 0, "not shown yet");
  h.tick(f);
  assert.deepEqual(varps(f, POINTS_VARP).filter(([, points]) => points === 3), [[from + 3, 3]]); // 573 / 392
  assert.equal(f.player.getInterfaceId(), 153);
  assert.ok(f.calls.some((c) => c.name === "sendItemOnInterfaces" && c.args[0] === ((153 << 16) | 5) && c.args[1] === SILVERLIGHT && c.args[2] === 400));
});

test("logging out in the scurry keeps stage and points, and login shows them", async (t) => {
  const f = await toLastBox(t);
  await h.continueLine(f);
  relog(f);
  assert.equal(h.stage(f), 30);
  assert.equal(f.player.getAttribute("quest.points"), 3);
  assert.equal(varps(f, POINTS_VARP).at(-1)[1], 3);
});
