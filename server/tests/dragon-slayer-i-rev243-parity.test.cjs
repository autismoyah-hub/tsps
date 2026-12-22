// Run after `yarn build`: node --test tests/dragon-slayer-i-rev243-parity.test.cjs
//
// Dragon Slayer I against the rev 243 recordings rsprox 31ae2e18 and 7746f46d: the wreck on Crandor, and Oziach's menu
// after the completion scroll. Real plugins, players, packets and ticks (quest-capture-harness).
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const SHIP_NED = 818, OZIACH = 822, ELVARGS_HEAD = 11279;
const STAGE_VARP = 176, MINIMAP_VARBIT = 6719, FADE_UID = (161 << 16) | 1, SCROLL = 153;
const BOX = "You are knocked unconscious and later awake on an ash-strewn beach.";
const LANDING = "dragon-slayer:landing", KILLED = "dragon-slayer:elvarg-killed";
const BEACH = [2849, 3238, 0];

before(async () => {
  h.key = "dragon_slayer_i";
  await h.setup([[2849, 3238], [3048, 3207], [3069, 3517]]);
  new (require("../dist/game/definition/loader/impl/ShopDefinitionLoader").ShopDefinitionLoader)().load();
  h.core.ShopManager.initialize();
});
after(h.teardown);

const at = (f) => { const tile = f.player.getLocation(); return [tile.getX(), tile.getY(), tile.getZ()]; };
const varps = (f) => f.calls.filter((c) => c.name === "sendConfig" && c.args[0] === STAGE_VARP).map((c) => [c.tick, c.args[1]]);
const fadesIn = (f) => f.fades.filter(([, dark]) => !dark).map(([tick]) => tick);
const held = (f) => f.player.getMovementQueue().isMovementBlocked();

/** The voyage from Ned's cabin to "CRASH!", every line continued. */
async function crash(t) {
  const f = h.actor(t, { stage: 8, at: [3048, 3207, 1], done: [] });
  const sender = f.player.getPacketSender();
  f.fades = []; f.closedOverlays = []; f.songs = [];
  const script = sender.sendClientScript.bind(sender);
  sender.sendClientScript = (id, ...args) => { if (id === 948) f.fades.push([f.tick, args[1] === 255 || args[3] === 0]); return script(id, ...args); };
  const close = sender.closeSubInterface.bind(sender);
  sender.closeSubInterface = (uid) => { if (uid === FADE_UID) f.closedOverlays.push(f.tick); return close(uid); };
  const song = sender.sendSong.bind(sender);
  sender.sendSong = (id, ...rest) => { f.songs.push([f.tick, id]); return song(id, ...rest); };
  const ned = h.spawn(f, SHIP_NED, [3048, 3208, 1]);
  await h.talk(f, ned);
  for (let i = 0; i < 400 && h.shown(f)?.text !== "We're going to crash!"; i++) {
    const line = h.shown(f);
    if (line?.who === "menu") await h.choose(f, line.text.split("|").find((option) => /^Yes|ready|go/i.test(option)) ?? line.text.split("|")[0]);
    else if (line && f.player.getPacketSender().getChatboxGroupId() !== 229) await h.continueLine(f);
    else h.tick(f);
  }
  assert.equal(h.shown(f)?.text, "We're going to crash!", JSON.stringify(f.said.slice(-3)));
  await h.continueLine(f);
  return f;
}

test("the wreck: on the beach at 3, the stage, fade in and a box to continue at 5, held until Continue", async (t) => {
  const f = await crash(t); // 12801 / 604
  const from = f.tick;
  h.ticks(f, 2);
  assert.ok(f.player.getPrivateArea());
  h.tick(f); // 12804 / 607
  assert.deepEqual(at(f), BEACH);
  assert.equal(varps(f).at(-1)[1], 7, "still sailing for the client");
  const closedBefore = f.closedOverlays.length;
  h.ticks(f, 2); // 12806
  assert.deepEqual(varps(f).at(-1), [from + 5, 8]);
  assert.equal(fadesIn(f).at(-1), from + 5);
  assert.equal(h.shown(f).text, BOX);
  h.ticks(f, 30);
  assert.equal(h.shown(f).text, BOX, "no timer closes it");
  assert.equal(held(f), true);
  assert.equal(f.closedOverlays.length, closedBefore, "the overlay stays up");
  assert.equal(f.player.getPacketSender().getVarbit(MINIMAP_VARBIT), 2);
  await h.continueLine(f); // 12810 / 614
  assert.equal(held(f), false);
  assert.equal(h.shown(f), null);
  assert.deepEqual(f.songs.at(-1), [f.tick, 170]);
  assert.equal(f.closedOverlays.at(-1), f.tick);
  assert.equal(f.player.getPacketSender().getVarbit(MINIMAP_VARBIT), 0);
});

