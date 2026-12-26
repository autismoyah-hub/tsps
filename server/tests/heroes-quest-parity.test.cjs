// Run after `yarn build`: node --test tests/heroes-quest-parity.test.cjs
//
// Heroes' Quest against its public normal-world recordings of revision 243 on rsprox.com, cited by their first three letters.
// docs/quests/heroes-quest/README.md has the table of them.
// Real Player, PlayerSession and ClientConnection, plugins, cache and map: clicks are packets, ticks are World.process's.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const PHOENIX = 1, BLACK_ARM = 2, GANG = "shield-of-arrav.gang";
const FAR = [3222, 3218, 0];
const MAIN_MODAL = (161 << 16) | 16, CHAT_MODAL = (162 << 16) | 568;
const NPC = {
  ACHIETTIES: [4923, [2904, 3511, 0]], STRAVEN: [5212, [3246, 9780, 0]], ALFONSE: [4920, [2793, 3189, 0]], CHARLIE: [4921, [2795, 3191, 0]],
  GERRANT: [2891, [3014, 3225, 0]], KATRINE: [5210, [3186, 3385, 0]], GRUBOR: [4916, [2812, 3171, 0]], TROBERT: [4917, [2808, 3171, 0]],
  GARV: [4915, [2776, 3185, 0]], GRIP: [4919, [2774, 3192, 0]],
};

let I, core;
before(async () => {
  h.key = "heroes_quest";
  await h.setup([[2904, 3511], [3246, 9780], [2793, 3189], [3014, 3225], [3186, 3385], [2812, 3171], [3222, 3218], [2849, 3386], [2774, 3192]], { definitions: true });
  core = h.core;
  I = core.ItemIdentifiers;
});
after(() => h.teardown());

const count = (f, id) => f.player.getInventory().getAmount(id);
const give = (f, id, amount = 1) => f.player.getInventory().add(new core.Item(id, amount), false);
const slotOf = (f, id) => f.player.getInventory().getSlotForItemId(id);
const chatbox = (f) => f.player.getPacketSender().getChatboxGroupId();
const texts = (f) => f.messages.filter((m) => m.type === undefined).map((m) => String(m.text))
  .filter((text) => !text.startsWith("You have unlocked a new music track") && text !== "Oh dear, you are dead!");
const clear = (f) => { f.calls.length = 0; f.messages.length = 0; f.animations.length = 0; };
/** The tile a talk is had from: Straven's is 138 t223's. */
const beside = ([id, [x, y, z]]) => [x, id === NPC.STRAVEN[0] ? y + 1 : y - 1, z];

function actor(t, { at, stage = 0, gang = PHOENIX, items = [], level = 70, attributes = {} } = {}) {
  const f = h.actor(t, { at, stage, done: ["shield_of_arrav", "lost_city", "merlins_crystal", "dragon_slayer_i", "druidic_ritual"],
    attributes: { [GANG]: gang, [h.QuestRuntime.QUEST_POINTS_ATTRIBUTE]: 60, ...attributes } });
  f.player.setAttribute(GANG, gang);
  const skills = f.player.getSkillManager(), { Skill } = core;
  for (const skill of [Skill.COOKING, Skill.FISHING, Skill.MINING, Skill.HERBLORE, Skill.MAGIC, Skill.HITPOINTS]) {
    skills.setMaxLevels(skill, level);
    skills.setCurrentLevel(skill, level, false);
  }
  for (const id of items) give(f, id);
  clear(f);
  return f;
}

const BLACK_ARMOUR = () => [[core.Equipment.HEAD_SLOT, I.BLACK_FULL_HELM], [core.Equipment.BODY_SLOT, I.BLACK_PLATEBODY], [core.Equipment.LEG_SLOT, I.BLACK_PLATELEGS]];
const dress = (f) => { for (const [slot, id] of BLACK_ARMOUR()) f.player.getEquipment().setItem(slot, new core.Item(id, 1)); };

// --- A talk its player has left ------------------------------------------------------------------------

/** Every step of a talk that changes something: who, gang, stage, what is carried, the line or menu it hangs on, the menus before it, its own answer. */
const STEPS = [
  ["the start", "ACHIETTIES", PHOENIX, 0, [], "The three items required for entrance are", ["Yes."]],
  ["Straven's password", "STRAVEN", PHOENIX, 1, [], "Use the secret word 'gherkin'"],
  ["Alfonse's wink", "ALFONSE", PHOENIX, 2, [], "Hmmmm Gherkins eh?", ["Do you sell Gherkins?"]],
  ["Charlie's side entrance", "CHARLIE", PHOENIX, 3, [], "a little assistance.", ["I'm looking for a gherkin...", "I want to steal Scarface Pete's candlesticks."]],
  ["the candlestick", "STRAVEN", PHOENIX, 5, ["PETES_CANDLESTICK"], "Aww, go on then."],
  ["the spare armband", "STRAVEN", PHOENIX, 6, [], "Lucky for you I have a spare."],
  ["Gerrant's slime", "GERRANT", PHOENIX, 1, [], "Gerrant searches around a bit.", ["I want to find out how to catch a lava eel."]],
  ["the hand-in", "ACHIETTIES", PHOENIX, 6, ["FIRE_FEATHER", "LAVA_EEL", "THIEVES_ARMBAND"], "Congratulations! You have completed"],
  ["Katrine's errand", "KATRINE", BLACK_ARM, 1, [], "Is there any way I can get the rank of master thief?", [], "Is there any way I can get the rank of master thief?"],
  ["Grubor's password", "GRUBOR", BLACK_ARM, 7, [], "Four leaved clover.", [], "Four leaved clover."],
  ["Trobert's papers", "TROBERT", BLACK_ARM, 8, [], "I volunteer to undertake that mission!", ["So can you help me get Scarface Pete's candlesticks?"], "I volunteer to undertake that mission!"],
  ["Garv's leave", "GARV", BLACK_ARM, 9, ["ID_PAPERS"], "You'd better come in then."],
  ["the papers for Grip", "GRIP", BLACK_ARM, 10, ["ID_PAPERS"], "Right here sir!"],
  ["Grip's key", "GRIP", BLACK_ARM, 10, ["ID_PAPERS"], "Grip hands you a key.", ["So what do my duties involve?", "Anything I can do now?"]],
  ["Katrine's hand-in", "KATRINE", BLACK_ARM, 12, ["PETES_CANDLESTICK"], "Well, I guess this just about ranks as good enough!"],
];

