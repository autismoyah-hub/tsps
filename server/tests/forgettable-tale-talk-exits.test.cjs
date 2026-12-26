// Run after `yarn build`: node --test tests/forgettable-tale-talk-exits.test.cjs
//
// Every talk of Forgettable Tale... left at each of its lines and menus: by a real death, a spell, a teleport tab, a move by the
// server, a logout, a forced movement, the player's own clicks, another chat over it, or a window, a make menu or a prompt. The
// answer to the line it still showed is sent after it: nothing more of the talk comes, and what took its place stays up and works.
// Ours: no public recording leaves a talk of this quest. Real packets, every plugin, the real transcripts.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/shadows-of-custodia.cjs"); // its ways out, windows and other chats; nothing of that quest
const { h, AWAY, CLICKS, KINDS, WINDOWS, each, tick, send } = X;

const KEY = "quest.forgettable_tale.";
const HOUSE = [2913, 10221, 0];
const RED_AXE = "I need to know about the Red Axe...", SEEDS = 15;
let I, N;

before(async () => {
  ({ I, N } = await X.setup());
  h.core.RegionManager.loadMapFiles(HOUSE[0], HOUSE[1]);
  h.key = "forgettable_tale";
});
after(h.teardown);

/** Talk -> [NPC, stage, { attributes, items }, the menus' picks]. */
const TALKS = {
  "Veldaban's offer": ["COMMANDER_VELDABAN_2", 0, {}, ["Very interested!", "No.", "No."]],
  "Veldaban again": ["COMMANDER_VELDABAN_2", 1, {}, []],
  "the drunken dwarf": ["DRUNKEN_DWARF_2", 1, {}, [RED_AXE]],
  "his beer": ["DRUNKEN_DWARF_2", 2, { items: () => [I.BEER] }, [RED_AXE]],
  "a lost seed": ["DRUNKEN_DWARF_2", 4, { attributes: { seeds: SEEDS } }, [RED_AXE]],
  "the rowdy dwarf": ["ROWDY_DWARF", 3, { attributes: { seeds: 1 } }, []],
  "his item": ["ROWDY_DWARF", 3, { attributes: { seeds: 1, "item-request": () => I.CABBAGE, "item-request-at": () => Date.now() }, items: () => [I.CABBAGE] }, []],
  "Khorvak's drink": ["KHORVAK_A_DWARVEN_ENGINEER", 3, { attributes: { seeds: 1 }, items: () => [I.DWARVEN_STOUT] }, ["What if I offer you a drink?"]],
  "Khorvak's loan": ["KHORVAK_A_DWARVEN_ENGINEER", 3, { attributes: { seeds: 1 } }, ["No wait, I want to borrow it after all."]],
  "Gauss's toast": ["GAUSS", 3, { attributes: { seeds: 1 }, items: () => [I.BEER_GLASS] }, []],
  "Rind's advice": ["RIND_THE_GARDENER", 4, { attributes: { seeds: SEEDS } }, []],
  "Rind's letter": ["RIND_THE_GARDENER", 6, { attributes: { farming: 4, "plant-time": () => Date.now(), letter: 9 } }, ["Alright, I'll deliver that letter for you."]],
  "Elstan": ["ELSTAN", 6, { items: () => [I.LETTER_3] }, []],
  "Rind's reward": ["RIND_THE_GARDENER", 6, { attributes: { farming: 4, "plant-time": () => Date.now(), letter: 1 } }, []],
  "lost hops": ["RIND_THE_GARDENER", 7, {}, []],
  "the barmaid's stout": ["BARMAID", 9, { attributes: { "had-stout": true } }, ["I'd like a Kelda stout please."]],
  "the stout and the tale": ["DRUNKEN_DWARF_2", 9, { items: () => [I.KELDA_STOUT] }, [RED_AXE]],
  "Veldaban, the tale heard": ["COMMANDER_VELDABAN_2", 10, {}, []],
  "the cart conductor": ["CART_CONDUCTOR_8", 10, {}, ["Ask about closed off tunnel."]],
  "the director": ["BLUE_OPAL_DIRECTOR_2", 10, { attributes: { conductor: true } }, ["Can you help me with a boarded up tunnel?"]],
  "Veldaban, bewitched": ["COMMANDER_VELDABAN_2", 16, {}, []],
};
const ITEMS = ["KELDA_SEED", "KELDA_HOPS", "KELDA_STOUT", "LETTER_3", "BEER", "BEER_GLASS", "DWARVEN_STOUT", "CABBAGE", "MARRENTILL_SEED"];
const SAVED = ["seeds", "seeds-asked", "farming", "boarding", "beer-given", "letter", "item-request", "had-stout", "conductor", "tale-begun"];