test("leaving while still black on the beach keeps the landing, by logout or from the save alone", async (t) => {
  const f = await crash(t);
  h.ticks(f, 3);
  assert.equal(h.stage(f), 8);
  assert.equal(f.player.getAttribute(LANDING), 1);
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  assert.equal(h.stage(f), 9);
  assert.equal(f.player.getAttribute(LANDING), 0);
  assert.equal(held(f), false);
  h.ticks(f, 5);
  assert.equal(h.shown(f), null, "the pending box is dropped");

  const saved = h.actor(t, { stage: 8, at: BEACH, attributes: { [LANDING]: 1 }, done: [] });
  h.PM.emitPlayerLogin({ player: saved.player, username: saved.player.getUsername(), isNewAccount: false });
  assert.equal(h.stage(saved), 9);
  assert.equal(varps(saved).at(-1)[1], 8);
});

test("the beach box closed some other way lets the player go", async (t) => {
  const f = await crash(t);
  h.ticks(f, 5);
  f.player.getPacketSender().sendInterfaceRemoval();
  assert.equal(held(f), false);
  assert.equal(f.player.getPacketSender().getVarbit(MINIMAP_VARBIT), 0);
});

async function complete(t) {
  const f = h.actor(t, { stage: 9, items: [ELVARGS_HEAD], at: [3069, 3516, 0], attributes: { [KILLED]: 1 }, done: [] });
  f.positions = [];
  const sender = f.player.getPacketSender(), position = sender.sendInterfacePosition.bind(sender);
  sender.sendInterfacePosition = (...args) => { f.positions.push(args); return position(...args); };
  const oziach = h.spawn(f, OZIACH, [3069, 3517, 0]);
  await h.talk(f, oziach);
  for (let i = 0; i < 20 && h.stage(f) < 10; i++) await h.continueLine(f);
  assert.equal(h.stage(f), 10);
  assert.equal(f.player.getInterfaceId(), SCROLL);
  return f;
}
const closeScroll = (f) => h.dispatch(f, { type: "widget_action", widgetId: (SCROLL << 16) | 16, groupId: SCROLL, childId: 16, slot: -1, buttonNum: 1 });

test("closing the completion scroll brings up Oziach's menu on that tick, once", async (t) => {
  const f = await complete(t);
  assert.deepEqual(f.positions, [[(SCROLL << 16) | 5, 75, 125]]); // 915 / 13124
  assert.ok(f.calls.some((c) => c.name === "sendItemOnInterfaces" && c.args[1] === ELVARGS_HEAD && c.args[2] === 400));
  assert.equal(h.shown(f), null);
  await closeScroll(f); // 918 / 13135
  assert.deepEqual(h.shown(f), { who: "menu", title: "Select an option", text: "Can I buy a rune platebody now please?|Thank you." });
  await h.choose(f, "Thank you.");
  assert.equal(h.shown(f).text, "Thank you.");
  await h.continueLine(f);
  assert.equal(h.shown(f), null);
});

test("the menu's first option asks for the platebody and opens Oziach's shop", async (t) => {
  const f = await complete(t);
  await closeScroll(f);
  await h.choose(f, "Can I buy a rune platebody now please?");
  assert.deepEqual(h.shown(f), { who: "PLAYER", text: "Can I buy a rune platebody now please?", npcId: undefined });
  await h.continueLine(f);
  assert.equal(f.player.getInterfaceId(), 300, "the shop");
});
