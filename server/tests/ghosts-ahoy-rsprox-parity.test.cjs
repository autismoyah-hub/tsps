// Run after `yarn build`: node --test tests/ghosts-ahoy-rsprox-parity.test.cjs
//
// Ghosts Ahoy against its public normal-world recordings of revision 243 on rsprox.com, cited by their first four characters;
// docs/quests/ghosts-ahoy/README.md has the table of them.
// Real Player, PlayerSession and ClientConnection, plugins, cache and map: talks and Continues are packets.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const STATE = require("../plugins/quests/ghostsahoy/State.GhostsAhoy");
const { Server } = require("../dist/Server");
const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");

const DEFAULT_HEAD = 589, SCROLL = 153, MESSAGE_BOX = 229;
const TEMPLE = [3658, 3517, 0], TOWN = [3679, 3511, 0], KEY = 4272, KEY_TICKS = 200;
const NECROVARUS = [2986, [3660, 3517, 0]], VELORINA = [2985, [3679, 3510, 0]];

let I, core;
before(async () => {
  h.key = "ghosts_ahoy";
  await h.setup([[3660, 3517], [3679, 3510], [3461, 3555], [3222, 3218]], { definitions: true });
  core = h.core;
  I = core.ItemIdentifiers;
});
after(() => h.teardown());

const count = (f, id) => f.player.getInventory().getAmount(id);
const slotOf = (f, id) => f.player.getInventory().getSlotForItemId(id);
const give = (f, id, amount = 1) => f.player.getInventory().add(new core.Item(id, amount), false);
const fill = (f) => { while (f.player.getInventory().getFreeSlots() > 0) give(f, I.LOBSTER); };
const chatbox = (f) => f.player.getPacketSender().getChatboxGroupId();
const onFloor = (f, id) => core.World.getItems().filter((entry) => entry.getItem().getId() === id && !entry.isPendingRemoval() && entry.getOwner() === f.player.getUsername());

function actor(t, { at, stage, items = [], amulet = I.GHOSTSPEAK_AMULET }) {
  const f = h.actor(t, { at, stage, items, done: ["priest_in_peril", "the_restless_ghost"] });
  if (amulet) f.player.getEquipment().setItem(core.Equipment.AMULET_SLOT, new core.Item(amulet, 1));
  t.after(() => { for (const entry of core.World.getItems()) if (entry.getOwner() === f.player.getUsername()) core.ItemOnGroundManager?.deregister?.(entry); });
  return f;
}

/** Plays the open talk up to the line or box that holds `at`. */
async function until(f, at, picks = []) {
  const queue = [...picks];
  for (let i = 0; i < 80; i++) {
    const line = h.shown(f);
    assert.ok(line, `the talk ended before "${at}"`);
    if (line.text.includes(at)) return;
    if (line.who === "menu") await h.choose(f, queue.shift());
    else await h.continueLine(f);
  }
  assert.fail(`no "${at}"`);
}

/** The full petition, in the pack's fourth slot behind an empty one, handed to Necrovarus up to `box`. */
async function petition(t, box, { full = false } = {}) {
  const f = actor(t, { at: TEMPLE, stage: 4, items: [I.LOBSTER, I.LOBSTER, I.LOBSTER, I.PETITION_FORM] });
  if (full) fill(f);
  else f.player.getInventory().deleteNumber(I.LOBSTER, 1);
  STATE.set(f.player, STATE.VARBIT.SIGNATURES, STATE.SIGNATURES_FULL);
  const npc = h.spawn(f, ...NECROVARUS);
  await h.talk(f, npc);
  await until(f, box);
  return f;
}
const ASHES_BOX = "The petition form turns to ashes in your hand.", KEY_BOX = "In his rage, Necrovarus drops a key on the floor.";

/** Velorina's thanks, up to `line`. */
async function thanks(t, line, { full = false } = {}) {
  const f = actor(t, { at: TOWN, stage: 7 });
  if (full) fill(f);
  await h.talk(f, h.spawn(f, ...VELORINA));
  await until(f, line);
  return f;
}
const REMEMBER = "Remember that once the Ectophial";

// --- Necrovarus's petition -------------------------------------------------------------------------------

for (const full of [false, true]) test(`the ashes take the petition's own slot${full ? " with a full pack" : ""} (c682 t290)`, async (t) => {
  const f = await petition(t, ASHES_BOX, { full });
  assert.equal(count(f, I.PETITION_FORM), 0);
  assert.equal(slotOf(f, I.ASHES), 3);
  assert.equal(onFloor(f, I.ASHES).length, 0);
});

test("the bone key falls on Necrovarus's tile on the Continue of its box, the player's alone for 200 ticks (c682 t293-297, 7f7b t106-109)", async (t) => {
  const f = await petition(t, KEY_BOX);
  assert.deepEqual(onFloor(f, KEY), [], "not with the box");
  await h.continueLine(f);
  const [key, ...more] = onFloor(f, KEY), at = key?.getPosition();
  assert.ok(key && !more.length, "one key");
  assert.ok(at.equals(f.npcs[0].getLocation()) && !at.equals(f.player.getLocation()), "on his tile");
  assert.equal(key.getDespawnDelay(), KEY_TICKS);
  assert.equal(key.getgoesGlobal(), false, "never public");
  assert.equal(chatbox(f), -1);
});

test("two Continues of the key's box in one tick drop one key", async (t) => {
  const f = await petition(t, KEY_BOX);
  const packet = { type: "dialogue_continue", widgetId: (MESSAGE_BOX << 16) | 4, childIndex: -1 };
  await f.connection.dispatch([packet, packet]);
  h.tick(f);
  assert.equal(onFloor(f, KEY).length, 1);
});

