// Run after `yarn build`: node --test tests/sea-slug-reward.test.cjs
// Sea Slug's ending against seven rsprox.com recordings (revisions 241 to 243, normal worlds), which all agree: when the
// reward and the completion scroll come, and how the scroll shows the sea slug. Ticks are
// 82ae8a2e56814a0a9da1d437506f487b's. Real packets, real plugins, cache and map.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { encodePlayJingle, encodeWidgetOpenSub, encodeWidgetCloseSub } = require("../dist/net/protocol/ClientProtocol");

const CAROLINE = [5067, 2715, 3303, 0];
const REWARD_LINE = "Here, take these Oyster pearls as a reward.";
const LAST_LINE = "Thank you. Take care of yourself";
const SCROLL = 153;
const BANK = 12;
const SCROLL_MODEL = (SCROLL << 16) | 5;
const MAIN_MODAL = (161 << 16) | 16;
// The packets of the ending, as the client gets them.
const WIRE = {
  "quest jingle": encodePlayJingle(154, 0),
  scroll: encodeWidgetOpenSub(MAIN_MODAL, SCROLL, 0),
  "window closed": encodeWidgetCloseSub(MAIN_MODAL),
  "level-up jingle": encodePlayJingle(41, 0),
};
let I, Skill;

/** One world tick as World.process runs it: every task first, then each player's own turn and its plugin hooks. */
function turn(...actors) {
  const { core } = h;
  core.World.processCycle++;
  core.TaskManager.process();
  for (const f of actors) {
    f.tick++;
    f.player.process();
    h.PM.emitPlayerProcess({ player: f.player });
    f.player.getSession().flushClient(core.World.processCycle);
    f.player.resetUpdating();
  }
}
h.tick = turn;

before(async () => {
  h.key = "sea_slug";
  await h.setup([[2716, 3303]], { definitions: true });
  I = h.core.ItemIdentifiers;
  Skill = h.core.Skill;
});
after(() => h.teardown());

