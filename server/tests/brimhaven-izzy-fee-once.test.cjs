// Second look at fix/brimhaven-arena-izzy-fee: the fee is paid once for each visit, whichever way it is asked for.
// Run after `yarn build`: node --test tests/brimhaven-izzy-fee-once.test.cjs
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { decodeClientPackets } = require("../dist/net/protocol/ClientProtocol");
const Arena = require("../plugins/minigames/BrimhavenAgilityArena.plugin")._test;

const IZZY_TILE = [2807, 3190, 0];
const BESIDE_IZZY = [2808, 3191, 0];
const PICKS = ["I'd like to use the Agility Arena, please.", "Okay, here's 200 coins."];
let coinsId;

before(async () => {
  await h.setup([[IZZY_TILE[0], IZZY_TILE[1]]], { definitions: true });
  h.tick = h.worldTick;
  coinsId = h.core.ItemIdentifiers.COINS;
});
after(h.teardown);

/** OPNPC1 Talk-to, and RESUME_PAUSEBUTTON for a menu option or "Click here to continue". */
const talkTo = (npc) => [76, 0, npc.getIndex() >> 8, (npc.getIndex() + 128) & 255];
const option = (n) => [62, n >> 8, (n + 128) & 255, 0, 219, 0, 1];
const proceed = (group) => [62, 255, 127, group >> 8, group & 255, 0, { 229: 2, 193: 0 }[group] ?? 5];

async function turn(f, frame) {
  await f.connection.dispatch(decodeClientPackets(Buffer.from(frame)));
  h.tick(f);
}

function customer(t, coins) {
  const f = h.actor(t, { at: BESIDE_IZZY });
  f.player.getInventory().add(new h.core.Item(coinsId, coins), false);
  f.izzy = h.spawn(f, h.core.NpcIdentifiers.CAPN_IZZY_NO_BEARD, IZZY_TILE);
  t.after(() => Arena.clearState(f.player));
  for (let i = 0; i < 10 && (i < 1 || f.player.busy()); i++) h.tick(f);
  return f;
}

/** Asks for the arena and agrees to pay, if he asks. */
async function askAndPay(f) {
  const queue = [...PICKS];
  await turn(f, talkTo(f.izzy));
  for (let quiet = 0, i = 0; i < 120 && quiet < 5; i++) {
    const line = h.shown(f), group = f.player.getPacketSender().getChatboxGroupId();
    if (group < 0) { quiet++; h.tick(f); continue; }
    quiet = 0;
    if (line?.who !== "menu") { await turn(f, proceed(group)); continue; }
    const n = line.text.split("|").indexOf(queue.shift()) + 1;
    if (n < 1) break;
    await turn(f, option(n));
  }
}

const held = (f) => f.player.getInventory().getAmount(coinsId);

// 500 coins is what main refuses here without taking anything; with 200,000 main takes the fee again as well.
for (const coins of [500, 200_000]) {
  for (const first of ["his talk", "his Pay option"]) {
    test(`with ${coins} coins, a fee already paid by ${first} is not taken again in his talk`, async t => {
      const f = customer(t, coins);
      if (first === "his talk") await askAndPay(f);
      else { Arena.payIzzy({ player: f.player }); h.tick(f); await turn(f, proceed(193)); }
      assert.equal(Arena.hasPaid(f.player), true);
      assert.equal(held(f), coins - Arena.ENTRY_FEE);
      await askAndPay(f);
      assert.equal(Arena.hasPaid(f.player), true);
      assert.equal(held(f), coins - Arena.ENTRY_FEE, "a second 200 coins buy nothing");
    });
  }
}