/** What the quest keeps of the player: stage, pack, experience, and what it has told them. */
const SUPPLIES = () => [I.LAW_RUNE, I.AIR_RUNE, I.FIRE_RUNE, I.VARROCK_TELEPORT];
function kept(f) {
  return {
    stage: h.stage(f),
    pack: f.player.getInventory().getItems().filter((item) => item?.getId() > 0 && !SUPPLIES().includes(item.getId())).map((item) => `${item.getId()}x${item.getAmount()}`).sort(),
    xp: f.player.getSkillManager().getExperience(core.Skill.ATTACK),
    told: texts(f),
  };
}

/** Plays the talk up to the step's line, box or menu. */
async function reach(t, [, who, gang, stage, items, at, picks = []]) {
  const f = actor(t, { at: beside(NPC[who]), gang, stage, items: items.map((name) => I[name]) });
  if (gang === BLACK_ARM) dress(f);
  const npc = h.spawn(f, ...NPC[who]), queue = [...picks];
  await h.talk(f, npc);
  for (let i = 0; ; i++) {
    const line = h.shown(f);
    assert.ok(line && i < 60, `the talk ended before "${at}"`);
    if (line.text.includes(at)) break;
    if (line.who === "menu") await h.choose(f, queue.shift());
    else await h.continueLine(f);
  }
  clear(f);
  return { f, npc };
}
const goOn = (f, pick) => (pick ? h.choose(f, pick) : h.continueLine(f));