function actor(t, { full = false } = {}) {
  const [id, x, y, z] = CAROLINE;
  const f = h.actor(t, { stage: 11, at: [x + 1, y, z], done: [], items: full ? Array(28).fill(I.LOGS) : [] });
  f.npc = h.spawn(f, id, [x, y, z]);
  return watch(f);
}
/** Runs the actor's packets on its turn, as a login sets up, and records what the client is sent. */
function watch(f) {
  f.player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets());
  const sender = f.player.getPacketSender();
  f.sent = [];
  for (const name of ["sendJingle", "sendInterface", "sendInterfacePosition"]) {
    const original = sender[name].bind(sender);
    sender[name] = (...args) => { f.sent.push([name, ...args]); return original(...args); };
  }
  f.calls.length = 0;
  f.wire = [];
  const session = f.player.getSession();
  const send = session.sendClientPacket.bind(session);
  session.sendClientPacket = (frame) => {
    const name = Object.keys(WIRE).find((key) => WIRE[key].equals(frame));
    if (name) f.wire.push(name);
    return send(frame);
  };
  return f;
}
async function until(f, text) {
  await h.talk(f, f.npc);
  for (let i = 0; i < 40; i++) {
    const line = h.shown(f);
    if (line?.text.startsWith(text)) return;
    if (line) await h.continueLine(f);
    else h.tick(f);
  }
  assert.fail(`never reached "${text}"`);
}
const varp = (f, id) => f.calls.filter((call) => call.name === "sendConfig" && call.args[0] === id).at(-1)?.args[1];
const fishing = (f) => f.player.getSkillManager().getExperience(Skill.FISHING);
const pearls = (f) => f.player.getInventory().getAmount(I.OYSTER_PEARLS);
const congratulated = (f) => f.messages.filter(({ text }) => /you've completed a quest/.test(text)).length;
const scrolls = (f) => f.sent.filter(([name, id]) => name === "sendInterface" && id === SCROLL).length;
const jingles = (f) => f.sent.filter(([name, id]) => name === "sendJingle" && id === 154).length;
const levelUps = (f, skill = "Fishing") => f.messages.filter(({ text }) => text.includes(`advanced your ${skill} level`)).length;

test("the reward comes with \"Thanks!\", the message, jingle and scroll after Caroline's last line (t911-920)", async (t) => {
  const f = actor(t);
  await until(f, REWARD_LINE);
  assert.deepEqual([h.stage(f), pearls(f), fishing(f)], [11, 0, 0], "nothing while her line is up");
  await h.continueLine(f); // t914
  assert.equal(h.shown(f).text, "Thanks!");
  assert.deepEqual([varp(f, 159), varp(f, 101), pearls(f), fishing(f)], [12, 1, 1, 7175], "t915");
  assert.deepEqual([congratulated(f), jingles(f), scrolls(f), levelUps(f)], [0, 0, 0, 0], "no scroll or level-up yet");
  await h.continueLine(f); // t917
  assert.ok(h.shown(f).text.startsWith(LAST_LINE));
  h.ticks(f, 5);
  assert.deepEqual([congratulated(f), jingles(f), scrolls(f), levelUps(f)], [0, 0, 0, 0], "nor while her last line is up");
  await h.continueLine(f); // t920
  assert.deepEqual([congratulated(f), jingles(f), scrolls(f), levelUps(f)], [1, 1, 1, 0], "t920");
  assert.equal(f.player.getInterfaceId(), SCROLL);
  h.ticks(f, 4);
  assert.deepEqual([scrolls(f), levelUps(f), pearls(f), fishing(f)], [1, 0, 1, 7175], "once; the level-up waits for the scroll");
  f.player.getPacketSender().sendInterfaceRemoval(); // t922
  h.ticks(f, 3);
  assert.equal(levelUps(f), 1, "t923");
});

test("the scroll shows the sea slug at zoom 400, at 78,128 (t920)", async (t) => {
  const f = actor(t);
  await until(f, LAST_LINE);
  await h.continueLine(f);
  const model = f.calls.filter((call) => call.name === "sendItemOnInterfaces" && call.args[0] === SCROLL_MODEL).map((call) => call.args.slice(1));
  assert.deepEqual(model, [[I.SEA_SLUG, 400]]);
  assert.deepEqual(f.sent.filter(([name, uid]) => name === "sendInterfacePosition" && uid === SCROLL_MODEL), [["sendInterfacePosition", SCROLL_MODEL, 78, 128]]);
});

const at = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY()];
const closeScroll = (f) => f.connection.dispatch([{ type: "interface_close" }]);
const continuePacket = (f) => ({ type: "dialogue_continue", widgetId: (f.player.getPacketSender().getChatboxGroupId() << 16) | 5, childIndex: -1 });
const breakTablet = () => ({ type: "inventory_action", widgetId: 149 << 16, itemId: I.VARROCK_TELEPORT, slot: 0, option: "Break", optionIndex: 1 });
function castVarrock() {
  const { widgetId } = h.core.CacheDefinitions.getSpellByName("Varrock Teleport");
  return { type: "widget_action", widgetId, groupId: widgetId >>> 16, childId: widgetId & 0xffff, slot: -1, buttonNum: 1 };
}
/** What each teleport needs: the tablet in slot 0, or the runes and the level. */
function withTeleports(f) {
  const { Item } = h.core;
  for (const [id, amount] of [[I.VARROCK_TELEPORT, 1], [I.AIR_RUNE, 3], [I.FIRE_RUNE, 1], [I.LAW_RUNE, 1]]) f.player.getInventory().add(new Item(id, amount), false);
  f.player.getSkillManager().setMaxLevels(Skill.MAGIC, 25);
  f.player.getSkillManager().setCurrentLevel(Skill.MAGIC, 25, false);
  return f;
}

