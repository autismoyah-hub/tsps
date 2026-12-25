// Run after `yarn build`: node --test tests/fremennik-trials-scene-chats.test.cjs
//
// Each scene of the quest and each talk that comes by itself has its own chat. Another one that opens on any tick (a talk, a message
// box, a menu, an item box; over the scene's own line or after it was closed) ends the scene: nothing of it advances, whatever it
// started is stopped, and the new chat stays as it is. Ours: no public recording shows one opening in these scenes.
require("./helpers/clean-hook-log.cjs");
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const lab = require("./helpers/fremennik-trials-interrupts.cjs");
const { h, KEY, TRIAL, REGIONS, bits, each, send, equip, clickObject, startTalk, actor, trial, amount, saved } = lab;

let I, N;
before(async () => {
  await h.setup(REGIONS, { definitions: true });
  I = h.core.ItemIdentifiers;
  N = h.core.NpcIdentifiers;
});
after(h.teardown);

const LOOP = 1321, BUSY = 12393;
const sender = (f) => f.player.getPacketSender(), manager = (f) => f.player.getDialogueManager();
/** What another plugin can open, at once. */
const CHATS = {
  "a talk": (f) => h.PM.emitCustomEvent("npc-dialogue:start", { player: f.player, npcId: N.BRUNDT_THE_CHIEFTAIN }),
  "a message box": (f) => sender(f).sendChatboxInterface(229).sendString("Another box.", (229 << 16) | 1),
  "a menu": (f) => { f.picked = 0; h.MultiChatboxPrompt.showPrompt("test", f.player, "Another menu", ["One", () => f.picked++, "Two", () => f.picked++]); },
  "an item box": (f) => h.core.ItemStatementDialogue.send(f.player, I.LOBSTER, "Another item."),
};
const WAYS = { "over its line": () => {}, "after a close": (f) => sender(f).sendInterfaceRemoval() };
const GROUPS = { "a message box": 229, "a menu": 219, "an item box": 193 };
const LONE_BOXES = new Set(["a message box", "an item box"]), LEVEL_UP = 233;

function record(f) {
  f.sent = [];
  for (const name of ["sendCameraShake", "sendCameraReset"]) {
    const out = sender(f), original = out[name].bind(out);
    out[name] = (...args) => { f.sent.push(name); return original(...args); };
  }
  const out = sender(f), sendVarbit = out.sendVarbit.bind(out);
  out.sendVarbit = (id, value) => { if (id === BUSY) f.busy = value; return sendVarbit(id, value); };
}
const screen = (f) => ({ group: sender(f).getChatboxGroupId(), owner: sender(f).getChatboxOwner(), line: h.shown(f)?.text ?? null, talk: manager(f).getOwner?.() ?? null });
const held = (f) => f.player.getMovementQueue().isMovementBlocked() || f.player.isUntargetable();
const heard = (f, from) => f.messages.slice(from).map(({ text }) => text).filter((text) => !/music track|Another/.test(text));

/** Opens `chat` in `way` and plays on: the player free by the next tick, and nothing of the scene ever after. */
async function broken(f, chat, way, what, { tick = h.tick, after: later = null } = {}) {
  WAYS[way](f);
  const was = saved(f), pack = lab.carried(f);
  CHATS[chat](f);
  const messages = f.messages.length, up = screen(f), animations = f.animations.length;
  if (GROUPS[chat]) assert.equal(up.group, GROUPS[chat], what);
  tick(f);
  assert.equal(held(f), false, `${what}: held`);
  for (let i = 0; i < 25; i++) {
    tick(f);
    const now = screen(f);
    assert.equal(now.group, up.group, `${what}: the chat, ${i} ticks later`);
    assert.equal(now.owner, up.owner, `${what}: whose chat, ${i} ticks later`);
    assert.equal(now.line, up.line, `${what}: its line, ${i} ticks later`);
  }
  assert.equal(held(f), false, `${what}: held`);
  assert.deepEqual(saved(f), was, what);
  assert.deepEqual(lab.carried(f), pack, what);
  assert.deepEqual(heard(f, messages), [], what);
  assert.deepEqual(f.animations.slice(animations).map(({ id }) => id).filter((id) => id !== -1 && id !== 65535), [], what);
  if (later) return later(f, up);
  // Its own continue goes on with nothing of the scene.
  if (chat === "a menu") {
    await h.choose(f, "One");
    assert.equal(f.picked, 1, what);
  } else await h.continueLine(f);
  if (chat !== "a talk") assert.equal(h.shown(f), null, `${what}: "${h.shown(f)?.text}" came after it`);
  assert.deepEqual(saved(f), was, `${what}, continued`);
}

