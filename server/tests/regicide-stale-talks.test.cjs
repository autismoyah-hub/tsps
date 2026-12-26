// Run after `yarn build`: node --test tests/regicide-stale-talks.test.cjs
// Regicide's talks belong to where they were begun. Each is left at its steps, by each way out, and then answered: nothing
// more of it may happen. Ours: no public recording shows a player leaving any of them. Real packets, plugins, cache and map.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const h = require("./quest-capture-harness.cjs");

const BITS = "quest.regicide.varp329";
const NPC = { KOFTIK: 3413, CHEMIST: 1146, HINING: 3437, LATHAS: 9228, IORWERTH: 638, TRACKER: 889, LAZY_GUARD: 1114, ARIANWYN: 3432 };
const ITEM = { IORWERTHS_MESSAGE: 3207, PENDANT: 3208, BOOK: 3230, RABBIT: 3228, COINS: 995, DAGGER: 1205, LAW: 563, AIR: 556, FIRE: 554, TABLET: 8007 };
const AT = { lathas: [2579, 3292, 1], koftik: [2012, 4713, 1], iorwerth: [2205, 3252, 0], tracker: [2242, 3150, 0],
  chemist: [2934, 3207, 0], catapult: [2183, 3188, 0], road: [2600, 3297, 0], hining: [2186, 3150, 0] };
const LUMBRIDGE = [3222, 3218, 0];
const LETTER = 463, BANK = 12;
const OTHER = "Another matter.";
let core;

before(async () => {
  h.key = "regicide";
  await h.setup([...Object.values(AT), LUMBRIDGE, [3213, 3424]].map(([x, y]) => [x, y]));
  core = h.core;
});
after(() => h.teardown());

const PLAN = "I assume you have a plan?";
/** name -> where, at what stage and with what it is held, and the picks its menus are answered with. */
const TALKS = {
  "Lathas's start": { at: "lathas", npc: NPC.LATHAS, stage: 1, picks: [PLAN, "Yes."] },
  "Koftik's food": { at: "koftik", npc: NPC.KOFTIK, stage: 2, picks: ["Yes please."] },
  "Iorwerth's first talk": { at: "iorwerth", npc: NPC.IORWERTH, stage: 3 },
  "the tracker's refusal": { at: "tracker", npc: NPC.TRACKER, stage: 4 },
  "Iorwerth's pendant": { at: "iorwerth", npc: NPC.IORWERTH, stage: 5 },
  "the tracker and the pendant": { at: "tracker", npc: NPC.TRACKER, stage: 5, items: [ITEM.PENDANT] },
  "the tracker's tip": { at: "tracker", npc: NPC.TRACKER, stage: 7 },
  "Iorwerth's book": { at: "iorwerth", npc: NPC.IORWERTH, stage: 10 },
  "Iorwerth's lost book": { at: "iorwerth", npc: NPC.IORWERTH, stage: 11 },
  "Iorwerth's ingredients": { at: "iorwerth", npc: NPC.IORWERTH, stage: 11, bits: 1 << 4, items: [ITEM.BOOK], pick: /^I need / },
  "the Chemist": { at: "chemist", npc: NPC.CHEMIST, stage: 11, pick: /./ },
  "the guard's rabbit": { at: "catapult", npc: NPC.LAZY_GUARD, stage: 11, items: [ITEM.RABBIT] },
  "Iorwerth's scroll": { at: "iorwerth", npc: NPC.IORWERTH, stage: 12 },
  "Iorwerth's lost scroll": { at: "iorwerth", npc: NPC.IORWERTH, stage: 13 },
  Arianwyn: { at: "road", stage: 13, items: [ITEM.IORWERTHS_MESSAGE] },
  "Lathas's reward": { at: "lathas", npc: NPC.LATHAS, stage: 14, items: [ITEM.IORWERTHS_MESSAGE] },
  "General Hining": { at: "hining", npc: NPC.HINING, stage: 9 },
};