const LEAVE = {
  "walking off": (f) => f.connection.dispatch([{ type: "move", worldX: 2718, worldY: 3303, modifierFlags: 0, run: false }]),
  "the keyboard": (f) => f.connection.dispatch([{ type: "movement_input", seq: 1, dx: 5, dy: 0, rotation: 512, duration: 10, active: true, running: false }]),
  "a teleport tablet": (f) => f.connection.dispatch([breakTablet()]),
  "a teleport spell": (f) => f.connection.dispatch([castVarrock()]),
  "a death": (f) => f.player.appendDeath(),
};
/** Only a teleport needs the items: a first death that loses some goes to Death's own talk. */
const leaver = (t, how) => how.startsWith("a teleport") ? withTeleports(actor(t)) : actor(t);
const settled = (f) => !f.player.isTeleportingReturn() && !f.player.isDyingReturn();

/** The reward is in; the scroll is up and stays up, and only its closing brings the level-up. */
async function endsWithScroll(f, message) {
  h.ticks(f, 20);
  assert.ok(settled(f), message);
  assert.equal(f.player.getInterfaceId(), SCROLL, `${message}: the scroll is still up`);
  assert.deepEqual([h.stage(f), fishing(f), congratulated(f), levelUps(f)], [12, 7175, 1, 0], message);
  assert.deepEqual(f.wire, ["quest jingle", "scroll"], message);
  await closeScroll(f);
  h.ticks(f, 4);
  assert.equal(levelUps(f), 1, `${message}: the level-up, once the scroll is closed`);
  assert.deepEqual(f.wire, ["quest jingle", "scroll", "window closed", "level-up jingle"], message);
}
/** Nothing holds back what comes later: a level gained in another skill is announced. */
function announcesWoodcutting(f, message) {
  f.player.getSkillManager().addExperiences(Skill.WOODCUTTING, 100);
  h.ticks(f, 3);
  assert.equal(levelUps(f, "Woodcutting"), 1, `${message}: a Woodcutting level-up shows`);
}

for (const [how, leave] of Object.entries(LEAVE)) {
  test(`${how} before the reward keeps stage 11; after it the scroll still comes, once, and then the level-up`, async (t) => {
    const early = leaver(t, how);
    await until(early, REWARD_LINE);
    await leave(early);
    h.ticks(early, 20);
    assert.equal(h.shown(early), null, "it ended the talk");
    assert.deepEqual([h.stage(early), pearls(early), fishing(early), levelUps(early)], [11, 0, 0, 0]);
    assert.deepEqual(early.wire, []);

    for (const line of ["Thanks!", LAST_LINE]) {
      const f = leaver(t, how);
      await until(f, line);
      await leave(f);
      await endsWithScroll(f, line);
    }
  });
}

// R is the tick the reward line is continued (t914), R+3 "Thanks!" and R+6 the last line (t920), as recorded.
const CONTINUES = [0, 3, 6];
for (const [how, packet] of [["tablet", breakTablet], ["spell", castVarrock]]) {
  test(`a teleport ${how} on any tick from R-2 to R+8, before or after a Continue in that tick, leaves one scroll and then one level-up`, async (t) => {
    for (let on = -2; on <= 8; on++) {
      for (const order of CONTINUES.includes(on) ? ["teleport first", "Continue first"] : ["alone"]) {
        const f = withTeleports(actor(t));
        await until(f, REWARD_LINE);
        const message = `R${on < 0 ? on : `+${on}`}, ${order}`;
        for (let tick = -2; tick <= on; tick++) {
          const packets = CONTINUES.includes(tick) ? [continuePacket(f)] : [];
          if (tick === on) packets[order === "teleport first" ? "unshift" : "push"](packet());
          await f.connection.dispatch(packets);
          h.tick(f);
          const rewarded = tick > 0 || (tick === 0 && order !== "teleport first") || (tick === 0 && on > 0);
          assert.equal(fishing(f), rewarded ? 7175 : 0, `${message}: the XP at R`);
          assert.equal(h.stage(f), rewarded ? 12 : 11, `${message}: the quest at R`);
        }
        if (on > 6) { // the scroll came at R+6 and the click came with it up
          h.ticks(f, 20);
          await closeScroll(f);
          h.ticks(f, 4);
          assert.deepEqual([congratulated(f), jingles(f), scrolls(f), levelUps(f)], [1, 1, 1, 1], message);
        } else {
          assert.ok(f.player.isTeleportingReturn(), `${message}: the teleport starts`);
          assert.deepEqual(f.wire, [], `${message}: nothing while it is under way`);
          if (on > 0 || order === "Continue first") await endsWithScroll(f, message);
          else {
            h.ticks(f, 20);
            assert.deepEqual([h.stage(f), fishing(f), f.wire.length], [11, 0, 0], `${message}: the teleport ended the talk first`);
          }
          assert.deepEqual(at(f).map((v, i) => Math.abs(v - [3213, 3424][i]) < 6), [true, true], `${message}: landed in Varrock`);
        }
        announcesWoodcutting(f, message);
      }
    }
  });
}