function actor(t, [, stage, { attributes = {}, items = () => [] }]) {
  const f = X.actor(t, { stage, at: HOUSE, items, done: ["giant_dwarf", "fishing_contest"] });
  for (const [key, value] of Object.entries(attributes)) f.player.setAttribute(KEY + key, typeof value === "function" ? value() : value);
  f.player.getSkillManager().setMaxLevels(h.core.Skill.COOKING, 30).setMaxLevels(h.core.Skill.FARMING, 30);
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  return f;
}
const open = (f, [npc]) => h.talk(f, h.spawn(f, N[npc], [HOUSE[0] + 1, HOUSE[1], 0]));
/** A real death empties the pack. */
const state = (f, dead) => ({
  stage: h.stage(f), saved: SAVED.map((key) => f.player.getAttribute(KEY + key) ?? null),
  ...(!dead && { items: ITEMS.map((name) => f.player.getInventory().getAmount(I[name])) }),
});

/** Continues the line on screen or picks from the menu; false once the talk is over. */
async function goOn(f, picks) {
  const line = h.shown(f);
  if (!line?.text) return false;
  if (line.who !== "menu") await h.continueLine(f);
  else {
    const pick = picks.findIndex((option) => line.text.split("|").includes(option));
    if (pick < 0) return false;
    await h.choose(f, picks.splice(pick, 1)[0]);
  }
  return !!h.shown(f)?.text;
}
function reply(f, line, picks) {
  if (line.who !== "menu") return X.packetFor(f);
  const options = line.text.split("|");
  return { type: "dialogue_continue", widgetId: h.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: options.findIndex((option) => picks.includes(option)) + 1 };
}
/** The talk at `depth` boxes in. */
async function reach(t, talk, depth) {
  const f = actor(t, talk), left = [...talk[3]];
  await open(f, talk);
  assert.ok(h.shown(f)?.text, "it opens");
  for (let i = 0; i < depth; i++) await goOn(f, left);
  return [f, left];
}
const lengths = new Map();
async function lengthOf(name, talk) {
  if (!lengths.has(name)) {
    lengths.set(name, await each(async (t) => {
      const [f, left] = await reach(t, talk, 0), was = JSON.stringify(state(f));
      let count = 1;
      while (await goOn(f, left)) assert.ok(++count < 70);
      assert.deepEqual(left, [], `${name}: every pick made`);
      if (!/again|offer|tale heard$/.test(name)) assert.notEqual(JSON.stringify(state(f)), was, `${name}: played out, it changes something`);
      return count;
    }));
  }
  return lengths.get(name);
}

const EXITS = Object.entries({ ...AWAY, ...CLICKS, "a logout": X.logout });
for (const [name, talk] of Object.entries(TALKS)) {
  test(`${name}: left at any line, nothing more of it comes`, async () => {
    const length = await lengthOf(name, talk);
    for (let depth = 0; depth < length; depth++) for (const [index, [exit, leave]] of EXITS.entries()) {
      // The move by the server at every line; each other exit at every fourth, and at the last.
      if (exit !== "a move by the server" && depth !== length - 1 && depth % 4 !== index % 4) continue;
      await each(async (t) => {
        const [f, left] = await reach(t, talk, depth);
        const line = h.shown(f), stale = reply(f, line, left), what = `${exit} at "${line.text}"`;
        const dead = exit === "a death", was = state(f, dead), said = f.said.length;
        await leave(f);
        if (CLICKS[exit]) {
          tick(f);
          if (h.shown(f)?.text === line.text) return; // a click that leaves the chat as it is
        }
        await send(f, stale);
        tick(f, AWAY[exit] ? 12 : 4);
        assert.deepEqual(state(f, dead), was, what);
        assert.deepEqual(f.said.slice(said).filter(({ text }) => text && text !== line.text), [], what);
      });
    }
  });

  test(`${name}: another chat over any line ends it, and stays up and works`, async () => {
    const length = await lengthOf(name, talk);
    for (let depth = 0; depth < length; depth++) await each(async (t) => {
      const [f] = await reach(t, talk, depth);
      const kind = KINDS[depth % KINDS.length], what = `${kind} at "${h.shown(f).text}"`;
      const was = state(f), other = X.replaceTalk(f, kind);
      // Its own answer can come on the tick it opened, before the talk's look at the tick.
      if (depth % 2 === 0) {
        tick(f, 3);
        X.stillUp(f, other, what);
      }
      await X.answer(f, other);
      tick(f, 3);
      assert.deepEqual(state(f), was, what);
      assert.equal(f.player.getPacketSender().getChatboxGroupId(), -1, what);
    });
  });

  test(`${name}: a window, a make menu, a prompt or a forced movement over any line ends it, and stays`, async () => {
    const length = await lengthOf(name, talk), kinds = [...Object.keys(WINDOWS), "force"];
    for (let depth = 0; depth < length; depth++) await each(async (t) => {
      const [f, left] = await reach(t, talk, depth);
      const kind = kinds[depth % kinds.length], line = h.shown(f), stale = reply(f, line, left), what = `${kind} at "${line.text}"`;
      const was = state(f), said = f.said.length;
      if (kind === "force") X.force(f);
      else WINDOWS[kind][0](f);
      await send(f, stale);
      tick(f, 4);
      assert.deepEqual(state(f), was, what);
      assert.deepEqual(f.said.slice(said).filter(({ text }) => text && text !== line.text), [], what);
      if (kind !== "force") assert.ok(WINDOWS[kind][1](f), `${what}: still up`);
    });
  });
}
