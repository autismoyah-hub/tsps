// Run after `yarn build`: node --test tests/creature-of-fenkenstrain-keys.test.cjs
//
// The tower's and the shed's key, each handed over once: rsprox.com f7b90a4870f943268c4ce094d791a998 (revision 243, a
// normal world) ticks 1541-1545 for the shed's, which comes as its box opens. A full pack, a banked key and asking again
// are our choice; no public recording shows them.
const { before, after, test } = require("node:test");
const { h, assert, STAGE, setup, enter, beside, play, send, amount, boxesSent, fill, said, itemId } = require("./creature-of-fenkenstrain-harness.cjs");

const FENKENSTRAIN = "fenk_fenkenstrain", GARDENER = "fenk_gardener_multi_2", LAST_LINE = /^Destroy it!!!/, HANDED = "The headless gardener hands you a rusty key.";
const ASK = "Do you know where the key to the shed is?", SPOKEN = 1 << 9, UNLOCKED_TOWER = 1 << 20, UNLOCKED_SHED = 1 << 22;
const NO_ROOM = "You don't have enough inventory space.";

before(setup);
after(h.teardown);

const bank = (f, item) => f.player.getBank(0).add(new h.core.Item(itemId(item), 1), false);
const ground = (f, item) => [...h.core.World.getItems()].filter((stack) => stack.getItem().getId() === itemId(item) && stack.getOwner() === f.player.getUsername()).length;
const free = (f) => f.player.getInventory().deleteNumber(itemId("VIAL"), 1);

async function doctor(t, options, prepare) {
  const f = enter(t, options);
  prepare?.(f);
  const npc = beside(f, FENKENSTRAIN);
  const talk = async (stop) => { await h.talk(f, npc); return (await play(f, [], stop)).map(({ text }) => text); };
  return { f, talk };
}

test("the tower key on a full pack: no key and no new stage; with room the same talk gives both", async (t) => {
  const { f, talk } = await doctor(t, { stage: STAGE.REPAIRED }, fill);
  assert.ok((await talk()).some((text) => LAST_LINE.test(text)));
  assert.deepEqual([h.stage(f), amount(f, "TOWER_KEY"), ground(f, "TOWER_KEY")], [STAGE.REPAIRED, 0, 0]);
  assert.equal(said(f).filter((text) => text === NO_ROOM).length, 1);
  free(f);
  assert.ok((await talk()).some((text) => LAST_LINE.test(text)));
  assert.deepEqual([h.stage(f), amount(f, "TOWER_KEY")], [STAGE.LOOSE, 1]);
  assert.ok((await talk()).includes("Not yet."), "then he asks after the creature");
  assert.equal(amount(f, "TOWER_KEY"), 1);
});

test("the pack emptied, or filled, while his last line is up: the key and the stage still come together", async (t) => {
  const emptied = await doctor(t, { stage: STAGE.REPAIRED }, fill);
  await emptied.talk(({ text }) => LAST_LINE.test(text));
  assert.equal(h.stage(emptied.f), STAGE.REPAIRED);
  free(emptied.f);
  await h.continueLine(emptied.f);
  assert.deepEqual([h.stage(emptied.f), amount(emptied.f, "TOWER_KEY")], [STAGE.LOOSE, 1]);
  const filled = await doctor(t, { stage: STAGE.REPAIRED });
  await filled.talk(({ text }) => LAST_LINE.test(text));
  assert.equal(h.stage(filled.f), STAGE.LOOSE, "with the line, as recorded");
  fill(filled.f);
  await h.continueLine(filled.f);
  assert.deepEqual([amount(filled.f, "TOWER_KEY"), ground(filled.f, "TOWER_KEY")], [0, 1], "on the ground");
});

test("closed at his last line: the next talk still hands the key over, once", async (t) => {
  const { f, talk } = await doctor(t, { stage: STAGE.REPAIRED });
  await talk(({ text }) => LAST_LINE.test(text));
  await send(f, { type: "interface_close" });
  h.ticks(f, 2);
  assert.equal(amount(f, "TOWER_KEY"), 0);
  await talk();
  assert.deepEqual([h.stage(f), amount(f, "TOWER_KEY")], [STAGE.LOOSE, 1]);
});

test("a tower key in the bank, or gone into the door, is not handed over again; a lost one is", async (t) => {
  for (const [options, prepare, keys] of [
    [{ stage: STAGE.LOOSE }, (f) => bank(f, "TOWER_KEY"), 0],
    [{ stage: STAGE.LOOSE, bits: UNLOCKED_TOWER }, null, 0],
    [{ stage: STAGE.LOOSE }, null, 1],
  ]) {
    const { f, talk } = await doctor(t, options, prepare);
    assert.equal((await talk()).includes("Not yet."), keys === 0);
    assert.equal(amount(f, "TOWER_KEY"), keys);
  }
});

async function gardener(t, options = {}, prepare) {
  const f = enter(t, { place: "garden", stage: STAGE.CONDUCTOR, amulet: true, bits: SPOKEN, ...options });
  prepare?.(f);
  const npc = beside(f, GARDENER);
  const ask = async (stop) => { const from = f.tick; await h.talk(f, npc); await play(f, [ASK], stop); return boxesSent(f, from); };
  return { f, ask };
}

test("the shed key comes as its box opens (f7b9 1545), even if the box is then closed, and only once", async (t) => {
  const { f, ask } = await gardener(t);
  assert.deepEqual(await ask(({ text }) => text === HANDED), [193]);
  assert.equal(amount(f, "SHED_KEY"), 1);
  await send(f, { type: "interface_close" });
  h.ticks(f, 2);
  assert.equal(amount(f, "SHED_KEY"), 1);
  assert.deepEqual(await ask(), [], "asked again: no box");
  assert.equal(amount(f, "SHED_KEY"), 1);
});

test("a full pack: the shed key lies on the ground (Wiki)", async (t) => {
  const { f, ask } = await gardener(t, {}, fill);
  assert.deepEqual(await ask(), [193]);
  assert.deepEqual([amount(f, "SHED_KEY"), ground(f, "SHED_KEY")], [0, 1]);
});

test("a shed key in the bank, or gone into the door: no second one and no box", async (t) => {
  for (const [options, prepare] of [[{}, (f) => bank(f, "SHED_KEY")], [{ bits: SPOKEN | UNLOCKED_SHED }, null]]) {
    const { f, ask } = await gardener(t, options, prepare);
    assert.deepEqual(await ask(), []);
    assert.deepEqual([amount(f, "SHED_KEY"), ground(f, "SHED_KEY")], [0, 0]);
  }
});