async function open(t, spec) {
  const [x, y, z] = AT[spec.at];
  const f = h.actor(t, { stage: spec.stage, at: [x + (spec.npc ? 1 : 3), y, z], items: spec.items ?? [], done: ["underground_pass"], attributes: { [BITS]: spec.bits ?? 0 } });
  for (const skill of ["AGILITY", "CRAFTING", "HITPOINTS", "MAGIC"]) {
    f.player.getSkillManager().setMaxLevels(core.Skill[skill], 60);
    f.player.getSkillManager().setCurrentLevel(core.Skill[skill], 60, false);
  }
  for (const [id, amount] of [[ITEM.LAW, 1], [ITEM.AIR, 3], [ITEM.FIRE, 1], [ITEM.TABLET, 1]]) f.player.getInventory().add(new core.Item(id, amount), false);
  if (spec.npc) {
    f.npc = h.spawn(f, spec.npc, AT[spec.at]);
    await h.talk(f, f.npc);
  } else {
    h.tick(f);
    await h.dispatch(f, { type: "move", worldX: x - 25, worldY: y, modifierFlags: 0, run: false });
    for (let i = 0; i < 14 && !h.shown(f); i++) h.tick(f);
  }
  return f;
}

const reading = (f) => f.player.getInterfaceId() === LETTER;
const ready = (f) => Boolean(h.shown(f)) || reading(f);
const CARRIED = new Set([ITEM.LAW, ITEM.AIR, ITEM.FIRE, ITEM.TABLET]);
const pack = (f) => f.player.getInventory().getItems().filter((item) => item?.getId() > 0 && !CARRIED.has(item.getId())).map((item) => `${item.getId()}x${item.getAmount()}`).join();
const state = (f) => JSON.stringify({ stage: h.stage(f), bits: Number(f.player.getAttribute(BITS)) || 0, pack: pack(f) });

/** Continues the line, closes the letter or answers the menu that is up. */
async function answer(f, spec, used) {
  const line = h.shown(f);
  if (!line) return f.connection.dispatch([{ type: "interface_close" }]).then(() => h.tick(f));
  if (line.who !== "menu") return h.continueLine(f);
  const options = line.text.split("|");
  const pick = spec.pick ? options.find((option) => spec.pick.test(option)) : (spec.picks ?? []).slice(used.at++).find((option) => options.includes(option));
  assert.ok(pick, `no answer to ${line.text}`);
  return h.choose(f, pick);
}
/** Plays `steps` answers of the talk; returns each state it had with the box that was up. */
async function advance(f, spec, steps) {
  const used = { at: 0 }, states = [];
  for (let idle = 0; states.length < steps && idle < 6;) {
    if (!ready(f)) { idle++; h.tick(f); continue; }
    idle = 0;
    states.push(state(f));
    await answer(f, spec, used);
  }
  return { states, used };
}