/** The player of a save as the next login has them, where they left. */
function loggedIn(t, f, save) {
  const at = f.player.getLocation(), g = h.actor(t, { at: [at.getX(), at.getY(), at.getZ()], done: [] });
  save.applyToPlayer(g.player);
  h.PM.emitPlayerLogin({ player: g.player, username: g.player.getUsername() });
  h.ticks(g, 2);
  return g;
}

/** The server's own stop, up to the save of every player; `calledOff`: it fails after that and the world goes on. Gives the save. */
async function serverStop(t, f, { calledOff = false } = {}) {
  let save;
  const { error } = console;
  console.error = (...args) => { if (!String(args[0]).startsWith("[shutdown] afterPersist hook failed")) error(...args); };
  const exit = t.mock.method(process, "exit", () => {});
  t.mock.method(core.ObjectManager, "removePluginObjects", () => 0);
  t.mock.method(h.PM, "removeUnownedPluginNpcs", () => 0);
  try {
    await Server.gracefulShutdown("test", "exit", { afterPersist() { save = PlayerSave.fromPlayer(f.player); if (calledOff) throw new Error("called off"); } });
    assert.equal(exit.mock.callCount(), calledOff ? 0 : 1);
  } finally {
    console.error = error;
    Server.shuttingDown = false;
    require("../dist/game/GameConstants").GameConstants.PLAYER_PERSISTENCE.resumeSaves();
    t.mock.restoreAll();
  }
  return save;
}

/** Ways to leave a box, each giving whom to play on with: none may cost the player the key, which Necrovarus drops once. */
const LEAVE = {
  "walking off": async (t, f) => {
    await f.connection.dispatch([{ type: "move", worldX: f.player.getLocation().getX(), worldY: f.player.getLocation().getY() - 1, modifierFlags: 0, run: false }]);
    return f;
  },
  "a teleport": async (t, f) => {
    f.player.moveTo(new core.Location(3222, 3218, 0));
    f.player.getPacketSender().sendInterfaceRemoval();
    return f;
  },
  "a logout": async (t, f) => {
    f.player.onLogout();
    return loggedIn(t, f, PlayerSave.fromPlayer(f.player));
  },
  "a server stop": async (t, f) => loggedIn(t, f, await serverStop(t, f)),
};
const keys = (...players) => players.reduce((sum, f) => sum + onFloor(f, KEY).length + count(f, KEY), 0);

for (const box of [ASHES_BOX, KEY_BOX]) for (const full of [false, true]) {
  const pack = full ? " with a full pack" : "";
  for (const [how, leave] of Object.entries(LEAVE)) test(`${how} at "${box}"${pack} leaves one bone key`, async (t) => {
    const f = await petition(t, box, { full }), g = await leave(t, f);
    h.ticks(g, 3);
    if (f === g) return assert.equal(keys(f), 1);
    assert.equal(onFloor(f, KEY).length + onFloor(g, KEY).length, 0, "never on the floor, which is not saved");
    assert.equal(count(g, KEY), full ? 0 : 1, "in the pack when it has room");
    if (full) {
      // Still owed: no other box drops it, and room alone doesn't bring it. The next login with room does.
      h.PM.emitCustomEvent("interface:closed", { player: g.player, interfaceId: MESSAGE_BOX });
      g.player.getInventory().deleteNumber(I.LOBSTER, 2);
      h.ticks(g, 3);
      assert.equal(keys(g), 0);
    }
    g.player.onLogout();
    if (full) assert.equal(keys(g), 0, "nor does a logout: the pack may be a lent one");
    const last = loggedIn(t, g, PlayerSave.fromPlayer(g.player));
    assert.equal(count(last, KEY), 1);
    last.player.onLogout();
    assert.equal(keys(loggedIn(t, last, PlayerSave.fromPlayer(last.player))), 1);
  });

  test(`a server stop called off at "${box}"${pack} leaves one bone key, and its save has it too`, async (t) => {
    const f = await petition(t, box, { full }), save = await serverStop(t, f, { calledOff: true });
    assert.ok(h.shown(f).text.includes(box), "the box still stands");
    for (let i = 0; i < 3 && h.shown(f); i++) await h.continueLine(f);
    assert.equal(h.shown(f), null);
    assert.equal(keys(f), 1);
    assert.equal(count(f, KEY), full ? 0 : 1);
    f.player.onLogout();
    assert.equal(count(loggedIn(t, f, PlayerSave.fromPlayer(f.player)), KEY), full ? 0 : 1, "nothing more at the next login");
    if (full) save.applyToPlayer(f.player), f.player.getInventory().deleteNumber(I.LOBSTER, 1);
    assert.equal(count(loggedIn(t, f, full ? PlayerSave.fromPlayer(f.player) : save), KEY), 1);
  });
}

const NO_ROOM = "You don't have enough inventory space for the bone key.";
/** Logged in with a full pack and the key owed, told so at the login. */
async function owedAtLogin(t) {
  const f = await petition(t, ASHES_BOX, { full: true });
  f.player.onLogout();
  const g = loggedIn(t, f, PlayerSave.fromPlayer(f.player));
  assert.equal(g.messages.filter((m) => m.text === NO_ROOM).length, 1);
  return g;
}