/** Every chat in every way on each of `ticks`: `play(f, tick)` brings the scene there. */
async function sweep(start, ticks, play, check = () => {}, options = {}) {
  for (const tick of ticks) for (const chat of Object.keys(CHATS)) for (const way of Object.keys(WAYS)) await each(async (t) => {
    const f = await start(t), what = `${chat} ${way} on tick ${tick}`;
    record(f);
    await play(f, tick);
    const before = { shaking: f.sent.includes("sendCameraShake") && !f.sent.includes("sendCameraReset"), animations: f.animations.length };
    await broken(f, chat, way, what, options);
    check(f, what, before);
  });
}
const upTo = (last) => Array.from({ length: last + 1 }, (_, tick) => tick);

// ---- the lyre ----

const ON_STAGE = [2659, 3685, 0], ELSEWHERE = [2662, 3670, 0], PERFORMANCE = 18;
const playLyre = (f) => send(f, { type: "inventory_action", widgetId: 149 << 16, itemId: I.ENCHANTED_LYRE, slot: f.player.getInventory().getSlotForItemId(I.ENCHANTED_LYRE), option: "Play", optionIndex: 0 });
const withLyre = (at) => async (t) => {
  const f = actor(t, { at, trials: { BARD: 1 }, items: [I.ENCHANTED_LYRE] });
  await playLyre(f);
  assert.equal(f.messages.at(-1).text, "You withdraw your lyre.");
  return f;
};
/** The lyre is a looping animation: it has to be stopped, not left. */
const lyreStopped = (f, what) => {
  const lyre = f.animations.map(({ id }) => id).filter((id) => id >= 1318 && id <= 1321 || id === -1);
  if (lyre.includes(LOOP) || lyre.includes(1320)) assert.equal(lyre.at(-1), -1, `${what}: the lyre plays on, ${lyre}`);
  assert.equal(trial(f, "BARD"), 1, `${what}: no vote`);
  assert.deepEqual([amount(f, I.ENCHANTED_LYRE), amount(f, I.LYRE)], [1, 0], `${what}: still enchanted`);
};

test("the performance ends when any other chat opens on any tick or over either of Olaf's lines", async () => {
  await sweep(withLyre(ON_STAGE), upTo(PERFORMANCE + 1), async (f, tick) => {
    h.ticks(f, Math.min(tick, PERFORMANCE));
    if (tick >= PERFORMANCE) assert.ok(h.shown(f), "Olaf speaks");
    if (tick > PERFORMANCE) await h.continueLine(f);
  }, lyreStopped);
});

test("tuning the lyre ends when any other chat opens", async () => {
  await sweep(withLyre(ELSEWHERE), upTo(6), (f, tick) => h.ticks(f, tick), lyreStopped);
});

