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
const levelUps = (f) => f.messages.filter(({ text }) => /advanced your Fishing level/.test(text)).length;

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

const LEAVE = {
  "walking off": (f) => f.connection.dispatch([{ type: "move", worldX: 2718, worldY: 3303, modifierFlags: 0, run: false }]),
  "a teleport": (f) => h.core.TeleportHandler.teleport(f.player, new h.core.Location(3222, 3218, 0), h.core.TeleportType.NORMAL, false),
  "a death": (f) => f.player.appendDeath(),
};
const settled = (f) => !f.player.isTeleportingReturn() && !f.player.isDyingReturn();

/** The reward is in; the scroll is up and stays up, and only its closing brings the level-up. */
function endsWithScroll(f, message) {
  h.ticks(f, 20);
  assert.ok(settled(f), message);
  assert.equal(f.player.getInterfaceId(), SCROLL, `${message}: the scroll is still up`);
  assert.deepEqual([h.stage(f), fishing(f), congratulated(f), levelUps(f)], [12, 7175, 1, 0], message);
  assert.deepEqual(f.wire, ["quest jingle", "scroll"], message);
  f.player.getPacketSender().sendInterfaceRemoval();
  h.ticks(f, 4);
  assert.equal(levelUps(f), 1, `${message}: the level-up, once the scroll is closed`);
  assert.deepEqual(f.wire, ["quest jingle", "scroll", "window closed", "level-up jingle"], message);
}

for (const [how, leave] of Object.entries(LEAVE)) {
  test(`${how} before the reward keeps stage 11; after it the scroll still comes, once, and then the level-up`, async (t) => {
    const early = actor(t);
    await until(early, REWARD_LINE);
    await leave(early);
    h.ticks(early, 20);
    assert.deepEqual([h.stage(early), pearls(early), fishing(early), levelUps(early)], [11, 0, 0, 0]);
    assert.deepEqual(early.wire, []);

    for (const line of ["Thanks!", LAST_LINE]) {
      const f = actor(t);
      await until(f, line);
      await leave(f);
      endsWithScroll(f, line);
    }
  });
}

test("a teleport on any tick from the reward line to the last one never has its landing close the scroll", async (t) => {
  for (let at = 0; at < 9; at++) {
    for (const first of ["teleport", "continue"]) {
      const f = actor(t);
      await until(f, REWARD_LINE);
      const message = `tick ${at}, ${first} first`;
      // A Continue every third tick, as the recording's (t914, t917, t920).
      for (let i = 0; i <= at; i++) {
        const group = f.player.getPacketSender().getChatboxGroupId();
        const next = () => i % 3 === 2 && f.connection.dispatch([{ type: "dialogue_continue", widgetId: (group << 16) | 5, childIndex: -1 }]);
        if (i === at && first === "teleport") LEAVE["a teleport"](f);
        await next();
        if (i === at && first === "continue") LEAVE["a teleport"](f);
        h.tick(f);
      }
      assert.deepEqual(f.wire, [], `${message}: nothing while the teleport is under way`);
      if (at >= 3) endsWithScroll(f, message);
      else {
        h.ticks(f, 20);
        assert.deepEqual([h.stage(f), fishing(f), f.wire.length], [11, 0, 0], `${message}: the teleport ended the talk first`);
      }
    }
  }
});

test("leaving for a talk with Holgart, the scroll waits until that is over", async (t) => {
  const f = actor(t);
  const holgart = h.spawn(f, 5071, [2717, 3303, 0]);
  await until(f, "Thanks!");
  await h.talk(f, holgart);
  assert.ok(h.shown(f));
  h.ticks(f, 6);
  assert.deepEqual([f.wire, congratulated(f), levelUps(f)], [[], 0, 0]);
  await LEAVE["walking off"](f);
  endsWithScroll(f, "after Holgart");
});

test("a logout after the reward keeps it, and nothing is left to run", async (t) => {
  const f = actor(t);
  await until(f, "Thanks!");
  h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
  f.player.getDialogueManager().reset();
  h.ticks(f, 6);
  assert.deepEqual([h.stage(f), pearls(f), scrolls(f), congratulated(f)], [12, 1, 0, 0]);
});

test("a logout while the scroll waits for a teleport or a respawn leaves nothing to run", async (t) => {
  for (const how of ["a teleport", "a death"]) {
    const f = actor(t);
    await until(f, "Thanks!");
    await LEAVE[how](f);
    h.tick(f);
    // As World removes one: the logout event, then the player is gone.
    h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() });
    f.player.setRegistered(false);
    h.ticks(f, 20);
    assert.deepEqual([h.stage(f), pearls(f), fishing(f), congratulated(f), levelUps(f)], [12, 1, 7175, 0, 0], how);
    assert.deepEqual(f.wire, [], how);
  }
});

test("two Continues of the reward line in one tick reward once; a full pack drops the pearls", async (t) => {
  const f = actor(t, { full: true });
  await until(f, REWARD_LINE);
  const packet = { type: "dialogue_continue", widgetId: (231 << 16) | 5, childIndex: -1 };
  await f.connection.dispatch([packet, packet]);
  h.ticks(f, 3);
  assert.equal(fishing(f), 7175);
  assert.equal(varp(f, 101), 1);
  assert.equal(pearls(f), 0);
  const ground = h.core.ItemOnGroundManager.getGroundItem(f.player.getUsername(), I.OYSTER_PEARLS, f.player.getLocation(), null);
  assert.equal(ground?.getItem().getAmount(), 1);
});
