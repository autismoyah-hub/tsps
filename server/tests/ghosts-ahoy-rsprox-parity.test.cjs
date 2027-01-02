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

test("the bone key falls on the Continue of its box, the player's alone for 200 ticks (c682 t293-297, 7f7b t105-109)", async (t) => {
  const f = await petition(t, KEY_BOX);
  assert.deepEqual(onFloor(f, KEY), [], "not with the box");
  await h.continueLine(f);
  const [key, ...more] = onFloor(f, KEY), at = key?.getPosition();
  assert.ok(key && !more.length, "one key");
  assert.ok(at.equals(f.player.getLocation()), "at the player's feet");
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

/** Ways to leave a box: none may cost the player the key, which Necrovarus drops once. */
const LEAVE = {
  "walking off": (f) => f.connection.dispatch([{ type: "move", worldX: f.player.getLocation().getX(), worldY: f.player.getLocation().getY() - 1, modifierFlags: 0, run: false }]),
  "a teleport": (f) => { f.player.moveTo(new core.Location(3222, 3218, 0)); f.player.getPacketSender().sendInterfaceRemoval(); },
  "a logout": (f) => h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() }),
};
for (const box of [ASHES_BOX, KEY_BOX]) for (const [how, leave] of Object.entries(LEAVE)) {
  test(`${how} at "${box}" leaves one bone key`, async (t) => {
    const f = await petition(t, box);
    await leave(f);
    h.ticks(f, 3);
    assert.equal(onFloor(f, KEY).length + count(f, KEY), 1);
    if (how === "a logout") assert.equal(count(f, KEY), 1, "in the pack, which is saved");
  });
}

test("a logout at the key's box with a full pack leaves the key on the floor", async (t) => {
  const f = await petition(t, KEY_BOX, { full: true });
  LEAVE["a logout"](f);
  assert.equal(onFloor(f, KEY).length, 1);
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
  await LEAVE["walking off"](f);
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