for (const [where, click] of Object.entries({
  "Necrovarus": (f) => h.talk(f, f.necrovarus ??= h.spawn(f, ...NECROVARUS)),
  "the locked tomb door": async (f) => {
    f.player.getPacketSender().sendInterfaceRemoval();
    if (f.player.getLocation().getZ() !== 1) f.player.setLocation(new core.Location(3655, 3514, 1));
    await h.clickObject(f, core.ObjectIdentifiers.DOOR_144, [3656, 3514]);
    assert.equal(STATE.get(f.player, STATE.VARBIT.TEMPLE_DOOR), 0);
  },
})) test(`a key owed since a login comes at ${where} once there is room, and only once`, async (t) => {
  const f = await owedAtLogin(t);
  await click(f);
  assert.equal(keys(f), 0);
  assert.equal(f.messages.filter((m) => m.text === NO_ROOM).length, 2);
  f.player.getPacketSender().sendInterfaceRemoval();
  f.player.getInventory().deleteNumber(I.LOBSTER, 2);
  await click(f);
  assert.equal(count(f, KEY), 1);
  await click(f);
  h.ticks(f, 2);
  assert.equal(keys(f), 1);
});

test("a save in the middle of Necrovarus's boxes, with no logout after it, still gives the key", async (t) => {
  const f = await petition(t, ASHES_BOX);
  assert.equal(count(loggedIn(t, f, PlayerSave.fromPlayer(f.player)), KEY), 1);
});

test("a player who has the bone key gets no second one", async (t) => {
  const f = actor(t, { at: TEMPLE, stage: 4, items: [I.PETITION_FORM, KEY] });
  STATE.set(f.player, STATE.VARBIT.SIGNATURES, STATE.SIGNATURES_FULL);
  await h.talk(f, h.spawn(f, ...NECROVARUS));
  await until(f, KEY_BOX);
  await h.continueLine(f);
  assert.equal(onFloor(f, KEY).length + count(f, KEY), 1);
});

// --- Velorina --------------------------------------------------------------------------------------------

test("the crone's stage comes with the menu after \"She fled before...\" (34cd t1971-1977)", async (t) => {
  const f = actor(t, { at: TOWN, stage: 2 });
  await h.talk(f, h.spawn(f, ...VELORINA));
  await until(f, "She fled before the Ectofuntus");
  assert.equal(h.stage(f), 2);
  await h.continueLine(f);
  assert.equal(h.shown(f).who, "menu");
  assert.equal(h.stage(f), 3);
});

for (const full of [false, true]) test(`the quest completes on the Continue of her last line${full ? " with a full pack" : ""} (c682 t710-714, 7f7b t508-512)`, async (t) => {
  const f = await thanks(t, REMEMBER, { full });
  assert.equal(h.stage(f), 7);
  assert.equal(count(f, I.ECTOPHIAL), 0);
  assert.notEqual(f.player.getInterfaceId(), SCROLL);
  await h.continueLine(f);
  assert.equal(h.stage(f), 8);
  assert.equal(count(f, I.ECTOPHIAL) + onFloor(f, I.ECTOPHIAL).length, 1);
  assert.equal(count(f, I.ECTOPHIAL), full ? 0 : 1);
  assert.equal(f.player.getInterfaceId(), SCROLL, "the scroll is up and stays");
  h.ticks(f, 2);
  assert.equal(f.player.getInterfaceId(), SCROLL);
  assert.equal(f.messages.filter((m) => String(m.text).startsWith("Congratulations, you've completed a quest")).length, 1);
});

test("leaving Velorina's last line completes nothing, and she says it all again", async (t) => {
  const f = await thanks(t, REMEMBER);
  await LEAVE["walking off"](t, f);
  h.ticks(f, 3);
  await f.connection.dispatch([{ type: "dialogue_continue", widgetId: (231 << 16) | 5, childIndex: -1 }]);
  h.tick(f);
  assert.equal(h.stage(f), 7);
  await h.talk(f, f.npcs[0]);
  await until(f, REMEMBER);
  await h.continueLine(f);
  assert.equal(h.stage(f), 8);
  assert.equal(count(f, I.ECTOPHIAL), 1);
});

test("two Continues of her last line in one tick complete the quest once", async (t) => {
  const f = await thanks(t, REMEMBER);
  const prayer = () => f.player.getSkillManager().getExperience(core.Skill.PRAYER), from = prayer();
  const packet = { type: "dialogue_continue", widgetId: (231 << 16) | 5, childIndex: -1 };
  await f.connection.dispatch([packet, packet]);
  h.tick(f);
  assert.equal(count(f, I.ECTOPHIAL), 1);
  assert.equal(prayer() - from, 2400);
});

// --- The talks, as recorded ------------------------------------------------------------------------------

/** Who each talk is with, where they stand, and where the player does when not just west of them. */
const PEOPLE = {
  VELORINA, NECROVARUS, OLD_CRONE: [2996, [3462, 3558, 0]], GHOST_VILLAGER: [2998, [3662, 3497, 0]],
  OLD_MAN: [2997, [3620, 3544, 1]], AK_HARANU: [2989, [3692, 3497, 0]], ROBIN: [2995, [3671, 3493, 0], [3671, 3492, 0]],
  INNKEEPER: [3001, [3681, 3495, 0]], GRAVINGAS: [2987, [3660, 3499, 0]],
};

/**
 * Every recorded talk: with whom, how the player comes to it, the menu answers, and each line: chat animation, speaker, and
 * the text with its rows. "[player name]" stands for the recording's player.
 */
