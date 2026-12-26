// Run after `yarn build`: node --test tests/wanted-lost-items.test.cjs
// Wanted!'s CommOrb and Solus's hat are replaced only when the player has none anywhere (carried, banked, in a grave, on the ground),
// and what is handed to a full pack is kept for later. Ours: no public recording loses either.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const W = require("./helpers/wanted-scenes.cjs");
const { h, S, TALKS, ASK, HAT, COMMORB, FILLER, STOPS, Scenes, begin, answer, scanned, finale, owned, kill, orb, pack } = W;

before(W.setup);
after(() => h.teardown());

const bank = (f, id) => f.player.getBank(0).add(new h.core.Item(id, 1), false);
const drop = (f, id) => h.core.ItemOnGroundManager.registerNonGlobal(f.player, new h.core.Item(id, 1), f.player.getLocation().clone());
const grave = (f, id) => {
  const held = ({ player, ...rest }) => player === f.player && rest;
  const api = h.PM.createApi("WantedGrave");
  api.onCustomEvent("gravestones:state", (event) => { if (held(event) && f.buried) event.grave = { items: [{ id: f.buried, amount: 1 }] }; });
  f.buried = id;
};
const PLACES = { "the bank": bank, "the ground": drop, "their grave": grave };
const count = (f, id) => f.player.getInventory().getAmount(id);
const fill = (f, left = 0) => { while (f.player.getInventory().getFreeSlots() > left) f.player.getInventory().add(new h.core.Item(FILLER, 1), false); };
/** The whole talk, with these picks. */
async function hear(talk, picks) {
  const f = await begin(talk), queue = [...picks];
  for (let i = 0; i < 60 && h.shown(f); i++) {
    if (h.shown(f).who === "menu" && !queue.length) break;
    await answer(f, h.shown(f).who === "menu" ? queue.shift() : undefined);
  }
  return f;
}

test("Tiffy replaces a CommOrb the player has nowhere, and only then", async () => {
  const lost = await hear(TALKS["Tiffy, the orb lost"], [ASK]);
  assert.equal(count(lost, COMMORB), 1);
  lost.leave();
  for (const [name, put] of Object.entries(PLACES)) {
    const f = await hear({ ...TALKS["Tiffy, the orb lost"], before: (g) => put(g, COMMORB) }, [ASK]);
    assert.equal(count(f, COMMORB), 0, `it is in ${name}`);
    assert.ok(!f.said.some(({ text }) => /Here, take another/.test(text)), name);
    f.leave();
  }
  const full = await hear({ ...TALKS["Tiffy, the orb lost"], before: (g) => fill(g) }, [ASK]);
  assert.equal(count(full, COMMORB), 0);
  assert.equal(h.stage(full), S.CONTACTED);
  full.player.closeInterruptibleInterfaces();
  full.player.getInventory().deleteNumber(FILLER, 1);
  await h.talk(full, W.partners.get(W.TIFFY));
  for (let i = 0; i < 6 && h.shown(full); i++) await answer(full, h.shown(full).who === "menu" ? ASK : undefined);
  assert.equal(count(full, COMMORB), 1, "with room, he has another");
  full.leave();
});

test("Savant replaces a hat the player has nowhere, and only then", async () => {
  const talk = TALKS["Savant, the hat"], picks = ["Current Assignment"];
  const lost = await hear(talk, picks);
  assert.equal(count(lost, HAT), 1);
  lost.leave();
  for (const [name, put] of Object.entries(PLACES)) {
    const f = await hear({ ...talk, before: (g) => put(g, HAT) }, picks);
    assert.equal(count(f, HAT), 0, `it is in ${name}`);
    assert.ok(!f.said.some(({ text }) => /I lost his hat/.test(text)), name);
    f.leave();
  }
  const full = await hear({ ...talk, before: (g) => fill(g) }, picks);
  assert.equal(count(full, HAT), 0);
  full.player.closeInterruptibleInterfaces();
  full.player.getInventory().deleteNumber(FILLER, 1);
  await orb("Contact")(full);
  for (let i = 0; i < 9; i++) await answer(full, h.shown(full)?.who === "menu" ? picks[0] : undefined);
  assert.equal(count(full, HAT), 1, "with room, she sends it");
  full.leave();
});

test("a full pack at each clue and at Solus's death: nothing is lost that the quest needs, and the trail goes on", async () => {
  for (const position of [1, 2, 3, 4, 5]) {
    const table = Scenes.POSITION_SCENES[position], end = Math.max(...table.lines);
    const f = await scanned(position, 0);
    fill(f);
    const was = pack(f).length;
    h.ticks(f, end);
    assert.equal(f.player.getAttribute("quest.wanted.mission"), Number(position) + 1, `stop ${position}`);
    assert.equal(pack(f).length, was, `stop ${position}: no clue in a full pack`);
    assert.ok(f.messages.some(({ text }) => /no room for it/.test(text)), "told so");
    f.player.closeInterruptibleInterfaces();
    await orb("Contact")(f);
    h.ticks(f, 2);
    assert.ok(h.shown(f), "Savant can be asked where to look");
    f.leave();
  }
  assert.ok(STOPS[1]);
  const g = finale(120);
  fill(g);
  kill(g, owned(g));
  h.ticks(g, 30);
  assert.equal(h.stage(g), S.DEFEATED);
  assert.equal(count(g, HAT), 0);
  assert.ok(g.messages.some(({ text }) => /no room for Solus's hat/.test(text)));
  g.leave();
});
