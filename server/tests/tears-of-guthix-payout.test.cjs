const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, BESIDE_JUNA, widget, logout } = require("./helpers/tears-of-guthix-interrupts.cjs");
const { Server } = require("../dist/Server");
const Cave = require("../plugins/minigames/tearsofguthix/Cave.TearsOfGuthix");

const EQUIPMENT = (161 << 16) | 80;
const BUSY = 12393;
const BOWL = 4704;
const panel = ({ player }) => player.getPacketSender().getSubInterfaceAt(EQUIPMENT);
const held = (player) => player.getEquipment().getSlot(h.core.Equipment.WEAPON_SLOT);
const xp = (player) => player.getSkillManager().getExperience(h.core.Skill.ATTACK);

before(async () => {
  h.key = "tears_of_guthix";
  await h.setup([[3252, 9516]], { definitions: true });
});
after(h.teardown);

function actor(t) {
  const f = h.actor(t, { stage: 2, at: BESIDE_JUNA, done: [], attributes: { "account:onboarded": true } });
  f.player.setAttribute("quest.points", 50);
  h.ticks(f, 2);
  return f;
}

function visit(t) {
  const f = actor(t);
  Cave.enter(f.player);
  assert.equal(held(f.player), BOWL);
  assert.equal(panel(f).groupId, 276);
  return f;
}

// Use the real walk and both tasks. Stream timing is covered by tears-of-guthix-live-parity.
function outside(t) {
  const f = visit(t);
  const game = Cave._test.games.get(f.player);
  h.ticks(f, 12);
  assert.equal(game.started, true);
  game.tears = 10;
  Cave.finish(f.player);
  for (let n = 0; n < 16 && !game.outside; n++) h.tick(f);
  assert.equal(game.outside, true);
  return f;
}

function unpaid({ player }, blocked = false) {
  assert.equal(Cave.isPlaying(player), false);
  assert.equal(held(player), -1);
  assert.equal(player.getInventory().getAmount(BOWL), 0);
  assert.equal(h.core.World.getItems().some(item => item.getItem().getId() === BOWL), false);
  assert.equal(player.getMovementQueue().isMovementBlocked(), blocked);
  assert.equal(player.hasFlag("movement:ignore-clipping"), false);
  assert.equal(player.getAttribute(Cave.LAST_VISIT_ATTRIBUTE), undefined);
  assert.equal(player.getAttribute("tears-of-guthix:personal-best") ?? 0, 0);
  assert.equal(xp(player), 0);
}

for (const [name, interrupt] of Object.entries({
  "zero HP": ({ player }) => player.getSkillManager().setCurrentLevel(h.core.Skill.HITPOINTS, 0, false),
  "cancelled teleport": ({ player }) => { player.setTeleporting(true); player.setTeleporting(false); },
  "unregistered": ({ player }) => player.setRegistered(false),
  "busy rewrite": ({ player }) => player.getPacketSender().sendVarbit(BUSY, 1),
  "movement only": ({ player }) => player.getMovementQueue().setBlockMovement(true),
  "logout": logout,
  "XP locked": ({ player }) => player.setAttribute(h.core.SkillManager.XP_LOCKED_ATTRIBUTE, true),
})) {
  test("after the drink starts: " + name, (t) => {
    const f = outside(t);
    h.ticks(f, 3);
    const game = Cave._test.games.get(f.player);
    assert.equal(game.tabsRestored, true);
    interrupt(f);
    try {
      h.ticks(f, 6);
      unpaid(f, name === "movement only");
      if (name === "busy rewrite") assert.equal(f.player.getPacketSender().getVarbit(BUSY), 1);
    } finally {
      if (name === "unregistered") f.player.setRegistered(true);
    }
  });
}

test("a queued Juna visit interrupted during entry returns the loan", async (t) => {
  const f = actor(t);
  await h.clickObject(f, 3193, [3252, 9516]);
  for (let i = 0; i < 20 && !Cave.isPlaying(f.player); i++) {
    if (h.shown(f)?.who === "menu") await h.choose(f, "Okay...");
    else await h.continueLine(f);
  }
  assert.equal(held(f.player), BOWL);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), true);
  f.player.setTeleporting(true);
  f.player.setTeleporting(false);
  h.ticks(f, 12);
  unpaid(f);
});

test("a capped account keeps the week and sees no personal best", (t) => {
  const f = outside(t);
  for (const skill of h.core.Skill.values()) {
    f.player.getSkillManager().setExperience(skill, h.core.SkillManager.MAX_EXPERIENCE);
  }
  h.ticks(f, 8);
  assert.equal(Cave.isPlaying(f.player), false);
  assert.equal(held(f.player), -1);
  assert.equal(f.player.getAttribute(Cave.LAST_VISIT_ATTRIBUTE), undefined);
  assert.equal(f.player.getAttribute("tears-of-guthix:personal-best") ?? 0, 0);
});

test("a replacement weapon and hold survive the end of the entry walk", (t) => {
  const f = visit(t);
  const { player } = f;
  const sword = 1277; // bronze sword
  player.getEquipment().setItem(h.core.Equipment.WEAPON_SLOT, new h.core.Item(sword, 1));
  player.getMovementQueue().setBlockMovement(true);
  h.ticks(f, 14);
  assert.equal(Cave.isPlaying(player), false);
  assert.equal(held(player), sword);
  assert.equal(player.getMovementQueue().isMovementBlocked(), true);
  assert.equal(player.hasFlag("movement:ignore-clipping"), false);
});

test("queued Play redraws the panel and cleanup respects a newer tab and bank", async (t) => {
  const f = actor(t);
  f.player.setAttribute("account:onboarded", false);
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  await new Promise(resolve => setImmediate(resolve));
  Cave.enter(f.player);
  const first = panel(f);
  assert.equal(first.groupId, 276);
  await f.connection.dispatch([widget(378, 72)]);
  f.connection.processTurnPackets();
  assert.notEqual(panel(f), first);
  assert.equal(panel(f).groupId, 276);
  const sender = f.player.getPacketSender();
  sender.sendTabInterface(80, 77);
  const replacement = panel(f);
  sender.sendInterface(12);
  Cave.finish(f.player);
  h.ticks(f, 9);
  assert.equal(panel(f), replacement);
  assert.equal(f.player.getInterfaceId(), 12);
  assert.equal(Cave.isPlaying(f.player), false);
});

test("unrelated queued tab clicks leave a single lowest-skill payout", async (t) => {
  const f = outside(t);
  await f.connection.dispatch([widget(239, 15), widget(161, 62)]);
  h.ticks(f, 20);
  assert.equal(xp(f.player), 100);
  assert.equal(f.player.getAttribute(Cave.LAST_VISIT_ATTRIBUTE).day, Cave.today());
  assert.equal(held(f.player), -1);
  assert.equal(Cave.isPlaying(f.player), false);
});

test("a cancelled shutdown after persistence retires the drink and keeps the new hold", async (t) => {
  const f = outside(t);
  const task = Cave._test.games.get(f.player).timer;
  f.player.getMovementQueue().setBlockMovement(true);
  let persisted = false;
  const expected = new Error("cancel test shutdown");
  const report = console.error;
  const log = t.mock.method(console, "error", (...args) => {
    if (!args.includes(expected)) report(...args);
  });
  await new Promise(resolve => Server.shutdown("test", {
    afterPersist() { persisted = true; throw expected; },
    onCancelled: resolve,
  }));
  log.mock.restore();
  assert.equal(persisted, true);
  assert.equal(Server.shuttingDown, false);
  h.ticks(f, 20);
  unpaid(f, true);
  assert.equal(task.isRunning(), false);
});