test("the lyre is not played while another chat is open, on the stage or off it", async () => {
  for (const at of [ON_STAGE, ELSEWHERE]) for (const [name, open] of Object.entries(CHATS)) await each(async (t) => {
    const f = actor(t, { at, trials: { BARD: 1 }, items: [I.ENCHANTED_LYRE] });
    open(f);
    const up = screen(f);
    h.PM.emitItemAction({ player: f.player, itemId: I.ENCHANTED_LYRE, slot: f.player.getInventory().getSlotForItemId(I.ENCHANTED_LYRE), clickType: 1, option: "Play", handled: false });
    assert.equal(held(f), false, name);
    h.ticks(f, 25);
    assert.equal(screen(f).group, up.group, name);
    assert.equal(trial(f, "BARD"), 1);
  });
});

test("Olaf's lines closed by the client give no vote, and a second performance does", async () => {
  await each(async (t) => {
    const f = await withLyre(ON_STAGE)(t);
    h.ticks(f, PERFORMANCE);
    sender(f).sendInterfaceRemoval();
    h.ticks(f, 3);
    lyreStopped(f, "closed");
    assert.equal(held(f), false);
    await playLyre(f);
    h.ticks(f, PERFORMANCE);
    await h.continueLine(f);
    await h.continueLine(f);
    assert.equal(trial(f, "BARD"), 2);
  });
});

// ---- Manni's contest ----

const LOST = 15, WON = 12;
const contest = (win) => async (t) => {
  const f = actor(t, { trials: { REVELLER: 1 }, flags: win ? 2 : 0, items: [I.KEG_OF_BEER] });
  startTalk(f, N.MANNI_THE_REVELLER);
  for (let i = 0; i < 20 && h.shown(f)?.who !== "menu"; i++) await h.continueLine(f);
  await h.choose(f, "Yes");
  for (let i = 0; i < 5 && h.shown(f); i++) await h.continueLine(f);
  assert.equal(held(f), true);
  return f;
};
const cameraStill = (f, what, { shaking }) => {
  assert.equal(f.sent.filter((name) => name === "sendCameraReset").length, shaking ? 1 : 0, `${what}: the camera`);
  assert.equal(trial(f, "REVELLER"), 1, `${what}: no vote`);
};
for (const win of [true, false]) test(`the contest ${win ? "won" : "lost"} ends when any other chat opens on any tick or over its first two lines`, async () => {
  const talk = win ? WON : LOST;
  await sweep(contest(win), upTo(talk + 1), async (f, tick) => {
    h.ticks(f, Math.min(tick, talk));
    if (tick > talk) { assert.ok(h.shown(f)); await h.continueLine(f); }
  }, cameraStill);
});

// ---- Koschei ----

const FORMS = [3897, 3898, 3899, 3900], ARENA = [2664, 10093, 2], BALCONY = [2667, 3692, 1], KNEELING = 11;
const koschei = (f) => [...h.core.World.getNpcs()].find((npc) => npc && FORMS.includes(npc.getId()) && npc.isRegistered() && npc.getOwner?.() === f.player);
function worldTick(f) { f.tick++; h.core.World.process(); }
const worldTicks = (f, count) => { for (let i = 0; i < count; i++) worldTick(f); };
async function next(f) {
  await f.connection.dispatch([{ type: "dialogue_continue", widgetId: (sender(f).getChatboxGroupId() << 16) | 5, childIndex: -1 }]);
  worldTick(f);
}
/** Koschei just knocked out of the form before `wanted`. */
const form = (wanted) => async (t) => {
  const f = actor(t, { at: ARENA, trials: { WARRIOR: 1 } });
  f.player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets());
  for (let i = 0; i < 70 && !koschei(f); i++) worldTick(f);
  assert.ok(koschei(f), "Koschei comes");
  for (let now = 2; now <= wanted; now++) {
    koschei(f).setHitpoints(0);
    if (now === wanted) break;
    for (let i = 0; i < 5 && !h.shown(f); i++) worldTick(f);
    await next(f);
  }
  return f;
};

