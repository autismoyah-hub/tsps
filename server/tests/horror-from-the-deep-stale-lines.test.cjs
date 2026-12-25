// Horror from the Deep: a talk belongs to where it was begun. Every line and menu of every talk of the quest is left at
// each of its steps, by each way out, and then answered: nothing more of the talk may happen.
// Ours: no public recording shows a player leaving any of them.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const H = require("./horror-from-the-deep-harness.cjs");
const { h, alone, enter, where, flags, bosses, npcFor, NPC, FLAG, BRIDGES, REPAIRED } = H;

before(H.setup);
after(() => h.teardown());

const LUMBRIDGE = [3222, 3218, 0];
const KEYED = BRIDGES | FLAG.KEY_GIVEN;
const talk = (npc, option = 1) => (f) => h.talk(f, npcFor(f, npc), option);
const start = ["With what?", "But how can I help?", "Yes.", "Where is your cousin?", "How can I fix the bridge?", "I'll see what I can do"];
/** name -> how it is begun, and the picks its menus are answered with. */
const TALKS = {
  "Larrissa's start": { open: talk(NPC.LARRISSA), picks: start },
  "Larrissa's start, refused": { open: talk(NPC.LARRISSA), picks: ["With what?", "But how can I help?", "No."] },
  "Larrissa again": { stage: 1, open: talk(NPC.LARRISSA), picks: start.slice(3) },
  "Larrissa and the key": { stage: 1, flags: KEYED, items: ["LIGHTHOUSE_KEY"], open: talk(NPC.LARRISSA) },
  "Larrissa inside": { stage: 2, flags: KEYED, at: H.COPY, open: talk(NPC.LARRISSA_INSIDE) },
  "Larrissa inside again": { stage: 3, flags: KEYED, at: H.COPY, open: talk(NPC.LARRISSA_INSIDE) },
  "Larrissa and the light": { stage: 4, flags: REPAIRED, at: H.COPY, open: talk(NPC.LARRISSA_INSIDE) },
  "Larrissa afterwards": { stage: 10, open: talk(NPC.LARRISSA) },
  "Gunnjorn afterwards": { stage: 4, flags: REPAIRED, at: H.OUTPOST, open: talk(NPC.GUNNJORN) },
  "Gunnjorn's key": { stage: 1, at: H.OUTPOST, open: talk(NPC.GUNNJORN) },
  "Gunnjorn's other key": { stage: 1, flags: FLAG.KEY_GIVEN, at: H.OUTPOST, open: talk(NPC.GUNNJORN) },
  "the wall": { stage: 4, flags: REPAIRED, items: ["AIR_RUNE"], at: H.CAVE, open: (f) => H.useOnLoc(f, "AIR_RUNE", 4543, [2514, 4627]), picks: ["Yes"] },
  "the bookcase": { stage: 2, flags: KEYED | FLAG.DOOR, at: [2444, 4603, 1], open: async (f) => { await H.clickLoc(f, 4617, [2444, 4604]); h.ticks(f, 3); }, picks: ["Take all three books"] },
  "Jossik in the cave": { stage: 4, flags: REPAIRED | FLAG.WALL, at: H.JOSSIK, open: talk(NPC.JOSSIK_HURT) },
  "Jossik and the mother": { stage: 5, flags: REPAIRED | FLAG.WALL, at: H.JOSSIK, open: talk(NPC.JOSSIK_HURT) },
  "Jossik's casket": { stage: 10, items: ["RUSTY_CASKET"], at: H.UPSTAIRS, open: talk(NPC.JOSSIK), picks: ["Zamorak", "I wish it were one of the other gods.", "Zamorak", "Zamorak"] },
  "Jossik's Rewards": { stage: 10, items: ["RUSTY_CASKET"], at: H.UPSTAIRS, open: talk(NPC.JOSSIK, 4), picks: ["Saradomin", "Saradomin"] },
  "Jossik without the casket": { stage: 10, at: H.UPSTAIRS, open: talk(NPC.JOSSIK), picks: ["Guthix", "I wish it were one of the other gods.", "Guthix", "Guthix"] },
  "Jossik afterwards": { stage: 10, flags: FLAG.BOOK, at: H.UPSTAIRS, open: talk(NPC.JOSSIK), picks: ["Have you found any more prayerbooks?"] },
};
const give = (f, item, amount) => f.player.getInventory().adds(H.idOf(item), amount);
const press = (f, widgetId, slot = -1) => f.connection.dispatch([{ type: "widget_action", widgetId, groupId: widgetId >>> 16, childId: widgetId & 0xffff, slot, buttonNum: 1 }]);
const statement = (f) => f.player.getDialogueManager().startDialogues(new h.core.DialogueChainBuilder().add(new h.core.StatementDialogue(0, OTHER)));
const OTHER = "Another matter.";
const QUEST_ITEMS = ["LIGHTHOUSE_KEY", "RUSTY_CASKET", "AIR_RUNE"];
/** `stays`: the player is still there, so the talk goes on if its box is still up; `chat`: another one takes its place. */
const EXITS = {
  "moved far": { leave: (f) => H.moveTo(f, LUMBRIDGE) },
  "moved one tile": { leave: (f) => { const [x, y, z] = where(f); H.moveTo(f, [x, y - 1, z]); } },
  "the NPC gone and the player moved": { leave: (f) => { for (const npc of f.npcs.splice(0)) h.core.World.getNpcs().remove(npc); H.moveTo(f, LUMBRIDGE); } },
  "a teleport spell": { prepare: (f) => { give(f, "LAW_RUNE", 1); give(f, "AIR_RUNE", 3); give(f, "FIRE_RUNE", 1); },
    leave: (f) => press(f, h.core.CacheDefinitions.getSpellByName("Varrock Teleport").widgetId) },
  "a teleport tablet": { prepare: (f) => give(f, "VARROCK_TELEPORT", 1), leave: (f) => {
    const itemId = H.idOf("VARROCK_TELEPORT");
    return f.connection.dispatch([{ type: "inventory_action", widgetId: 149 << 16, slot: f.player.getInventory().getSlotForItemId(itemId), itemId, option: "Break" }]);
  } },
  "a real death": { leave: (f) => { f.player.setHitpoints(0); f.player.appendDeath(); } },
  "a logout": { leave: (f) => { h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() }); f.player.setRegistered(false); h.core.TaskManager.cancelTasks(f.player); } },
  "a one-tile walk": { leave: (f) => { const [x, y] = where(f); return H.walk(f, [x - 1, y]); } },
  "a long walk": { leave: (f) => { const [x, y] = where(f); return H.walk(f, [x - 3, y]); } },
  Escape: { leave: (f) => f.connection.dispatch([{ type: "interface_close" }]) },
  "another chat": { chat: true, leave: statement },
  "a full pack": { stays: true, full: true, leave: H.fill },
  "its items gone": { stays: true, leave: (f) => { for (const item of QUEST_ITEMS) f.player.getInventory().deleteNumber(H.idOf(item), H.has(f, item)); } },
  "the run orb": { stays: true, leave: (f) => f.connection.dispatch([{ type: "varp_transmit", varpId: 173, value: 1 }]) },
  "an emote": { stays: true, leave: (f) => f.connection.dispatch([{ type: "emote", index: 0, loop: false }]) },
  "a side tab's emote": { stays: true, leave: (f) => press(f, (216 << 16) | 2, 2) },
};