const WAYS_OUT = {
  "moved away": (f) => f.player.moveTo(new core.Location(...FAR)),
  dead: (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
  "in a forced move": (f) => {
    const { ForceMovement, Location } = core;
    f.player.setForceMovement(new ForceMovement(f.player.getLocation().clone(), new Location(1, 0), 0, 60, 1, 819));
  },
  "casting a teleport": async (f) => {
    for (const [id, amount] of [[I.LAW_RUNE, 1], [I.AIR_RUNE, 3], [I.FIRE_RUNE, 1]]) give(f, id, amount);
    await f.connection.dispatch([{ type: "widget_action", widgetId: (218 << 16) | 26, groupId: 218, childId: 26, buttonNum: 1 }]);
    f.connection.processTurnPackets();
    assert.equal(f.player.isTeleportingReturn(), true, "the cast has begun");
  },
  "breaking a teleport tablet": async (f) => {
    give(f, I.VARROCK_TELEPORT);
    await f.connection.dispatch([{ type: "inventory_action", widgetId: 149 << 16, slot: slotOf(f, I.VARROCK_TELEPORT), itemId: I.VARROCK_TELEPORT, option: "Break" }]);
    f.connection.processTurnPackets();
    assert.equal(f.player.isTeleportingReturn(), true, "the tablet is broken");
  },
  "logged out": (f) => {
    h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    f.player.setRegistered(false);
  },
};

for (const step of STEPS) {
  test(`a talk left behind: ${step[0]}`, async (t) => {
    const { f } = await reach(t, step);
    const was = kept(f);
    await goOn(f, step[7]);
    if (!step[7]) for (let i = 0; i < 3 && h.shown(f) && h.shown(f).who !== "menu"; i++) await h.continueLine(f);
    assert.notDeepEqual(kept(f), was, "the step changes something for a player who is there");
    for (const [way, leave] of Object.entries(WAYS_OUT)) {
      const { f: g } = await reach(t, step);
      const before = kept(g);
      await leave(g);
      // The client's click is on its way as the player goes: the box it answers is the one that was up.
      if (h.shown(g)) await goOn(g, step[7]);
      assert.deepEqual(kept(g), before, way);
      assert.equal(h.shown(g), null, `${way}: no line, box or menu comes after it`);
    }
  });
}

/** Another feature's lone box, sent as features send one: over whatever is up, with nothing closed first. */
const LONE_BOXES = {
  229: (f) => core.StatementDialogue.send(f.player, "Something else entirely."),
  193: (f) => core.ItemStatementDialogue.send(f.player, I.BRONZE_DAGGER, "Something else entirely."),
  231: (f) => new core.NpcDialogue(0, NPC.GERRANT[0], "Something else entirely.").send(f.player),
  217: (f) => core.PlayerDialogue.send(f.player, "Something else entirely.", 588),
};
const mounted = (f, target) => f.player.getPacketSender().getSubInterfaceAt(target)?.groupId;
/** Windows, opened by the calls features open them with: how, and whether it is still there. */
const WINDOWS = {
  "the bank": [(f) => f.player.getBank(0).open(), (f) => f.player.getInterfaceId() === 12 && mounted(f, MAIN_MODAL) === 12],
  "a main modal": [(f) => f.player.getPacketSender().sendSubInterface(MAIN_MODAL, 259, 0), (f) => mounted(f, MAIN_MODAL) === 259],
  "a creation menu": [(f) => f.player.getPacketSender().sendCreationMenu(new core.CreationMenu("How many?", [I.BRONZE_DAGGER], { execute() {} })),
    (f) => mounted(f, CHAT_MODAL) === 270 && f.player.getCreationMenu() !== null],
  "an amount prompt": [(f) => {
    f.player.setEnteredAmountAction({ execute() {} });
    f.player.getPacketSender().sendEnterAmountPrompt("How many?");
  }, (f) => f.player.getEnteredAmountAction() !== null],
  "a name prompt": [(f) => {
    f.player.setEnteredSyntaxAction({ execute() {} });
    f.player.getPacketSender().sendEnterInputPrompt("What name?");
  }, (f) => f.player.getEnteredSyntaxAction() !== null],
};

/** The client's answer to the box or menu that is up now, for whatever is up by then. */
function answerNow(f, pick) {
  const group = chatbox(f);
  const packet = pick
    ? { type: "dialogue_continue", widgetId: h.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: h.MultiChatboxPrompt.getPending(f.player).options.indexOf(pick) + 1 }
    : { type: "dialogue_continue", widgetId: (group << 16) | ([231, 217].includes(group) ? 5 : group === 229 ? 4 : 0), childIndex: -1 };
  return async (sameTurn) => {
    await f.connection.dispatch([packet], sameTurn);
    if (!sameTurn) h.tick(f);
  };
}

for (const step of STEPS) {
  test(`another's box or window over a talk ends it and stays: ${step[0]}`, async (t) => {
    for (const [group, open] of Object.entries(LONE_BOXES)) {
      for (const later of [0, 1]) {
        const { f } = await reach(t, step);
        const before = kept(f), label = `${group}, ${later} ticks later`;
        open(f);
        h.ticks(f, later);
        assert.equal(chatbox(f), Number(group), `${label}: it is up`);
        await answerNow(f)(later === 0);
        assert.deepEqual({ ...kept(f), told: [] }, { ...before, told: [] }, `${label}: nothing comes of it`);
        assert.equal(h.shown(f), null, `${label}: the talk is over`);
        assert.deepEqual(f.calls.filter((c) => c.name === "sendInterfaceRemoval"), [], label);
      }
    }
    for (const [window, [open, isUp]] of Object.entries(WINDOWS)) {
      for (const later of [0, 1]) {
        const { f } = await reach(t, step);
        const before = kept(f), label = `${window}, ${later} ticks later`, answer = answerNow(f, step[7]);
        open(f);
        h.ticks(f, later);
        await answer(later === 0);
        assert.deepEqual({ ...kept(f), told: [] }, { ...before, told: [] }, `${label}: nothing comes of it`);
        assert.equal(h.shown(f), null, `${label}: the talk is over`);
        assert.equal(isUp(f), true, `${label}: it is still there`);
      }
    }
  });
}

test("a shop opened from a talk stays open: Gerrant's and Alfonse's", async (t) => {
  const { ShopDefinitionLoader } = require("../dist/game/definition/loader/impl/ShopDefinitionLoader");
  new ShopDefinitionLoader().load();
  core.ShopManager.initialize();
  for (const [who, stage, pick] of [["GERRANT", 1, "Let's see what you've got then."], ["ALFONSE", 2, "Yes please."]]) {
    const { f } = await reach(t, ["", who, PHOENIX, stage, [], pick]);
    await h.choose(f, pick);
    for (let i = 0; i < 4 && h.shown(f); i++) await h.continueLine(f);
    h.ticks(f, 2);
    assert.ok(f.player.getShop?.() ?? f.player.getInterfaceId() > 0, `${who}'s shop is open`);
    assert.equal(h.shown(f), null);
  }
});

// --- Scarface Pete's mansion with a partner -------------------------------------------------------------

const { MapObjects } = require("../dist/game/entity/impl/object/MapObjects");
const locsAt = (x, y) => MapObjects.getObjectsAt(new core.Location(x, y, 0), null).map((o) => [o.getId(), o.getFace()]);
const tileOf = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY()];
/** One tick of the whole world, which reads each player's clicks in their turn. */
function together(...fs) {
  for (const f of fs) {
    f.tick++;
    f.player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets());
  }
  core.World.process();
}
/** Two ticks in the world first: a click before that is lost. */
const settle = (...fs) => { together(...fs); together(...fs); fs.forEach(clear); };
const clickLoc = (f, id, x, y) => f.connection.dispatch([{ type: "object_option", id, x, y, clickType: 1 }]);
const INVISWALL = 38848, LEAF = 1542;