test("Koschei's change lets the player go when any other chat opens, and goes on once that is closed", async () => {
  for (const wanted of [2, 4]) await sweep(form(wanted), upTo(4), (f, tick) => worldTicks(f, tick), (f, what) => {
    assert.equal(trial(f, "WARRIOR"), 1, what);
  }, { tick: worldTick, after: async (f) => {
    const what = `form ${wanted}`;
    assert.equal(f.busy, 0, `${what}: 12393`);
    assert.ok(koschei(f), what);
    sender(f).sendInterfaceRemoval();
    manager(f).reset();
    for (let i = 0; i < 6 && !(h.shown(f) || koschei(f).getCombat().getTarget() === f.player); i++) worldTick(f);
    if (h.shown(f)) await next(f);
    worldTicks(f, 2);
    assert.equal(FORMS.indexOf(koschei(f).getNpcTransformationId?.() > 0 ? koschei(f).getNpcTransformationId() : koschei(f).getId()) + 1, wanted, what);
    assert.equal(held(f), false, what);
    assert.equal(koschei(f).getCombat().getTarget(), f.player, `${what}: he fights on`);
  } });
});

test("Koschei knocked out with another chat already open stands by, and changes once it is closed", async () => {
  for (const [chat, open] of Object.entries(CHATS)) await each(async (t) => {
    const f = actor(t, { at: ARENA, trials: { WARRIOR: 1 } });
    f.player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets());
    for (let i = 0; i < 70 && !koschei(f); i++) worldTick(f);
    open(f);
    const up = screen(f);
    koschei(f).setHitpoints(0);
    for (let i = 0; i < 10; i++) {
      worldTick(f);
      assert.deepEqual(screen(f), up, `${chat}, ${i} ticks later`);
      assert.equal(held(f), false, `${chat}: held`);
    }
    sender(f).sendInterfaceRemoval();
    manager(f).reset();
    for (let i = 0; i < 6 && !h.shown(f); i++) worldTick(f);
    assert.ok(h.shown(f), `${chat}: his line`);
    assert.equal(held(f), true, `${chat}: in the change`);
    await next(f);
    worldTicks(f, 2);
    assert.equal(held(f), false, chat);
    assert.equal(koschei(f).getCombat().getTarget(), f.player, chat);
  });
});

test("the kneeling pass ends when any other chat opens on any tick: the vote kept, the player healed and free", async () => {
  const kneel = async (t) => {
    const f = await form(4)(t);
    for (let i = 0; i < 5 && !h.shown(f); i++) worldTick(f);
    await next(f);
    f.player.getSkillManager().setCurrentLevel(h.core.Skill.HITPOINTS, 1, true);
    for (let i = 0; i < 60 && trial(f, "WARRIOR") !== 2; i++) worldTick(f);
    assert.equal(trial(f, "WARRIOR"), 2, "the pass");
    return f;
  };
  await sweep(kneel, upTo(KNEELING - 1), (f, tick) => worldTicks(f, tick), (f, what) => {
    assert.equal(koschei(f), undefined, what);
    assert.equal(f.busy, 0, `${what}: 12393`);
    assert.equal(trial(f, "WARRIOR"), 2, what);
    assert.ok(f.player.getHitpoints() > 1, `${what}: ${f.player.getHitpoints()} HP`);
  }, { tick: worldTick });
});

// ---- the talks that come by themselves ----