const RUNES = new Set(["AIR_RUNE", "FIRE_RUNE", "LAW_RUNE", "VARROCK_TELEPORT"]);
const pack = (f) => f.player.getInventory().getItems().map((item) => item?.getId?.() ?? -1).filter((id) => id > 0).join();
const state = (f) => ({ stage: h.stage(f), flags: flags(f), pack: pack(f), bosses: bosses(f).length, window: f.player.getInterfaceId() });
const line = (f) => h.shown(f);

async function answer(f, spec, used) {
  const shown = line(f);
  if (!shown) return h.tick(f);
  if (shown.who !== "menu") return h.continueLine(f);
  const options = shown.text.split("|"), picks = spec.picks ?? [];
  const pick = picks.slice(used.at).find((option) => options.includes(option));
  assert.ok(pick, `no answer to ${shown.text}`);
  used.at = picks.indexOf(pick, used.at) + 1;
  return h.choose(f, pick);
}
/** Plays the talk for `steps` answers; returns how many it took. */
async function advance(f, spec, steps) {
  const used = { at: 0 };
  let taken = 0;
  for (let idle = 0; taken < steps && idle < 6;) {
    if (!line(f)) { idle++; h.tick(f); continue; }
    if (line(f).who === "menu" && !(spec.picks ?? []).slice(used.at).some((pick) => line(f).text.split("|").includes(pick))) break;
    idle = 0;
    taken++;
    await answer(f, spec, used);
  }
  return { taken, used };
}