for (const [name, id, [x, y, face], [leafX, leafY, leafFace], from, to, back, carried] of [
  ["Garv's front door (138 t368-370, t521-523, t651-653)", 2627, [2774, 3187, 1], [2774, 3188, 2], [2774, 3187], [2774, 3188], [2774, 3187]],
  ["the treasure room's door (138 t617-619, t639-641)", 2621, [2764, 3197, 0], [2763, 3197, 1], [2763, 3197], [2764, 3197], [2763, 3197], "GRIPS_KEYRING"],
]) {
  test(`${name}: the open leaf for two ticks, for everyone, and the wall stays for the others`, async (t) => {
    const f = actor(t, { at: [...from, 0], gang: BLACK_ARM, stage: 11, items: carried ? [I[carried]] : [] });
    const watcher = actor(t, { at: [2778, 3186, 0], stage: 5 });
    settle(f, watcher);
    for (const goal of [to, back]) {
      clear(f);
      await clickLoc(f, id, x, y);
      let opened = 0;
      for (let i = 0; i < 8; i++) {
        together(f, watcher);
        if (!locsAt(leafX, leafY).some(([loc, turn]) => loc === LEAF && turn === leafFace)) continue;
        opened++;
        assert.ok(locsAt(x, y).some(([loc, turn]) => loc === INVISWALL && turn === face), "the wall stands in the doorway");
      }
      assert.equal(opened, 2);
      assert.deepEqual(tileOf(f), goal);
      assert.ok(locsAt(x, y).some(([loc, turn]) => loc === id && turn === face), "closed again");
      assert.deepEqual(f.calls.filter((c) => c.name === "sendSoundEffect").map((c) => c.args[0]).filter((sound) => sound === 62), [62], "door_open, once");
    }
  });
}

const keyringOnFloor = () => [...core.World.getItems()].filter((item) => item.getItem().getId() === I.GRIPS_KEYRING && !item.isPendingRemoval());
const take = (f, item) => f.connection.dispatch([{ type: "ground_item_action", itemId: item.getItem().getId(), x: item.getPosition().getX(), y: item.getPosition().getY(), optionIndex: 3 }]);

for (const stage of [4, 15]) {
  test(`a Phoenix member's kill at stage ${stage}: the keyring lies in the partner's sight at once, for 199 ticks, and the partner takes it (138 t587-593)`, async (t) => {
    const shooter = actor(t, { at: [2780, 3198, 0], stage });
    const partner = actor(t, { at: [2776, 3197, 0], gang: BLACK_ARM, stage: 11 });
    settle(shooter, partner);
    for (const lasts of [true, false]) {
      const grip = h.spawn(shooter, NPC.GRIP[0], [2774, 3197, 0]);
      h.PM.emitNpcDeath({ killer: shooter.player, player: shooter.player, npc: grip, npcId: NPC.GRIP[0], location: { x: 2774, y: 3197, z: 0 } });
      const [keyring, ...more] = keyringOnFloor();
      assert.equal(more.length, 0);
      assert.deepEqual([keyring.getPosition().getX(), keyring.getPosition().getY()], [2774, 3197]);
      if (lasts) {
        assert.equal(keyring.getDespawnDelay(), 199);
        for (let i = 0; i < 196; i++) together(shooter, partner);
        assert.equal(keyringOnFloor().length, 1, "still there");
        for (let i = 0; i < 3; i++) together(shooter, partner);
        assert.equal(keyringOnFloor().length, 0, "gone by then");
        continue;
      }
      await take(partner, keyring);
      for (let i = 0; i < 12; i++) together(shooter, partner);
      assert.equal(count(partner, I.GRIPS_KEYRING), 1);
      assert.equal(keyringOnFloor().length, 0);
    }
    assert.equal(h.stage(shooter), stage === 4 ? 5 : 15);
    assert.equal(h.stage(partner), 11, "the partner's own stage waits for the chest");
  });
}

/** The world's tick on which the NPC's death animation plays. */
function deathBegins(npc, sequence) {
  const seen = { at: null }, animate = npc.performAnimation.bind(npc);
  npc.performAnimation = (animation) => {
    if (animation.getId() === sequence) seen.at ??= core.World.getProcessCycle();
    return animate(animation);
  };
  return seen;
}

const useOn = (f, item, other) => f.connection.dispatch([{ type: "item_on_player", targetIndex: other.player.getIndex(), itemId: item, slot: slotOf(f, item), widgetId: 149 << 16 }]);
const floor = (id) => [...core.World.getItems()].filter((item) => item.getItem().getId() === id && !item.isPendingRemoval());
async function offer(t, id, giver = {}, taker = {}) {
  const f = actor(t, { at: [2777, 3186, 0], gang: BLACK_ARM, stage: 11, items: [id], ...giver });
  const g = actor(t, { at: [2778, 3186, 0], stage: 4, ...taker });
  settle(f, g);
  await useOn(f, id, g);
  for (let i = 0; i < 4 && !h.shown(f); i++) together(f, g);
  t.after(() => { for (const item of floor(id)) core.ItemOnGroundManager.deregister(item); });
  return { f, g };
}
const yes = async (f, g) => {
  await f.connection.dispatch([{ type: "dialogue_continue", widgetId: h.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: 1 }]);
  together(f, g);
};