/** Talk -> [its player, what starts it, the ticks before it comes]. A chat open by then stays, and the talk does not come. */
const DELAYED = {
  "the bouncer's welcome": () => [{ trials: { BARD: 1 }, items: [I.ENCHANTED_LYRE], at: [2667, 3683, 0] }, (f) => clickObject(f, [4148, 2667, 3683]), 1],
  "Peer at his exit": () => [{ trials: { SEER: 1, MERCHANT: 2 }, flags: 1 << 9, items: [I.SEERS_KEY], at: [2636, 3666, 0] }, (f) => clickObject(f, [4166, 2636, 3667]), 3],
  "Swensen's thanks": () => [{ trials: { NAVIGATOR: 1 }, at: [2665, 10038, 0] }, (f) => clickObject(f, [4160, 2665, 10037]), 3],
  "Swensen's rope lines": () => [{ trials: { NAVIGATOR: 1 }, at: [2654, 10026, 0] }, (f) => clickObject(f, [4161, 2655, 10027]), 3],
};
for (const [name, make] of Object.entries(DELAYED)) test(`${name}: not over a chat that opened on the way`, async () => {
  await each(async (t) => {
    const [setup, start] = make(), f = actor(t, setup);
    await start(f);
    for (let i = 0; i < 8 && !h.shown(f); i++) h.tick(f);
    assert.ok(h.shown(f), "left alone, it comes");
  });
  for (let tick = 0; tick <= make()[2]; tick++) for (const [chat, open] of Object.entries(CHATS)) await each(async (t) => {
    const [setup, start] = make(), f = actor(t, setup), what = `${chat} on tick ${tick}`;
    await start(f);
    h.ticks(f, tick);
    if (h.shown(f)) return; // it came first: an ordinary talk, replaced like any other
    open(f);
    const up = screen(f);
    h.ticks(f, 10);
    assert.deepEqual(screen(f), up, what);
  });
});

test("Brundt names the player once the scroll and any box over it are closed, but not over a chat that opens as they close", async () => {
  const scroll = async (t) => {
    const f = actor(t, { stage: 7 });
    f.player.setAttribute(`${KEY}trials`, bits(Object.fromEntries(Object.keys(TRIAL).map((name) => [name, 2]))));
    await h.talk(f, h.spawn(f, N.BRUNDT_THE_CHIEFTAIN, [2660, 3669, 0]));
    for (let i = 0; i < 12 && h.stage(f) !== 8; i++) await h.continueLine(f);
    assert.equal(h.stage(f), 8);
    h.ticks(f, 2);
    return f;
  };
  for (const [chat, open] of Object.entries({ none: null, ...CHATS })) await each(async (t) => {
    const f = await scroll(t);
    open?.(f);
    await send(f, { type: "interface_close" }); // Escape closes what is in the chatbox too
    h.tick(f);
    assert.match(h.shown(f)?.text ?? "", /^From this day onward/, chat);
  });
  for (const [chat, open] of Object.entries(CHATS)) await each(async (t) => {
    const f = await scroll(t);
    let up = null;
    sender(f).afterInterfaceRemoval(() => { open(f); up = screen(f); });
    await send(f, { type: "interface_close" });
    h.ticks(f, 10);
    assert.ok(up?.group >= 0, chat);
    // No talk, so the reward's level-up takes a box's place, as it does everywhere (SkillLevelUp.plugin.js).
    if (LONE_BOXES.has(chat)) assert.ok([up.group, LEVEL_UP].includes(screen(f).group) && screen(f).talk === null, chat);
    else assert.deepEqual(screen(f), up, chat);
    sender(f).sendInterfaceRemoval();
    manager(f).reset();
    h.tick(f);
    const request = { player: f.player, hold: false };
    h.PM.emitCustomEvent("skill-level-up:hold", request);
    assert.equal(request.hold, false, `${chat}: held`);
  });
});

test("a level-up waits for the end of a scene", async () => {
  const asks = (f) => { const request = { player: f.player, hold: false }; h.PM.emitCustomEvent("skill-level-up:hold", request); return request.hold; };
  await each(async (t) => {
    const f = await withLyre(ON_STAGE)(t);
    h.ticks(f, 5);
    assert.equal(asks(f), true, "the performance");
    CHATS["a message box"](f);
    h.tick(f);
    assert.equal(asks(f), false, "after it");
  });
  await each(async (t) => {
    const f = await contest(true)(t);
    assert.equal(asks(f), true, "the contest");
  });
  await each(async (t) => {
    const f = await form(2)(t);
    worldTick(f);
    assert.equal(asks(f), true, "Koschei's change");
  });
});