const RECORDED_TALKS = {
  "34cd t1804-1855": ["VELORINA", { stage: 0 }, ["Why, what is the matter?", "Yes, I do. It is a very sad story.", "Yes."], [
    [589, "npc", "Take pity on me, please - eternity stretches out before<br>me and I am helpless in its grasp."],
    [554, "player", "Why, what is the matter?"],
    [589, "npc", "Oh, I'm sorry - I was just wailing out loud. I didn't<br>mean to scare you."],
    [589, "player", "No, that's okay - it takes more than a ghost to scare<br>me. What is wrong?"],
    [588, "npc", "Do you know the history of our town?"],
    [588, "player", "Yes, I do. It is a very sad story."],
    [589, "npc", "Would you help us obtain our release into the next<br>world?"],
    [589, "player", "Yes, of course I will.<br>Tell me what you want me to do."],
    [588, "npc", "Oh, thank you!"],
    [590, "npc", "Necrovarus will not listen to those of us who are<br>already dead. He might rethink his position if someone<br>with a mortal soul pleaded our cause."],
    [588, "npc", "If he declines, there may yet be another way."],
  ]],
  "34cd t1892-1910": ["NECROVARUS", { stage: 1 }, [], [
    [588, "player", "I must speak with you on behalf of Velorina."],
    [588, "npc", "You dare to speak that name in this place?????"],
    [596, "player", "She wants to pass-"],
    [589, "npc", "Silence!!<br>Or I will incinerate the flesh from your bones!!!"],
    [596, "player", "But she-"],
    [589, "npc", "Get out of my sight!! Or I promise you that you will<br>regret your insolence for the rest of eternity!!!"],
  ]],
  "34cd t1954-1971": ["VELORINA", { stage: 2 }, [], [
    [610, "player", "I'm sorry, but Necrovarus will not let you go."],
    [589, "npc", "I feared as much. His spirit is a thing of fire and<br>wrath."],
    [554, "player", "You spoke of another way."],
    [591, "npc", "It is only a small chance. During the building of the<br>Ectofuntus one of Necrovarus's disciples spoke out<br>against him. It is such a long time ago I cannot<br>remember her name, although I knew her as a friend."],
    [591, "npc", "She fled before the Ectofuntus took control over us, but<br>being a disciple of Necrovarus she would have been<br>privy to many of his darkest secrets. She may know of<br>a way to aid us without Necrovarus."],
  ]],
  "34cd t2302-2325": ["OLD_CRONE", { stage: 3, items: ["NETTLE_TEA"] }, [], [
    [555, "player", "Were you once a disciple of Necrovarus in the Temple<br>of Phasmatys, old woman?"],
    [589, "npc", "I don't remember; I am so old and my memory goes<br>back only so far..."],
    [555, "player", "Is there anything that can help to refresh your<br>memory?"],
    [588, "npc", "Yes, I would love a nice hot cup of nettle tea."],
    [588, "player", "Here's some tea for you, like you asked."],
    [589, "npc", "Yes, but it's not in my special cup! I only ever drink<br>from my special cup!!"],
    [588, "player", "I see. Can I have this special cup, then?"],
  ]],
  "34cd t2348-2474": ["OLD_CRONE", { stage: 3, items: ["CUP_OF_TEA_7"] }, ["You are doing so much for me - is there anything I can do for you?"], [
    [555, "player", "Were you once a disciple of Necrovarus in the Temple<br>of Phasmatys, old woman?"],
    [589, "npc", "I don't remember; I am so old and my memory goes<br>back only so far..."],
    [555, "player", "Is there anything that can help to refresh your<br>memory?"],
    [588, "npc", "Yes, I would love a nice hot cup of nettle tea."],
    [589, "player", "Here's a lovely cup of milky tea for you, in your own<br>special cup."],
    [589, "npc", "Ah, that's better. Now, let me see... Yes, I was once a<br>disciple of Necrovarus."],
    [588, "player", "I have come from Velorina. She needs your help."],
    [588, "npc", "Velorina? That name sounds familiar..."],
    [589, "npc", "Yes, Velorina was once a very good friend! It has been<br>many years since we spoke last. How is she?"],
    [588, "player", "She's a ghost, I'm afraid."],
    [590, "npc", "They are all dead, then. Even Velorina. I should have<br>done something to stop what was happening, instead of<br>running away."],
    [590, "player", "She and many others want to pass on into the next<br>world, but Necrovarus will not let them. Do you know<br>of any way to help them?"],
    [588, "npc", "There might be one way..."],
    [588, "npc", "Do you have such a thing as a ghostspeak amulet?"],
    [588, "player", "Yes, I'm wearing one right now."],
    [588, "npc", "Well, that's a stroke of luck."],
    [591, "npc", "There is an enchantment that I can perform on such<br>an amulet that will give it the power of command over<br>ghosts. It will work only once, but it will enable you to<br>command Necrovarus to let the ghosts pass on."],
    [588, "player", "What do you need to perform the enchantment?"],
    [590, "npc", "Necrovarus had a magical robe for which he must have<br>no more use. Only these robes hold the power needed<br>to perform the enchantment."],
    [590, "npc", "All his rituals came from a book written by an ancient<br>sorcerer from the East called Haricanto. Bring me this<br>strange book."],
    [589, "npc", "I cannot read the strange letters of the eastern lands.<br>I will need something to help me translate the book."],
    [555, "player", "You are doing so much for me - is there anything I<br>can do for you?"],
    [591, "npc", "I have lived here on my own for many years, but not<br>always. When I left Port Phasmatys, I took my son<br>with me. He grew up to be a fine boy, always in love<br>with the sea."],
    [589, "npc", "He was about twelve years old when he ran away with<br>some pirates to be a cabin boy. I never saw him again."],
    [610, "player", "That's the second saddest story I have heard today."],
    [589, "npc", "If you ever see him, please give him this...and tell him<br>that his mother still loves him."],
    [588, "player", "Was this his boat?"],
    [590, "npc", "Yes, he made it himself. It is a model of the very ship<br>in which he sailed away. The paint has peeled off and it<br>has lost its flag, but I could never throw it away."],
    [588, "player", "If I find him, I will pass it on."],
  ]],
  "c682 t18-22": ["GHOST_VILLAGER", { signed: 5, answer: "Most certainly, I will." }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [588, "npc", "Most certainly, I will."],
  ]],
  "c682 t54-58": ["GHOST_VILLAGER", { signed: 6, answer: "I'll do anything that annoys Necrovarus." }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [588, "npc", "I'll do anything that annoys Necrovarus."],
  ]],
  "c682 t100-104": ["GHOST_VILLAGER", { signed: 8, answer: "I will have you know that I am a fervent supporter of Necrovarus." }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [-1, "npc", "I will have you know that I am a fervent supporter of<br>Necrovarus."],
  ]],
  "c682 t110-114": ["GHOST_VILLAGER", { signed: 8, again: true }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [589, "npc", "You only just asked me the same thing!<br>Leave me alone - I've had my say!"],
  ]],
  "c682 t136-154": ["GHOST_VILLAGER", { signed: 8, answer: "I will if you make it worth my while...", price: 1 }, ["Okay, if you insist."], [
    [554, "player", "Would you sign this petition form, please?"],
    [588, "npc", "I will if you make it worth my while..."],
    [571, "player", "How much?"],
    [588, "npc", "Oh, it'll cost you 1 ecto-tokens."],
    [562, "player", "Okay, if you insist."],
  ]],
  "c682 t194-211": ["GHOST_VILLAGER", { signed: 9, answer: "You scratch my back and I'll scratch yours...", price: 3 }, ["Okay, if you insist."], [
    [554, "player", "Would you sign this petition form, please?"],
    [588, "npc", "You scratch my back and I'll scratch yours..."],
    [571, "player", "How much?"],
    [588, "npc", "Oh, it'll cost you 3 ecto-tokens."],
    [562, "player", "Okay, if you insist."],
  ]],
  "7f7b t27-43": ["GHOST_VILLAGER", { signed: 9, answer: "It'll cost you...", price: 2 }, ["Okay, if you insist."], [
    [554, "player", "Would you sign this petition form, please?"],
    [588, "npc", "It'll cost you..."],
    [571, "player", "How much?"],
    [588, "npc", "Oh, it'll cost you 2 ecto-tokens."],
    [562, "player", "Okay, if you insist."],
  ]],
  "c682 t259-286": ["NECROVARUS", { stage: 4, signed: 10 }, [], [
    [589, "player", "Necrovarus, I am presenting you with a petition form<br>that has been signed by 10 citizens of Port Phasmatys."],
    [589, "npc", "A petition you say?<br>Continue, mortal."],
    [591, "player", "It says that the citizens of Port Phasmatys should have<br>the right to choose whether they pass over into the next<br>world or not, and not have this decided by the powers<br>that be on their behalf."],
    [588, "npc", "I see."],
    [588, "player", "So you will let them pass over if they wish?"],
    [588, "npc", "Oh yes."],
    [592, "player", "Really?"],
    [589, "npc", "NO!!!!! Get out of my sight before I burn every ounce<br>of flesh from your bones!!!!!"],
  ]],
  "c682 t437-455": ["OLD_CRONE", { stage: 4, items: ["MYSTICAL_ROBES", "BOOK_OF_HARICANTO", "TRANSLATION_MANUAL"] }, [], [
    [588, "player", "I have something for you."],
    [588, "npc", "Good - the robes of Necrovarus."],
    [589, "npc", "The Book of Haricanto! I have no idea how you came<br>by this, but well done!!"],
    [588, "npc", "A translation manual - yes, this should do the job."],
    [588, "npc", "Wonderful; that's everything I need."],
    [588, "npc", "I will now perform the ritual of enchantment."],
  ]],
  "c682 t600-641": ["NECROVARUS", { stage: 6, amulet: "GHOSTSPEAK_AMULET_2" }, ["Let any ghost who so wishes pass on into the next world."], [
    [589, "npc", "You dare to face me again - you must be truly<br>insane!!!!"],
    [590, "player", "No, Necrovarus, I am not insane. With this enchanted<br>amulet of ghostspeak I have the power to command you<br>to do my will!"],
    [589, "player", "Let any ghost who so wishes pass on into the next<br>world."],
    [588, "npc", "I - will - let ..."],
    [588, "player", "Carry on..."],
    [588, "npc", "... any ..."],
    [588, "player", "Yes?"],
    [588, "npc", "... ghost who so wishes ..."],
    [588, "player", "I think we're almost getting there..."],
    [588, "npc", "... pass into the next world."],
  ]],
  "c682 t690-710": ["VELORINA", { stage: 7 }, [], [
    [589, "npc", "You don't need to tell me [player name]- I sensed the<br>removal of Necrovarus's psychic barrier!"],
    [588, "player", "Only happy to help out."],
    [589, "npc", "Here, take this as a thank you for the service that you<br>have given us."],
    [591, "npc", "This is an Ectophial. If you ever want to come back to<br>Port Phasmatys, empty this on the floor beneath your<br>feet, and you will be instantly teleported to the temple -<br>the source of its power."],
    [589, "npc", "Remember that once the Ectophial has been used you<br>need to refill it from the Ectofuntus."],
  ]],
  "34cd t3534-3561": ["OLD_MAN", { toy: 1, items: ["MODEL_SHIP_2"] }, ["Is this your toy boat?"], [
    [588, "player", "Is this your toy boat?"],
    [589, "npc", "My word - so it is!!! I never thought I would see it<br>again!! Where did you get it from?"],
    [588, "player", "Your mother gave it to me to pass on to you."],
    [588, "npc", "My mother? She still lives?"],
    [588, "player", "Yes, in a shack to the west of here."],
    [588, "npc", "After all these years ..."],
    [588, "player", "Can I have the key to the chest, then?"],
    [588, "npc", "Hang on, let me ask the Captain ..."],
    [588, "npc", "The Captain says yes."],
  ]],
  "34cd t5480-5517": ["AK_HARANU", {}, ["Okay, wait here - I'll get you your bow."], [
    [588, "player", "It's nice to see a human face around here."],
    [589, "npc", "My name Ak-Haranu. I am trader, come from many<br>far across sea in east."],
    [590, "player", "You come from the lands of the East? Do you have<br>anything that can help me translate a book that is<br>scribed in your language?"],
    [589, "npc", "Ak-Haranu may help you. A translation manual I have,<br>much good for reading Eastern language."],
    [588, "player", "How much do you want for it?"],
    [591, "npc", "Ak-Haranu not want money for this book, as is such<br>small thing. But there may be something you could do<br>for me. I am big admirer of Robin, Master Bowman.<br>He staying in village inn."],
    [588, "player", "What would you like me to do?"],
    [591, "npc", "Please get Master Bowman sign an oak longbow for<br>me, so Ak-Haranu can show family and friends when<br>returning home and become much admired. Then I<br>give you book in exchange."],
    [588, "player", "Okay, wait here - I'll get you your bow."],
  ]],
  "34cd t5546-5563": ["ROBIN", { bow: 1 }, ["Yes, I'll give you a game."], [
    [554, "player", "Would you sign this oak longbow for me?"],
    [588, "npc", "I'm sorry, I don't sign autographs."],
    [590, "npc", "While you're here, though, why don't you have a game<br>of Runedraw with me? If you've got 25 gold pieces<br>I've got a bag of runes we can use."],
    [588, "player", "Yes, I'll give you a game."],
  ]],
  "34cd t5607-5610": ["ROBIN", { bow: 1, game: "lost" }, [], [
    [588, "player", "Well done, you beat me."],
    [588, "npc", "How about another game?"],
  ]],
  "34cd t5756-5767": ["ROBIN", { bow: 2, game: "won" }, [], [
    [555, "player", "So are you going to pay up then?<br>You owe me 25 gold coins!"],
    [589, "npc", "How about another game? I'll pay you back with the<br>winnings."],
    [554, "player", "What if you lose again?"],
    [588, "npc", "Er ... we'll deal with that when we come to it."],
  ]],
  "34cd t5848-5852": ["ROBIN", { bow: 4, game: "lost" }, [], [
    [589, "player", "Well done, you beat me. But you still owe me 50 gold<br>pieces."],
    [589, "npc", "Err ... how about another game?<br>We can settle up after we've finished playing."],
  ]],
  "34cd t5961-5973": ["ROBIN", { bow: 5, game: "won" }, [], [
    [616, "player", "I've had enough of you not paying up - you owe me<br>100 gold coins. I'm going to tell the ghosts what you're<br>doing."],
    [589, "npc", "Please don't do that!!! They will suck the life from my<br>bones!!!"],
    [588, "player", "How about you signing my longbow then?"],
    [588, "npc", "Yes, anything!!!"],
  ]],
  "34cd t6009-6024": ["AK_HARANU", { bow: 7, items: ["SIGNED_OAK_BOW"] }, [], [
    [588, "player", "I have your signed longbow for you."],
    [589, "npc", "Ah, can it be true? You have obtained bow from Master<br>Bowman?"],
    [589, "player", "He was more than happy to oblige (cough).<br>Here you are."],
    [588, "npc", "May honour be bestowed upon you and your family!"],
  ]],
  "34cd t6063-6091": ["INNKEEPER", {}, ["Do you have any jobs I can do?", "Yes, I'd be delighted."], [
    [567, "player", "Hello there!"],
    [589, "npc", "Greetings, traveller. Welcome to 'The Green Ghost'<br>Tavern. What can I do you for?"],
    [588, "player", "Do you have any jobs I can do?"],
    [590, "npc", "Yes, actually, I do. We have a very famous Master<br>Bowman named Robin staying with us at the moment.<br>Could you take him some clean bed linen for me?"],
    [567, "player", "Yes, I'd be delighted."],
    [589, "npc", "Oh, thank you. Be careful with that Robin, though - he's<br>far too full of himself, that one."],
  ]],
  "34cd t6196-6208": ["GRAVINGAS", {}, ["After hearing Velorina's story I will be happy to help out."], [
    [589, "npc", "Will you join with me and protest against the evil<br>desires of Necrovarus and his disciples?"],
    [589, "player", "After hearing Velorina's story I will be happy to help<br>out."],
    [589, "npc", "Excellent, excellent!! Here - take this petition form, and<br>try and get 10 signatures from the townsfolk."],
  ]],
  "34cd t6228-6231": ["GHOST_VILLAGER", { signed: 0, answer: "Yes! It's about time somebody did something about Necrovarus." }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [589, "npc", "Yes! It's about time somebody did something about<br>Necrovarus."],
  ]],
  "34cd t6257-6261": ["GHOST_VILLAGER", { signed: 1, answer: "I don't have time for this nonsense." }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [-1, "npc", "I don't have time for this nonsense."],
  ]],
  "34cd t6321-6325": ["GHOST_VILLAGER", { signed: 1, answer: "Get lost." }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [-1, "npc", "Get lost."],
  ]],
  "34cd t6361-6365": ["GHOST_VILLAGER", { signed: 1, answer: "How dare you accost me in the street?" }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [-1, "npc", "How dare you accost me in the street?"],
  ]],
  "f020 t5453-5455": ["GHOST_VILLAGER", { signed: 2, answer: "My answer is no." }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [-1, "npc", "My answer is no."],
  ]],
  "f020 t5775-5778": ["GHOST_VILLAGER", { signed: 7, answer: "Yes, of course." }, [], [
    [554, "player", "Would you sign this petition form, please?"],
    [588, "npc", "Yes, of course."],
  ]],
};