for (const [name, label] of [["MISCELLANEOUS_KEY", "miscellaneous key"], ["PETES_CANDLESTICK", "candlestick"]]) {
  test(`the ${label} used on the partner lies on the partner's tile, theirs, for 200 ticks (138 t407-409, t663-666; 15a t713-719)`, async (t) => {
    const { f, g } = await offer(t, I[name]);
    assert.deepEqual(h.shown(f), { who: "menu", text: "Yes|No", title: `Drop your ${label} for ${g.player.getDisplayName()} to take?` });
    clear(f); clear(g);
    await yes(f, g);
    const [item, ...more] = floor(I[name]);
    assert.equal(more.length, 0);
    assert.deepEqual([item.getPosition().getX(), item.getPosition().getY(), item.getOwner(), item.getDespawnDelay()], [2778, 3186, g.player.getUsername(), 200]);
    assert.equal(count(f, I[name]), 0);
    assert.deepEqual(texts(f), [`${g.player.getDisplayName()} can now take the item from the ground.`]);
    assert.deepEqual(texts(g), [`<col=ef1020>${f.player.getDisplayName()} has dropped something for you to take.</col>`]);
    await take(f, item);
    for (let i = 0; i < 3; i++) together(f, g);
    assert.equal(count(f, I[name]), 0, "not the giver's to take back at first");
    await take(g, item);
    for (let i = 0; i < 4; i++) together(f, g);
    assert.equal(count(g, I[name]), 1);
  });
}

test("a hand-over answered too late drops nothing: either has gone, or the item is no longer in its slot", async (t) => {
  const id = I.PETES_CANDLESTICK;
  const late = {
    "the giver moved": ({ f }) => f.player.moveTo(new core.Location(...FAR)),
    "the taker moved": ({ g }) => g.player.moveTo(new core.Location(...FAR)),
    "the taker died": ({ g }) => { g.player.setHitpoints(0); g.player.appendDeath(); },
    "the taker logged out": ({ g }) => g.player.setRegistered(false),
    "the item gone": ({ f }) => f.player.getInventory().deleteNumber(id, 1),
    "another in its place": ({ f }) => f.player.getInventory().setItem(slotOf(f, id), new core.Item(I.COINS, 5)),
  };
  for (const [why, change] of Object.entries(late)) {
    const pair = await offer(t, id);
    change(pair);
    const had = count(pair.f, id);
    await yes(pair.f, pair.g);
    assert.deepEqual([floor(id).length, count(pair.f, id)], [0, had], why);
  }
});

test("two players play it through: the key, Grip, the keyring, the chest and the candlestick", async (t) => {
  const black = actor(t, { at: [2777, 3186, 0], gang: BLACK_ARM, stage: 11, items: [I.MISCELLANEOUS_KEY] });
  const phoenix = actor(t, { at: [2778, 3186, 0], stage: 4 });
  settle(black, phoenix);
  const run = (n) => { for (let i = 0; i < n; i++) together(black, phoenix); };
  await useOn(black, I.MISCELLANEOUS_KEY, phoenix); run(1);
  await yes(black, phoenix);
  await take(phoenix, floor(I.MISCELLANEOUS_KEY)[0]); run(3);
  assert.equal(count(phoenix, I.MISCELLANEOUS_KEY), 1);
  // The key on the side door, from the garden (138 t516-519).
  phoenix.player.moveTo(new core.Location(2781, 3196, 0)); run(2);
  await phoenix.connection.dispatch([{ type: "item_on_object", objectId: 2622, x: 2781, y: 3197, itemId: I.MISCELLANEOUS_KEY, slot: slotOf(phoenix, I.MISCELLANEOUS_KEY), widgetId: 149 << 16 }]);
  run(4);
  assert.deepEqual(tileOf(phoenix), [2781, 3197]);
  // Grip shot from the side room (138 t572-589).
  phoenix.player.moveTo(new core.Location(2780, 3198, 0));
  black.player.moveTo(new core.Location(2776, 3197, 0)); run(2);
  const grip = h.spawn(phoenix, NPC.GRIP[0], [2774, 3197, 0]);
  grip.setHitpoints(1);
  phoenix.player.getEquipment().setItem(core.Equipment.WEAPON_SLOT, new core.Item(I.SHORTBOW, 1));
  phoenix.player.getEquipment().setItem(core.Equipment.AMMUNITION_SLOT, new core.Item(I.BRONZE_ARROW, 100));
  core.WeaponInterfaceManager.assign(phoenix.player);
  phoenix.player.getSkillManager().setMaxLevels(core.Skill.RANGED, 99).setCurrentLevel(core.Skill.RANGED, 99, false);
  await phoenix.connection.dispatch([{ type: "npc_option", index: grip.getIndex(), clickType: 2 }]);
  const dying = deathBegins(grip, 836);
  let fell = null;
  for (let i = 0; i < 90 && fell === null; i++) {
    run(1);
    if (keyringOnFloor().length) fell = core.World.getProcessCycle();
  }
  assert.equal(fell - dying.at, 2, "the keyring two ticks after his death begins (138 t587-589)");
  assert.equal(h.stage(phoenix), 5, "with stage 5");
  assert.equal(grip.isRegistered(), false, "and he is gone");
  await take(black, keyringOnFloor()[0]); run(4);
  assert.equal(count(black, I.GRIPS_KEYRING), 1);
  black.player.moveTo(new core.Location(2763, 3197, 0)); run(2);
  await clickLoc(black, 2621, 2764, 3197); run(4);
  assert.deepEqual(tileOf(black), [2764, 3197]);
  black.player.moveTo(new core.Location(2766, 3198, 0)); run(2);
  await clickLoc(black, 2632, 2766, 3199); run(4);
  await clickLoc(black, 2633, 2766, 3199); run(4);
  assert.deepEqual([count(black, I.PETES_CANDLESTICK), h.stage(black)], [2, 12]);
  phoenix.player.getInventory().deleteNumber(I.PETES_CANDLESTICK, 1); // the solo route's stand-in
  black.player.closeInterruptibleInterfaces();
  black.player.moveTo(new core.Location(2777, 3186, 0));
  phoenix.player.moveTo(new core.Location(2778, 3186, 0));
  run(2);
  await useOn(black, I.PETES_CANDLESTICK, phoenix); run(1);
  await yes(black, phoenix);
  await take(phoenix, floor(I.PETES_CANDLESTICK)[0]); run(3);
  assert.deepEqual([count(black, I.PETES_CANDLESTICK), count(phoenix, I.PETES_CANDLESTICK)], [1, 1]);
});