for (const [name, spec] of Object.entries(TALKS)) {
  test(`${name}: answered after leaving, nothing more of it happens`, async () => {
    let goal = null;
    const count = await alone(async (own) => {
      const f = enter(own, spec);
      await spec.open(f);
      const { taken } = await advance(f, spec, 60);
      goal = state(f);
      for (const boss of bosses(f)) h.core.World.getNpcs().remove(boss);
      return taken;
    });
    assert.ok(count > 1, `the talk plays (${count} steps)`);
    const faults = [];
    for (const [how, exit] of Object.entries(EXITS)) {
      for (let step = 0; step < count; step++) await alone(async (own) => {
        const f = enter(own, spec);
        exit.prepare?.(f);
        await spec.open(f);
        const { used } = await advance(f, spec, step);
        const shown = line(f), had = state(f);
        if (!shown) return;
        await exit.leave(f);
        const spent = exit.prepare ? null : had.pack;
        // The box still on screen is answered at once; what the exit itself closes stays closed.
        if (!exit.stays && line(f)?.text === shown.text) await answer(f, spec, used);
        if (!exit.stays) {
          h.ticks(f, 12);
          const now = state(f);
          if (now.stage !== had.stage || now.flags !== had.flags || now.bosses !== had.bosses) faults.push(`${how} at ${step}: ${JSON.stringify(had)} -> ${JSON.stringify(now)}`);
          if (spent !== null && how !== "a real death" && now.pack !== spent) faults.push(`${how} at ${step}: pack ${spent} -> ${now.pack}`);
          if (exit.chat ? line(f)?.text !== OTHER : line(f)) faults.push(`${how} at ${step}: still says ${line(f)?.text}`);
          if (now.window > 0 && now.window !== had.window && how !== "a real death") faults.push(`${how} at ${step}: opened ${now.window}`);
        } else {
          h.ticks(f, 3);
          // Played on: a full pack takes no more, and nothing goes further than the talk undisturbed.
          const slots = f.player.getInventory().getFreeSlots();
          for (let left = 40; left > 0 && line(f); left--) await answer(f, spec, used);
          h.ticks(f, 12); // a boss called by it has arrived
          const now = state(f);
          if (now.stage > goal.stage) faults.push(`${how} at ${step}: stage ${now.stage}`);
          if (exit.full && f.player.getInventory().getFreeSlots() !== slots && !name.includes("casket") && !name.includes("Rewards") && name !== "the wall") faults.push(`${how} at ${step}: ${slots} slots to ${f.player.getInventory().getFreeSlots()}`);
          if (how === "its items gone" && name === "Larrissa and the key" && now.stage !== had.stage) faults.push(`${how} at ${step}: stage ${had.stage} to ${now.stage}`);
        }
        assert.equal(f.player.getMovementQueue().isMovementBlocked() && f.player.getHitpoints() > 0 && !f.player.isTeleportingReturn(), false, `${how} at ${step}: free to walk`);
        for (const boss of bosses(f)) h.core.World.getNpcs().remove(boss);
      });
    }
    assert.deepEqual(faults, []);
  });
}

test("a talk goes on for a player who stays, though its NPC has left the world", async (t) => {
  const f = enter(t, { stage: 1, flags: KEYED, items: ["LIGHTHOUSE_KEY"] });
  const larrissa = h.spawn(f, NPC.LARRISSA, [2509, 3634, 0]);
  await h.talk(f, larrissa);
  h.core.World.getNpcs().remove(larrissa);
  const lines = await H.play(f);
  assert.equal(lines.length, 3);
  assert.equal(h.stage(f), 2);
  assert.ok(!H.said(f).includes("I can't reach that!"));
});
