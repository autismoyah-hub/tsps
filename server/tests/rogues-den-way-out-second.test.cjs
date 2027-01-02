"use strict";
// From server/: yarn build && node --test tests/rogues-den-way-out-second.test.cjs
//
// Second look at the way out of Rogues' Den: a window that is busy itself over Brian's talk, and a real logout with each of
// his boxes open. Real packets, every plugin.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, send, AWAY, widget, readyToTeleport, queuedLogout, each } = require("./helpers/tears-of-guthix-interrupts.cjs");
const { PlayerSave } = require("../dist/game/entity/impl/player/persistence/PlayerSave");

const BUSY = 12393, JEWEL = 5561, CRATE = 21307, BOX = 229, BOND_MAIN = 861;
const BOND_POUCH = [109, 37]; // the Account tab's "Bond Pouch"
const MAZE = [2992, 5055, 1], LOBBY = [3056, 4988, 1];
const unit = (name) => require(`../plugins/minigames/roguesden/${name}.RoguesDen`);

let Run;
before(async () => {
  await h.setup([MAZE, LOBBY], { definitions: true });
  Run = unit("Run");
  unit("Common").scan();
});
after(h.teardown);

const out = (f) => f.player.getPacketSender();
const busy = (f) => out(f).getVarbit(BUSY);
const chat = (f) => out(f).getChatboxGroupId();
const flush = (f) => out(f).flushAfterInterfaceRemoval();
const ticks = (f, count = 1) => { for (let i = 0; i < count; i++) { h.tick(f); flush(f); } };
const click = async (f, packet) => { await send(f, packet); flush(f); };
const proceed = (f) => click(f, { type: "dialogue_continue", widgetId: (chat(f) << 16) | (chat(f) === BOX ? 4 : 5), childIndex: -1 });
const search = (f) => click(f, { type: "inventory_action", widgetId: 3214, slot: 2, itemId: CRATE, option: "Search" });

/** Caught with ten levels drained in each skill and a crate in the pack, and `count` ticks on: Brian speaks at 5. */
function caught(t, count) {
  const f = h.actor(t, { at: MAZE }), { Skill, Item } = h.core;
  f.player.setNeedsPlacement(false);
  for (const skill of ["THIEVING", "AGILITY"]) f.player.getSkillManager().setMaxLevels(Skill[skill], 60).setCurrentLevel(Skill[skill], 60);
  const run = Run.start(f.player);
  run.pastFirstPendulum = true;
  run.drain("THIEVING", 10);
  run.drain("AGILITY", 10);
  f.player.getInventory().setItem(0, new Item(JEWEL, 1));
  f.player.getInventory().setItem(2, new Item(CRATE, 1));
  Run.leave(f.player, { lead: [{ anim: 1113 }] });
  ticks(f, count);
  return f;
}

// Live is busy for as long as the bond window is up (rsprox.com 6298958ffe9e4a2f8feb9f0efce9b73f t6-25).
test("the bond window over Brian's box stays busy when a refused teleport spell ends his talk", async (t) => {
  const f = caught(t, 5);
  readyToTeleport(f);
  await proceed(f);
  assert.equal(chat(f), BOX);
  await click(f, widget(...BOND_POUCH));
  assert.deepEqual([f.player.getInterfaceId(), chat(f), busy(f)], [BOND_MAIN, BOX, 1]);
  ticks(f);
  await AWAY["a teleport spell"](f);
  flush(f);
  ticks(f, 2);
  assert.deepEqual([f.player.getInterfaceId(), chat(f)], [BOND_MAIN, -1], "the spell closes his box and not the window");
  assert.equal(busy(f), 1, "the window is still up");
  await click(f, { type: "interface_close" });
  ticks(f, 2);
  assert.deepEqual([f.player.getInterfaceId(), busy(f)], [-1, 0]);
});

test("a real logout at any moment of the way out: the lobby, paid once, the crate kept, not busy", async () => {
  const moments = { ...Object.fromEntries([0, 1, 2, 3, 4, 5].map((n) => [`tick ${n}`, [n]])), "his box": [5, proceed], "the crate's menu": [5, search] };
  for (const [name, [count, go]] of Object.entries(moments)) await each(async (t) => {
    const f = caught(t, count), { Skill } = h.core, sm = f.player.getSkillManager();
    const before = count < 5 ? sm.getExperience(Skill.THIEVING) : sm.getExperience(Skill.THIEVING) - 18;
    await go?.(f);
    f.player.requestLogout();
    queuedLogout(f);
    flush(f);
    const { position } = PlayerSave.fromPlayer(f.player);
    assert.deepEqual([position.x, position.y, position.z], LOBBY, name);
    assert.deepEqual([busy(f), f.player.getInventory().getAmount(CRATE), f.player.getInventory().getAmount(JEWEL)], [0, 1, 0], name);
    assert.equal(sm.getExperience(Skill.THIEVING) - before, 18, name);
    assert.equal(Run.runOf(f.player), null, name);
  });
});