// --- The feather, the gloves and what is heard ----------------------------------------------------------

const equip = (f, bow = true) => {
  if (bow) {
    f.player.getEquipment().setItem(core.Equipment.WEAPON_SLOT, new core.Item(I.SHORTBOW, 1));
    f.player.getEquipment().setItem(core.Equipment.AMMUNITION_SLOT, new core.Item(I.BRONZE_ARROW, 100));
    core.WeaponInterfaceManager.assign(f.player);
  }
  f.player.getSkillManager().setMaxLevels(core.Skill.RANGED, 99).setCurrentLevel(core.Skill.RANGED, 99, false);
};

for (const [name, id, tile, from, drop, lasts, sequence, deathTicks] of [
  ["the Entrana firebird's feather (41b t1837-1842)", 4927, [2851, 3377, 0], [2847, 3377, 0], "FIRE_FEATHER", 100, 6812, 5],
  ["the Ice Queen's gloves (41b t1397-1399, 49e t15936-15938, e97 t19816-19818)", 4922, [2864, 9962, 0], [2860, 9962, 0], "ICE_GLOVES", 200, 836, 2],
]) {
  test(`${name}: on the floor that many ticks after the death began, the killer's alone, for ${lasts} ticks`, async (t) => {
    core.RegionManager.loadMapFiles(tile[0], tile[1]);
    const f = actor(t, { at: from, stage: 1 });
    settle(f);
    equip(f);
    const npc = h.spawn(f, id, tile);
    npc.setHitpoints(1);
    await f.connection.dispatch([{ type: "npc_option", index: npc.getIndex(), clickType: 2 }]);
    const dying = deathBegins(npc, sequence);
    let fell = null;
    for (let i = 0; i < 90 && fell === null; i++) {
      together(f);
      if (floor(I[drop]).length) fell = core.World.getProcessCycle();
    }
    assert.equal(fell - dying.at, deathTicks);
    const [item] = floor(I[drop]);
    assert.deepEqual([item.getOwner(), item.getgoesGlobal(), item.getDespawnDelay()], [f.player.getUsername(), false, lasts]);
    for (let i = 0; i < 101 && floor(I[drop]).length; i++) together(f);
    assert.equal(floor(I[drop]).length, lasts === 100 ? 0 : 1);
    if (lasts > 100) assert.equal(item.getState(), core.GroundItemState.SEEN_BY_PLAYER, "never anyone else's");
    for (const left of floor(I[drop])) core.ItemOnGroundManager.deregister(left);
  });
}

test("what the firebird, the Ice Queen and Grip are heard to do (41b t1339-1397, t1828-1837; 138 t575-587)", () => {
  const table = require("../data/definitions/npc-combat-sounds.json").npcs;
  assert.deepEqual([table[4927], table[4922], table[4919]], [
    { hit: [[834, 0]], attack: [[832, 0]], death: [[833, 0]] },
    { hit: [[530, 0]], attack: [[2566, 0]], death: [[505, 0]] },
    { hit: [[22, 0]], death: [[512, 0]] },
  ]);
});

// --- The oil, the eel and the heads ---------------------------------------------------------------------

/** The pack as [slot, item], from the slots given. */
const slots = (f, ...at) => at.map((slot) => f.player.getInventory().getItems()[slot]?.getId() ?? -1);
const useOnItem = async (f, a, b) => {
  await f.connection.dispatch([{ type: "inventory_use_on", itemId: slots(f, a)[0], slot: a, target: { kind: "inventory", slot: b, itemId: slots(f, b)[0] } }]);
  h.tick(f);
};