/** Plays a talk and returns its lines as the client draws them: [animation, speaker, rows]. */
async function linesOf(f, npc, picks) {
  const sender = f.player.getPacketSender(), { sendInterfaceAnimation: animate, sendString } = sender, sent = [];
  let text = {};
  sender.sendString = function (words, widget, ...rest) {
    if ([(231 << 16) | 6, (217 << 16) | 6].includes(widget)) text[widget >>> 16] = words;
    return sendString.call(this, words, widget, ...rest);
  };
  sender.sendInterfaceAnimation = function (widget, id, ...rest) {
    if ([217, 231].includes(widget >>> 16)) sent.push({ id, group: widget >>> 16 });
    return animate.call(this, widget, id, ...rest);
  };
  const lines = [], queue = [...picks];
  const take = () => { for (const { id, group } of sent.splice(0)) lines.push([id, group === 217 ? "player" : "npc", text[group]]); };
  await h.talk(f, npc);
  take();
  for (let i = 0; i < 80 && h.shown(f); i++) {
    if (h.shown(f).who === "menu") {
      if (!queue.length) break;
      await h.choose(f, queue.shift());
    } else await h.continueLine(f);
    take();
  }
  return lines;
}

/** A player as the recording's came to the talk. `signed`: signatures on the form; `answer`, `price`: the draws of the villagers' answers;
 * `toy`, `bow`: the two varbits; `game`: how a game of Runedraw just ended, its board still open. */