test("cancelling the player's tasks on any tick of the wait loses neither the scroll nor a later level-up", async (t) => {
  const waits = {
    "her talk": async () => {},
    "walking off": LEAVE["walking off"],
    "a teleport": LEAVE["a teleport tablet"],
    "a death": LEAVE["a death"],
    "a window": (f) => { f.player.getDialogueManager().reset(); f.player.getPacketSender().sendInterface(BANK); },
  };
  for (const [how, wait] of Object.entries(waits)) {
    for (let on = 0; on < 10; on++) {
      const f = leaver(t, how);
      const message = `${how}, cancelled on tick ${on}`;
      await until(f, "Thanks!");
      await wait(f);
      for (let tick = 0; tick < 10; tick++) {
        if (tick === on) h.core.TaskManager.cancelTasks(f.player);
        h.tick(f);
      }
      if (how === "her talk") { await h.continueLine(f); await h.continueLine(f); }
      if (how === "a window") await closeScroll(f);
      h.ticks(f, 20);
      assert.equal(f.player.getInterfaceId(), SCROLL, message);
      assert.deepEqual([h.stage(f), congratulated(f), jingles(f), scrolls(f)], [12, 1, 1, 1], message);
      await closeScroll(f);
      h.ticks(f, 3);
      announcesWoodcutting(f, message);
      assert.equal(scrolls(f), 1, message);
    }
  }
});

test("the scroll waits for another talk or a window to end, and at most 200 ticks for the window", async (t) => {
  const f = actor(t);
  const holgart = h.spawn(f, 5071, [2717, 3303, 0]);
  await until(f, "Thanks!");
  await h.talk(f, holgart);
  assert.ok(h.shown(f));
  h.ticks(f, 6);
  assert.deepEqual([f.wire, congratulated(f), levelUps(f)], [[], 0, 0]);
  await LEAVE["walking off"](f);
  await endsWithScroll(f, "after Holgart");

  const again = actor(t);
  await until(again, "Thanks!");
  await h.talk(again, again.npc);
  assert.ok(h.shown(again));
  assert.deepEqual([again.wire, fishing(again), pearls(again)], [[], 7175, 1], "a second talk with Caroline gives nothing more");
  await LEAVE["walking off"](again);
  await endsWithScroll(again, "after a second talk with Caroline");

  for (const closed of [true, false]) {
    const g = actor(t);
    await until(g, "Thanks!");
    g.player.getPacketSender().sendInterfaceRemoval();
    g.player.getPacketSender().sendInterface(BANK);
    h.ticks(g, 199);
    assert.deepEqual([scrolls(g), levelUps(g), g.player.getInterfaceId()], [0, 0, BANK]);
    if (closed) await closeScroll(g);
    h.tick(g);
    assert.deepEqual([scrolls(g), levelUps(g), g.player.getInterfaceId()], [1, 0, SCROLL], `closed: ${closed}`);
    await closeScroll(g);
    h.ticks(g, 3);
    assert.equal(levelUps(g), 1);
  }
});