test("the oil and the rod come in the slots of what they are made of (41b t601-607), with the mixing sound", async (t) => {
  for (const turned of [false, true]) {
    const f = actor(t, { at: FAR, stage: 1 });
    const inventory = f.player.getInventory(), put = (slot, id) => inventory.setItem(slot, new core.Item(id, 1));
    put(0, I.FISHING_ROD); put(13, I.HARRALANDER_POTION_UNF_); put(24, I.BLAMISH_SNAIL_SLIME);
    await useOnItem(f, ...(turned ? [24, 13] : [13, 24]));
    assert.deepEqual(slots(f, 0, 13, 24), [I.FISHING_ROD, I.BLAMISH_OIL, I.SAMPLE_BOTTLE]);
    assert.deepEqual(f.calls.filter((c) => c.name === "sendSoundEffect").map((c) => c.args[0]), [2608]);
    assert.deepEqual(f.animations.map((a) => a.id), [363]);
    await useOnItem(f, ...(turned ? [0, 13] : [13, 0]));
    assert.deepEqual(slots(f, 0, 13, 24), [I.OILY_FISHING_ROD, I.VIAL, I.SAMPLE_BOTTLE]);
    assert.equal(h.shown(f).text, "You rub the oil into the fishing rod.");
    await h.continueLine(f);
    assert.equal(chatbox(f), -1);
  }
});

test("a lava eel fished: the lines a tick apart, the sound and the cast (41b t961-965)", async (t) => {
  core.RegionManager.loadMapFiles(2890, 9766);
  const f = actor(t, { at: [2890, 9767, 0], stage: 1, items: [I.OILY_FISHING_ROD, I.FISHING_BAIT], level: 99 });
  const spot = h.spawn(f, 4928, [2890, 9766, 0]);
  settle(f);
  await f.connection.dispatch([{ type: "npc_option", index: spot.getIndex(), clickType: 1 }]);
  for (let i = 0; i < 200 && !count(f, I.RAW_LAVA_EEL); i++) together(f);
  const told = f.messages.filter((m) => /line|eel/.test(m.text)).map((m) => [m.tick, m.text, m.type]);
  const from = told[0][0], { SPAM } = core.ChatType;
  assert.deepEqual(told.slice(0, 2), [[from, "You cast out your line...", SPAM], [from + 1, "You attempt to catch an eel.", SPAM]]);
  assert.deepEqual(told.slice(2).map(([, text]) => text), ["You catch a lava eel."]);
  assert.deepEqual(f.calls.filter((c) => c.name === "sendSoundEffect" && c.args[0] === 2602).map((c) => c.tick), [from], "lavacast, with the first line");
  assert.deepEqual([...new Set(f.animations.map((a) => a.id))].filter((id) => id === 622 || id === 623), [622], "the cast alone");
});

test("a raw lava eel is cooked on a range and nowhere else (41b t999-1002)", async (t) => {
  core.RegionManager.loadMapFiles(3077, 3495);
  const f = actor(t, { at: [3077, 3494, 0], stage: 1, items: [I.RAW_LAVA_EEL] });
  settle(f);
  const { Skill } = core, xp = () => f.player.getSkillManager().getExperience(Skill.COOKING), before = xp();
  await f.connection.dispatch([{ type: "inventory_action", widgetId: 149 << 16, slot: 0, itemId: I.RAW_LAVA_EEL, option: "Cook" }]);
  together(f);
  assert.deepEqual([count(f, I.RAW_LAVA_EEL), xp() - before], [1, 0], "it has no Cook of its own");
  await f.connection.dispatch([{ type: "item_on_object", objectId: 12269, x: 3077, y: 3495, itemId: I.RAW_LAVA_EEL, slot: 0, widgetId: 149 << 16 }]);
  for (let i = 0; i < 10; i++) together(f);
  assert.deepEqual([count(f, I.LAVA_EEL), xp() - before], [1, 30]);
  assert.ok(f.messages.some((m) => m.text === "You successfully cook a lava eel."));
});