function visitor(t, who, { stage = 4, items = [], amulet = "GHOSTSPEAK_AMULET", signed, answer, price, toy, bow }) {
  const [, [x, y, z], at = [x - 1, y, z]] = PEOPLE[who];
  const f = actor(t, { at, stage, items: items.map((name) => I[name]), amulet: I[amulet] });
  if (signed !== undefined) {
    give(f, I.PETITION_FORM);
    give(f, I.ECTO_TOKEN, 10);
    STATE.set(f.player, STATE.VARBIT.SIGNATURES, STATE.SIGNATURES_FORM + signed);
  }
  if (toy !== undefined) {
    STATE.set(f.player, STATE.VARBIT.TOY_BOAT, toy);
    for (const flag of [STATE.TOY_FLAG_ATTRIBUTE, STATE.MAST_FLAG_ATTRIBUTE]) STATE.setFlag(f.player, flag, [4, 3, 6]);
  }
  if (who === "ROBIN") {
    give(f, I.OAK_LONGBOW);
    give(f, I.COINS, 100);
  }
  if (bow !== undefined) STATE.set(f.player, STATE.VARBIT.BOW, bow);
  if (who === "GHOST_VILLAGER") f.player.getEquipment().setItem(core.Equipment.HEAD_SLOT, new core.Item(I.BEDSHEET_2, 1));
  if (answer) {
    h.PM.createApi(`GhostsAhoyAnswer${f.player.getUsername()}`).onCustomEvent("npc-dialogue:random", (draw) => {
      if (draw.player !== f.player) return;
      const holds = (steps) => JSON.stringify(steps ?? []).includes(JSON.stringify(answer));
      const index = draw.options.findIndex((option) => holds(option.steps));
      if (index >= 0) draw.index = index;
    });
  }
  if (price) t.mock.method(Math, "random", () => (price - 0.5) / 3);
  return f;
}

