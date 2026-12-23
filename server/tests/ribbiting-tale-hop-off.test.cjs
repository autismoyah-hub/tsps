// Run after `yarn build`: node --test tests/ribbiting-tale-hop-off.test.cjs
//
// The client's side of the frog hop-off in The Ribbiting Tale of a Lily Pad Labour Dispute, against four public
// rsprox.com recordings on normal worlds: 00f9e47ab3884a55b2c1fd82c66653b4 ticks 859-908,
// 5c233a3a07df4e2fa5e7d38ec2bddf4c 819-872, ebad4536d9a847b387ba6cc5a537950c 5027-5079,
// 1cd8a386473d4f2b84efdddabdd26aea 7828-7914. Real packets, every plugin, the real cache and map.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { PluginManager } = require("../dist/plugins/PluginManager");
const { TeleportHandler } = require("../dist/game/model/teleportation/TeleportHandler");

const SUE = 13404, SUE_TILE = [1694, 2996, 0], BESIDE = [1694, 2995, 0];
const STAGE_DEMOCRACY_DONE = 14, STAGE_TERMS = 16;
const CUTSCENE = 542, GRAVESTONE = 12139, MINIMAP = 6719;
const TOPLEVEL = 161, FADE_UID = (TOPLEVEL << 16) | 1, FADE_SCRIPT = 948;
/** The nine side tabs live closes: combat, stats, journal, inventory, worn, prayer, magic, settings, emotes. */
const TABS = [76, 77, 78, 79, 80, 81, 82, 87, 88];
/** From either fade out to the client's change. */
const DARK = 2;
let core;

before(async () => {
  h.key = "the_ribbiting_tale_of_a_lily_pad_labour_dispute";
  await h.setup([[1692, 2983], [1694, 2996], [3222, 3218]], { definitions: true });
  core = h.core;
});
after(h.teardown);

/** Talks to Sue until the screen fades: `f.sent` is what the client is told from there on, `f.dark` that tick. */
async function hopOff(t) {
  const f = h.actor(t, { stage: STAGE_DEMOCRACY_DONE, at: BESIDE, done: ["children_of_the_sun"] });
  h.ticks(f, 2);
  f.sent = [];
  f.fades = [];
  const sender = f.player.getPacketSender();
  const wrap = (name, seen) => {
    const original = sender[name];
    sender[name] = function (...args) { seen(...args); return original.apply(this, args); };
  };
  const note = (what) => f.sent.push([f.tick, what]);
  wrap("sendVarbit", (id, value) => { if ([CUTSCENE, GRAVESTONE, MINIMAP].includes(id)) note(`${id}=${value}`); });
  wrap("sendHideNpcOps", (hide) => note(`npc menus ${hide ? "off" : "on"}`));
  wrap("sendHideObjOps", (hide) => note(`item menus ${hide ? "off" : "on"}`));
  wrap("closeSubInterface", (uid) => { if (uid >>> 16 === TOPLEVEL && TABS.includes(uid & 65535)) note(`tab ${uid & 65535} closed`); });
  // It takes a tab's number (0-13) or its slot (76-89), and may close what the slot held first.
  const openTab = sender.sendTabInterface;
  sender.sendTabInterface = function (tab, group) {
    const sent = openTab.call(this, tab, group);
    note(`tab ${tab < TABS[0] ? TABS[0] + tab : tab} open`);
    return sent;
  };
  wrap("sendSubInterface", (uid, id, type, options) => {
    if (uid === FADE_UID) for (const { scriptId, args } of options.postScripts) if (scriptId === FADE_SCRIPT && args[1] === 255) f.fades.push(f.tick);
  });
  await h.talk(f, h.spawn(f, SUE, SUE_TILE));
  await advance(f, () => f.fades.length === 1);
  return f;
}
/** Reads on until `done`. */
async function advance(f, done) {
  for (let i = 0; i < 250 && !done(); i++) {
    if (h.shown(f)?.text) await h.continueLine(f);
    else h.tick(f);
  }
  assert.ok(done());
}
const ON = [`${CUTSCENE}=1`, `${GRAVESTONE}=1`, `${MINIMAP}=2`, "item menus off", "npc menus off", ...TABS.map((tab) => `tab ${tab} closed`)].sort();
const OFF = [`${CUTSCENE}=0`, `${GRAVESTONE}=0`, `${MINIMAP}=0`, "item menus on", "npc menus on", ...TABS.map((tab) => `tab ${tab} open`)].sort();
/** What `tick` told the client, the last word on each thing. */
const at = (f, tick) => {
  const last = new Map();
  for (const [sent, what] of f.sent) if (sent === tick) last.set(what.replace(/=.*| (closed|open|on|off)$/, ""), what);
  return [...last.values()].sort();
};
const back = (f) => {
  const last = (id) => f.sent.filter(([, what]) => what.startsWith(`${id}=`)).at(-1)?.[1];
  assert.deepEqual([last(CUTSCENE), last(GRAVESTONE), last(MINIMAP)], [`${CUTSCENE}=0`, `${GRAVESTONE}=0`, `${MINIMAP}=0`]);
  for (const what of OFF) assert.ok(f.sent.some(([, sent]) => sent === what), what);
};

test("two ticks into each fade out the client enters and leaves the cutscene", async (t) => {
  const f = await hopOff(t);
  h.ticks(f, 4);
  assert.deepEqual(f.sent.filter(([tick]) => tick < f.fades[0] + DARK), [], "nothing before the dark");
  assert.deepEqual(at(f, f.fades[0] + DARK), ON);
  await advance(f, () => f.fades.length === 2);
  assert.equal(h.stage(f), STAGE_TERMS);
  assert.deepEqual(f.sent.filter(([tick]) => tick > f.fades[0] + DARK), [], "nothing between the two");
  h.ticks(f, 3);
  assert.deepEqual(at(f, f.fades[1] + DARK), OFF);
  h.ticks(f, 8);
  const later = f.sent.filter(([tick]) => tick > f.fades[1] + DARK).map(([, what]) => what);
  assert.ok(later.every((what) => what === `${MINIMAP}=0`), later.join());
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
});

const LEAVE = {
  "a teleport the player does not cast": (f) => TeleportHandler.teleport(f.player, new core.Location(3222, 3218, 0), core.TeleportType.NORMAL, false),
  "being moved": (f) => f.player.moveTo(new core.Location(3222, 3218, 0)),
  "a death": (f) => f.player.setHitpoints(0),
  "a logout": (f) => PluginManager.emitPlayerLogout({ player: f.player, username: f.player.getUsername() }),
};
const WHEN = { "in the opening dark": 1, "as the change lands": DARK, "in the scene": 5 };
for (const [how, leave] of Object.entries(LEAVE)) for (const [when, ticks] of Object.entries(WHEN)) {
  test(`${how} ${when} leaves no cutscene behind`, async (t) => {
    const f = await hopOff(t);
    h.ticks(f, ticks);
    leave(f);
    h.ticks(f, 20);
    if (f.sent.some(([, what]) => what === `${CUTSCENE}=1`)) back(f);
    assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
    assert.equal(h.shown(f), null);
    assert.equal(h.stage(f), STAGE_DEMOCRACY_DONE);
  });
}

test("cancelTasks on the player does not strand it", async (t) => {
  const f = await hopOff(t);
  const cancel = () => { core.TaskManager.cancelTasks(f.player); core.TaskManager.cancelTasks(f.player.getIndex()); };
  cancel();
  h.ticks(f, 3);
  cancel();
  await advance(f, () => f.fades.length === 2);
  cancel();
  h.ticks(f, 8);
  back(f);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
});