const move = (f, tile) => f.player.moveTo(new core.Location(...tile));
const press = (f, widgetId, slot = -1) => f.connection.dispatch([{ type: "widget_action", widgetId, groupId: widgetId >>> 16, childId: widgetId & 0xffff, slot, buttonNum: 1 }]);
/** The ways out of a talk. `covers`: the player stays, and what has opened over the talk stays too. */
const EXITS = {
  "moved far": (f) => move(f, LUMBRIDGE),
  "moved a tile": (f) => { const at = f.player.getLocation(); move(f, [at.getX() + 1, at.getY(), at.getZ()]); },
  "moved with the NPC gone": (f) => { if (f.npc) core.World.getNpcs().remove(f.npc); move(f, LUMBRIDGE); },
  "a forced move": (f) => core.TaskManager.submit(new core.ForceMovementTask(f.player, 5,
    new core.ForceMovement(f.player.getLocation().clone(), new core.Location(2, 0, 0), 0, 150, 0, -1))),
  "a teleport spell": (f) => press(f, core.CacheDefinitions.getSpellByName("Varrock Teleport").widgetId),
  "a teleport tablet": (f) => f.connection.dispatch([{ type: "inventory_action", widgetId: 149 << 16, slot: f.player.getInventory().getSlotForItemId(ITEM.TABLET), itemId: ITEM.TABLET, option: "Break" }]),
  "a death": (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
};
const COVERS = {
  "another box": { open: (f) => f.player.getDialogueManager().startDialogues(new core.DialogueChainBuilder().add(new core.StatementDialogue(0, OTHER))),
    stays: (f) => h.shown(f)?.text === OTHER },
  "a window": { open: (f) => f.player.getPacketSender().sendInterface(BANK), stays: (f) => f.player.getInterfaceId() === BANK },
  "an amount prompt": { open: (f) => { f.player.setEnteredAmountAction({ execute() {} }); f.player.getPacketSender().sendEnterAmountPrompt("How many?"); },
    stays: (f) => f.player.getEnteredAmountAction() != null },
};

/** Steps worth leaving at: the first, the last, and each whose state differs from the one before or after it. */
const telling = (states, end) => states.map((had, step) => step).filter((step) => step === 0 || step === states.length - 1
  || states[step] !== (states[step + 1] ?? end) || states[step] !== states[step - 1]);

for (const [name, spec] of Object.entries(TALKS)) {
  test(`${name}: answered after leaving, nothing more of it happens`, async (t) => {
    const whole = await open(t, spec);
    const { states } = await advance(whole, spec, spec.pick ? 12 : 60);
    assert.ok(states.length > 1, `it plays (${states.length} steps)`);
    const faults = [];
    const leaveAt = async (step, how, leave, stays) => {
      const f = await open(t, spec);
      const { used } = await advance(f, spec, step);
      if (!ready(f)) return;
      const had = state(f), shown = h.shown(f)?.text;
      await leave(f);
      // Answered in the tick the player left in, before anything else looks at them.
      if (shown && h.shown(f)?.text === shown) await answer(f, spec, used);
      const window = reading(f);
      if (window) await f.connection.dispatch([{ type: "interface_close" }]);
      h.ticks(f, 6);
      const now = state(f);
      if (how === "a death" ? JSON.parse(now).stage !== JSON.parse(had).stage || JSON.parse(now).bits !== JSON.parse(had).bits : now !== had) faults.push(`${how} at ${step}: ${had} -> ${now}`);
      if (stays ? !stays(f) : h.shown(f)) faults.push(`${how} at ${step}: ${stays ? "what covered it is gone" : `still says ${h.shown(f).text}`}`);
    };
    for (const step of telling(states, state(whole))) {
      for (const [how, leave] of Object.entries(EXITS)) await leaveAt(step, how, leave);
      // The king's last line closed where the player stands completes the quest, as walking off does (regicide-talk).
      if (spec.stage === 14 && step === states.length - 1) continue;
      for (const [how, { open: cover, stays }] of Object.entries(COVERS)) if (step === 0 || step === states.length - 1) await leaveAt(step, how, cover, stays);
    }
    assert.deepEqual(faults, []);
  });
}

test("a walk off the chat ends it as before", async (t) => {
  const f = await open(t, TALKS["Iorwerth's pendant"]);
  const at = f.player.getLocation();
  await h.dispatch(f, { type: "move", worldX: at.getX() + 1, worldY: at.getY(), modifierFlags: 0, run: false });
  h.ticks(f, 4);
  assert.equal(h.shown(f), null);
  assert.equal(pack(f), "");
});

test("the run orb and an emote close the chat, and nothing more of it happens", async (t) => {
  for (const packet of [{ type: "varp_transmit", varpId: 173, value: 1 }, { type: "emote", index: 0, loop: false }]) {
    const f = await open(t, TALKS["Iorwerth's pendant"]);
    await f.connection.dispatch([packet]);
    h.ticks(f, 4);
    assert.equal(h.shown(f), null, packet.type);
    assert.equal(pack(f), "", packet.type);
  }
});