/** Plays a game of Runedraw with Robin to its end; the board stays open, as it was when the recording's player spoke to him. */
async function runedraw(t, f, robin, result) {
  const game = require("../plugins/quests/ghostsahoy/Runedraw.GhostsAhoy.js")._test;
  const rune = (id) => game.bagContents().find((entry) => entry.id === id);
  game.setShuffle(() => (result === "lost" ? [I.DEATH_RUNE] : [I.AIR_RUNE, I.DEATH_RUNE]).map(rune));
  game.setRobinDelay(() => 2);
  await h.talk(f, robin);
  for (let i = 0; i < 20 && h.shown(f); i++) {
    if (h.shown(f).who === "menu") await h.choose(f, "Yes, I'll give you a game.");
    else await h.continueLine(f);
  }
  h.PM.emitInterfaceActionClick({ player: f.player, buttonId: core.CacheDefinitions.getComponentId("ahoy_runedraw:runedraw_btn_draw"), action: 1, handled: false });
  for (let i = 0; i < 3; i++) h.tick(f);
  assert.ok(f.messages.some((line) => JSON.stringify(line).includes(result === "won" ? "You've won the game" : "You've lost the game")), "the game is over");
}

for (const [ticks, [who, setup, picks, lines]] of Object.entries(RECORDED_TALKS)) {
  test(`${who}'s talk as recorded: words, rows and heads (${ticks})`, async (t) => {
    const f = visitor(t, who, setup), npc = h.spawn(f, ...PEOPLE[who].slice(0, 2));
    if (setup.again) await h.converse(f, () => h.talk(f, npc), ["Okay, if you insist."]);
    if (setup.game) await runedraw(t, f, npc, setup.game);
    const name = f.player.getDisplayName();
    const played = (await linesOf(f, npc, picks)).map(([id, speaker, text]) => [id, speaker, core.ChatTextLayout.wrap(text).join("<br>").replace(name, "[player name]").trimEnd()]);
    assert.deepEqual(played.slice(0, lines.length), lines);
  });
}