/** The chat animation and first words of every chatbox of the recorded talks, in order, read off the recordings' own packets. */
const RECORDED_TALKS = {
  "2f8 t152-182": ["ACHIETTIES", 0, [], ["Yes.", "I'll start looking for all those things then."], [
    [588, "Greetings. Welcome"], [589, "Only the greatest"], [554, "I'm a hero."], [590, "Well, you seem"], [590, "The three items"],
    [588, "I'll start looking"], [588, "Good luck"]]],
  "138 t223-244": ["STRAVEN", 1, [], [], [
    [555, "How would I go"], [588, "Ooh... tricky"], [591, "Well, what some"], [589, "His security"], [589, "Go talk to our man"], [588, "Use the secret word"]]],
  "138 t366-377": ["ALFONSE", 2, [], ["Do you sell Gherkins?"], [
    [589, "Welcome to the Shrimp"], [554, "Do you sell Gherkins?"], [568, "Hmmmm Gherkins"]]],
  "138 t441-487": ["CHARLIE", 3, [], ["I'm looking for a gherkin...", "I want to steal Scarface Pete's candlesticks."], [
    [614, "Hey! What are you"], [588, "I'm looking for a gherkin"], [568, "Aaaaaah... a fellow"], [588, "I want to steal"], [591, "Ah yes, of course."],
    [591, "a little assistance."], [591, "Now, at the other side"], [591, "and we can't seem"], [554, "Mind if I check"], [568, "Not at all!"]]],
  "138 t738-760": ["STRAVEN", 5, ["PETES_CANDLESTICK"], [], [
    [567, "I have retrieved"], [589, "Hmmm. Not bad"], [554, "So is this enough"], [588, "Hmm..."], [588, "I dunno..."], [589, "Aww, go on then."]]],
  "41b t567-593": ["GERRANT", 1, [], ["I want to find out how to catch a lava eel."], [
    [589, "Welcome! You can buy"], [588, "I want to find out"], [557, "Lava eels eh?"], [590, "You know... thinking"], [569, "Aha! Here it is!"]]],
  "41b t1900-1923": ["ACHIETTIES", 6, ["FIRE_FEATHER", "LAVA_EEL", "THIEVES_ARMBAND"], [], [
    [588, "Greetings. Welcome"], [588, "How goes thy quest"], [567, "I have all the required"], [590, "I see that you have."], [571, "W-what?"],
    [590, "I'm sorry, I was just"], [569, "Congratulations! You have"]]],
};
for (const [ticks, [who, stage, items, picks, heads]] of Object.entries(RECORDED_TALKS)) {
  test(`the heads of ${who}'s talk (${ticks})`, async (t) => {
    const f = actor(t, { at: beside(NPC[who]), stage, items: items.map((name) => I[name]) });
    const npc = h.spawn(f, ...NPC[who]), sent = [], sender = f.player.getPacketSender();
    const animate = sender.sendInterfaceAnimation.bind(sender);
    sender.sendInterfaceAnimation = (widget, id) => {
      if ([217, 231].includes(widget >>> 16)) sent.push(id);
      return animate(widget, id);
    };
    const said = await h.converse(f, () => h.talk(f, npc), picks);
    const lines = said.filter((line) => !line.startsWith("MENU") && !/^(Item)?Statement/.test(line)).map((line) => line.slice(line.indexOf(": ") + 2));
    assert.deepEqual(sent.map((id, i) => [id, (lines[i] ?? "").slice(0, heads[i]?.[1].length)]), heads);
  });
}

test("an armband on the floor, in a grave or at Death's Office is not lost (Straven, Katrine)", async (t) => {
  const stored = (f) => {
    const state = { player: f.player, grave: null, office: [] };
    h.PM.emitCustomEvent("gravestones:state", state);
    const holds = (entries) => (entries ?? []).some((entry) => entry?.id === I.THIEVES_ARMBAND);
    return holds(state.grave?.items) ? "grave" : holds(state.office) ? "office" : null;
  };
  for (const [who, gang, stage] of [["STRAVEN", PHOENIX, 6], ["KATRINE", BLACK_ARM, 13]]) {
    const f = actor(t, { at: beside(NPC[who]), gang, stage, items: [I.THIEVES_ARMBAND] });
    settle(f);
    const askAgain = async (where) => {
      const npc = h.spawn(f, ...NPC[who]);
      f.player.moveTo(new core.Location(...beside(NPC[who])));
      settle(f);
      await h.converse(f, () => h.talk(f, npc));
      core.World.getNpcs().remove(npc);
      assert.equal(count(f, I.THIEVES_ARMBAND), 0, `${who}, ${where}`);
    };
    f.player.getInventory().deleteNumber(I.THIEVES_ARMBAND, 1);
    core.ItemOnGroundManager.registerLocation(f.player, new core.Item(I.THIEVES_ARMBAND, 1), f.player.getLocation().clone());
    await askAgain("floor");
    for (const item of floor(I.THIEVES_ARMBAND)) core.ItemOnGroundManager.deregister(item);
    // A real death with dearer things to keep, and the grave's end.
    for (const id of [I.THIEVES_ARMBAND, I.ABYSSAL_WHIP, I.DRAGON_BATTLEAXE, I.RUNE_PLATEBODY, I.RUNE_PLATELEGS]) give(f, id);
    f.player.setHitpoints(0);
    f.player.appendDeath();
    for (let i = 0; i < 20; i++) together(f);
    assert.equal(stored(f), "grave", who);
    await askAgain("grave");
    h.PM.emitCustomEvent("gravestones:expire", { player: f.player });
    assert.equal(stored(f), "office", who);
    await askAgain("office");
  }
});

test("with a full pack Gerrant and Trobert hand nothing over, on the floor neither, and do with room", async (t) => {
  for (const [who, gang, stage, item, picks, after] of [
    ["GERRANT", PHOENIX, 1, "BLAMISH_SNAIL_SLIME", ["I want to find out how to catch a lava eel."], 1],
    ["TROBERT", BLACK_ARM, 8, "ID_PAPERS", ["So can you help me get Scarface Pete's candlesticks?", "I volunteer to undertake that mission!"], 9],
  ]) {
    const f = actor(t, { at: beside(NPC[who]), gang, stage });
    const npc = h.spawn(f, ...NPC[who]);
    give(f, I.BRONZE_DAGGER, 28);
    await h.converse(f, () => h.talk(f, npc), picks);
    assert.deepEqual([count(f, I[item]), floor(I[item]).length, h.stage(f), texts(f)], [0, 0, stage, ["You don't have enough inventory space."]], who);
    f.player.getInventory().deleteAtSlot(0, 1);
    await h.converse(f, () => h.talk(f, npc), picks);
    assert.deepEqual([count(f, I[item]), h.stage(f)], [1, after], who);
  }
});