/** Out of the world as World takes a player out, and in again as NetworkBuilder logs one in, from the save file's text. */
async function relog(t, f) {
  const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");
  const { JsonPlayerPersistence } = require("../plugins/persistence/JsonPlayerPersistence.plugin");
  const codec = new JsonPlayerPersistence();
  f.player.onLogout();
  const text = JSON.stringify(PlayerSave.fromPlayer(f.player), codec.replacer.bind(codec));
  h.core.World.getPlayers().remove(f.player);
  const g = h.actor(t, { at: [3222, 3218, 0], done: [] });
  codec.hydratePlayerSave(JSON.parse(text, codec.reviver.bind(codec))).applyToPlayer(g.player);
  watch(g);
  h.PM.emitPlayerLogin({ player: g.player, username: g.player.getUsername() });
  g.connection.sendPlayerBootstrap();
  await Promise.resolve();
  g.saved = text;
  return g;
}
const play = (f) => f.connection.dispatch([{ type: "widget_action", widgetId: (378 << 16) | 72, groupId: 378, childId: 72, slot: -1, buttonNum: 1 }]);

test("a logout during the wait: the next login shows the scroll once Play is pressed, then the level-up, each once", async (t) => {
  const waits = { "her talk": async () => {}, "a teleport": LEAVE["a teleport tablet"], "a death": LEAVE["a death"] };
  for (const [how, wait] of Object.entries(waits)) {
    const f = leaver(t, how);
    await until(f, "Thanks!");
    await wait(f);
    if (how !== "her talk") h.tick(f);
    let g = await relog(t, f);
    h.ticks(f, 10);
    assert.deepEqual([f.wire, congratulated(f), levelUps(f)], [[], 0, 0], `${how}: nothing for the player who left`);
    h.ticks(g, 6);
    assert.deepEqual([g.wire, levelUps(g)], [[], 0], `${how}: nothing behind the welcome screen`);
    g = await relog(t, g); // and again, still at the welcome screen
    await play(g);
    await endsWithScroll(g, how);
    assert.equal(pearls(g), 1, how);
    announcesWoodcutting(g, how);

    const after = await relog(t, g);
    await play(after);
    h.ticks(after, 10);
    assert.deepEqual([after.wire, congratulated(after), levelUps(after)], [[], 0, 0], `${how}: a later login shows nothing`);
    assert.ok(!after.saved.includes("sea-slug:level-before-reward"), `${how}: and nothing is left in the save`);
  }
});

test("two players finishing on one tick each get their own", async (t) => {
  const [f, g] = [actor(t), actor(t)];
  for (const each of [f, g]) await until(each, REWARD_LINE);
  for (const each of [f, g]) await each.connection.dispatch([continuePacket(each)]);
  turn(f, g);
  assert.deepEqual([fishing(f), fishing(g)], [7175, 7175]);
  await LEAVE["walking off"](f);
  turn(f, g);
  assert.deepEqual([f.wire, g.wire], [["quest jingle", "scroll"], []], "one leaves, the other talks on");
  await endsWithScroll(f, "the one who left");
  await h.continueLine(g);
  assert.deepEqual(g.wire, []);
  await h.continueLine(g);
  await endsWithScroll(g, "the one who stayed");
});

test("two Continues of the reward line in one tick reward once; a full pack drops the pearls", async (t) => {
  const f = actor(t, { full: true });
  await until(f, REWARD_LINE);
  await f.connection.dispatch([continuePacket(f), continuePacket(f)]);
  h.ticks(f, 3);
  assert.equal(fishing(f), 7175);
  assert.equal(varp(f, 101), 1);
  assert.equal(pearls(f), 0);
  const ground = h.core.ItemOnGroundManager.getGroundItem(f.player.getUsername(), I.OYSTER_PEARLS, f.player.getLocation(), null);
  assert.equal(ground?.getItem().getAmount(), 1);
});