test("the table of heads holds the recorded lines and no other", () => {
  const table = require("../plugins/quests/ghostsahoy/data/chatheads.json"), recorded = {};
  const plain = (text) => text.replace(/<br>/g, " ").replace(/cost you \d ecto/, "cost you [1-3] ecto").replace(/(You|still) owe me \d+ gold/, "$1 owe me [#] gold");
  for (const [who, , , lines] of Object.values(RECORDED_TALKS)) {
    const met = core.NpcDefinition.forId(PEOPLE[who][0]).getName();
    for (const [id, speaker, text] of lines) if (id !== DEFAULT_HEAD) ((recorded[met] ??= {})[speaker] ??= {})[plain(text)] = id;
  }
  assert.deepEqual(table, recorded);
});

// --- Robin's reply, clicked with the board still open ----------------------------------------------------

/** The fourth win, its board still open. */
async function fourthWin(t, at) {
  const f = visitor(t, "ROBIN", { bow: 5 }), robin = h.spawn(f, ...PEOPLE.ROBIN.slice(0, 2));
  await runedraw(t, f, robin, "won");
  assert.equal(STATE.get(f.player, STATE.VARBIT.BOW), 6);
  if (at) f.player.moveTo(new core.Location(...at));
  return { f, robin };
}
const SIGNED = "Robin signs the oak longbow for you.";

for (const [how, at] of [["beside him", null], ["from across the room, closing the board on the way", [3674, 3490, 0]]]) {
  test(`a click on Robin after the fourth win, ${how}, gets the bow signed (34cd t5961-5980)`, async (t) => {
    const { f, robin } = await fourthWin(t, at);
    await h.talk(f, robin);
    for (let i = 0; i < 10 && !h.shown(f)?.text.includes("I've had enough"); i++) h.tick(f);
    await until(f, SIGNED);
    await h.continueLine(f);
    assert.deepEqual([count(f, I.OAK_LONGBOW), count(f, I.SIGNED_OAK_BOW), STATE.get(f.player, STATE.VARBIT.BOW)], [0, 1, 7]);
  });
}

test("two clicks on Robin in one tick after a win play one reply", async (t) => {
  const { f, robin } = await fourthWin(t);
  const click = { type: "npc_option", index: robin.getIndex(), clickType: 1 };
  await f.connection.dispatch([click, click]);
  for (let i = 0; i < 5; i++) h.tick(f);
  await until(f, SIGNED);
  await h.continueLine(f);
  assert.deepEqual([h.shown(f), count(f, I.SIGNED_OAK_BOW)], [null, 1]);
});

test("the fourth win's reply, left by walking off, a teleport, a logout or a server stop, is there at the next talk", async (t) => {
  for (const leave of Object.values(LEAVE)) {
    const won = await fourthWin(t), { robin } = won;
    let { f } = won;
    await h.talk(f, robin);
    f = await leave(t, f);
    for (let i = 0; i < 3; i++) h.tick(f);
    f.player.moveTo(new core.Location(...PEOPLE.ROBIN[2]));
    await h.talk(f, robin);
    await until(f, SIGNED);
    assert.equal(count(f, I.SIGNED_OAK_BOW), 1);
  }
});

test("Robin's signing box left before its Continue: Ak-Haranu still takes the bow, and Robin signs no second one", async (t) => {
  for (const leave of Object.values(LEAVE)) {
    const won = await fourthWin(t), { robin } = won;
    let { f } = won;
    await h.talk(f, robin);
    await until(f, SIGNED);
    f = await leave(t, f);
    for (let i = 0; i < 3; i++) h.tick(f);
    f.player.moveTo(new core.Location(...PEOPLE.ROBIN[2]));
    await h.talk(f, robin);
    assert.equal(h.shown(f).text, "So, still here then?");
    const [id, [x, y, z]] = PEOPLE.AK_HARANU;
    f.player.moveTo(new core.Location(x - 1, y, z));
    await h.talk(f, h.spawn(f, id, [x, y, z]));
    await until(f, "Ak-Haranu gives you a translation manual");
    assert.deepEqual([count(f, I.SIGNED_OAK_BOW), count(f, I.TRANSLATION_MANUAL), STATE.get(f.player, STATE.VARBIT.BOW)], [0, 1, 8]);
  }
});

test("the innkeeper's bedsheet goes to Robin after a game before Ak-Haranu's errand, and his reply to that game comes first", async (t) => {
  for (const result of ["won", "lost"]) {
    const f = visitor(t, "ROBIN", { bow: 0 }), robin = h.spawn(f, ...PEOPLE.ROBIN.slice(0, 2));
    f.player.getInventory().deleteNumber(I.OAK_LONGBOW, 1);
    await runedraw(t, f, robin, result);
    give(f, I.BEDSHEET);
    await h.talk(f, robin);
    assert.match(h.shown(f).text, result === "won" ? /^So are you going to pay up then\?/ : /^Well done, you beat me\./, "the board was still open");
    f.player.getPacketSender().sendInterfaceRemoval();
    await h.talk(f, robin);
    assert.equal(h.shown(f).text, "I've brought you a clean bedsheet, Robin.");
  }
});
