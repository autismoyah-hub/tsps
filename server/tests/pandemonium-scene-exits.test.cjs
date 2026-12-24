// Run after `yarn build`: node --test tests/pandemonium-scene-exits.test.cjs
//
// Every held scene, timed step and delayed callback of Pandemonium, a tick at a time: a player taken away by a real death, a
// spell, a teleport tab, a move by the server or a logout is let go and gets nothing more of it, and one who only clicks gets to
// its end. Ours: no public recording leaves any of them. Real packets, every plugin, the real transcripts.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const X = require("./helpers/pandemonium-exits.cjs");
const { h, LUMBRIDGE, PUB, DOCK, MINIMAP, at, near, varbit, own, ship, tick, send, each, actor, state, kept, AWAY, CLICKS, logout, free,
  will, dockJim, aboard, steve, grog, inYard, yardJim } = X;
let I;

before(async () => { ({ I } = await X.setup()); });
after(h.teardown);

const dark = (f) => varbit(f, MINIMAP) === 2;
const says = (text) => (f) => h.shown(f)?.who !== "menu" && h.shown(f)?.text?.startsWith(text);
const packetFor = (f) => {
  const group = f.player.getPacketSender().getChatboxGroupId();
  return { type: "dialogue_continue", widgetId: (group << 16) | ([231, 217].includes(group) ? 5 : group === 229 ? 4 : 0), childIndex: -1 };
};
/** Reads on until `done`, a tick at a time. */
async function until(f, done, picks = [], limit = 400) {
  const left = [...picks];
  for (let i = 0; i < limit; i++) {
    if (done(f)) return;
    await onward(f, left);
  }
  assert.fail(`not reached; stage ${h.stage(f)}, "${h.shown(f)?.text}", ${at(f)}`);
}
async function onward(f, left = []) {
  const line = h.shown(f);
  if (line?.who === "menu") {
    const pick = left.findIndex((option) => line.text.split("|").includes(option));
    if (pick < 0) return tick(f);
    await h.choose(f, left.splice(pick, 1)[0]);
  } else if (line?.text) await h.continueLine(f);
  else tick(f);
}
/** The last line continued, and no tick after it: what it starts is still to come. */
const proceed = async (f) => { await send(f, packetFor(f)); };
const partOf = (f, part) => ship(f).spec.locs.find((entry) => entry.part === part);
async function operate(f, part, option) {
  const { boat } = ship(f), loc = partOf(f, part);
  const clickType = h.core.ObjectDefinition.forPlayer(loc.id, f.player).getActions().indexOf(option) + 1;
  await send(f, { type: "object_option", id: loc.id, x: boat.deckBaseX + loc.x, y: boat.deckBaseY + loc.y, clickType });
}
async function deploy(f) {
  const { boat } = ship(f);
  await send(f, { type: "object_option", id: h.core.CacheDefinitions.getLocId("sailing_intro_salvaging_hook"), x: boat.deckBaseX + 3, y: boat.deckBaseY + 2, clickType: 1 });
}
const portal = async (f) => { await send(f, { type: "object_option", id: h.core.ObjectIdentifiers.SHIPYARD_PORTAL, x: 2083, y: 2731, clickType: 1 }); };
const TOOLS = () => [I.SAW, I.HAMMER];

/** Scene -> [the player, up to its first tick, how many ticks of it, its menus' picks]. */
const SCENES = {
  "aboard from Port Sarim": [{ stage: 0 }, async (f) => { await will(f); await until(f, dark, ["Yes.", "I guess I'm ready..."]); }, 6],
  "ashore again": [{ stage: 8 }, async (f) => { await aboard(f); await until(f, says("This isn't the can-do attitude"), ["Actually, I want to go back to Port Sarim."]); await proceed(f); }, 4],
  "ashore by the gangplank": [{ stage: 8 }, async (f) => {
    h.PM.emitCustomEvent("sailing:disembark-supplied", { player: f.player, boat: ship(f).boat, dock: { id: "port_sarim", theName: "Port Sarim" } });
  }, 4],
  "the salvage and the way into the pub": [{ stage: 14 }, deploy, 90],
  "into the shipyard": [{ stage: 24, at: DOCK, items: () => [I.OLD_CUP] }, async (f) => { await dockJim(f); await until(f, dark); }, 6],
  "out of the shipyard by Jim": [{ stage: 28, at: DOCK, items: TOOLS }, inYard(30, async (f) => { await yardJim(f); await until(f, dark); }), 6],
  "out of the shipyard by the portal": [{ stage: 28, at: DOCK, items: TOOLS }, inYard(30, async (f) => { await portal(f); await until(f, dark); }), 6],
  "out of the shipyard without the quest": [{ stage: 28, at: DOCK, items: TOOLS }, inYard(50, async (f) => { await portal(f); await until(f, dark); }), 6],
  "Steve's shop": [{ stage: 24, at: PUB }, async (f) => { await steve(f); await until(f, (g) => says("Let's see what you have.")(g), ["Let's see what you have."]); await proceed(f); }, 3],
  "Old Grog's dark": [{ stage: 46, at: PUB }, async (f) => { await grog(f); await until(f, says("Old Grog departs")); }, 7],
  "the helm": [{ stage: 8 }, async (f) => { await operate(f, "helm", "Navigate"); }, 5],
  "the stop at the wreck": [{ stage: 10 }, async (f) => {
    await operate(f, "helm", "Navigate");
    tick(f, 5);
    await operate(f, "sails", "Set");
    tick(f, 5);
    const { boat } = ship(f);
    boat.fineX = 3032 * 128; boat.fineY = 3039 * 128 + 96; // one of the recordings' stops
    boat.moveMode = 0;
  }, 5],
};

const end = (f) => ({ ...state(f), at: at(f).map((v) => Math.round(v / 8)) });
const quiet = async (f) => {
  for (let still = 0, i = 0; still < 30 && i < 400; i++) {
    const line = h.shown(f);
    if (line?.who === "menu") break;
    still = line?.text ? 0 : still + 1;
    await onward(f);
  }
};

for (const [scene, [who, start, ticks]] of Object.entries(SCENES)) {
  test(`${scene}: taken away at any tick, let go and left there`, async () => {
    for (const [name, leave] of Object.entries({ ...AWAY, "a logout": logout })) {
      for (let wait = 0; wait < ticks; wait++) {
        await each(async (t) => {
          const f = actor(t, who), what = `${name} at ${wait}`;
          let exited = 0;
          await start(f);
          for (let i = 0; i < wait; i++) await onward(f);
          if (h.shown(f)?.who === "menu") return;
          h.PM.createApi("PandemoniumExit").onCustomEvent("sailing:shipyard-exited", ({ player }) => { if (player === f.player) exited++; });
          const was = state(f), said = f.said.length, opened = f.opened.length, line = h.shown(f)?.text, stale = packetFor(f);
          await leave(f);
          if (line) await send(f, stale);
          tick(f, 15);
          assert.deepEqual(kept(name, state(f)), kept(name, was), what);
          assert.deepEqual(f.said.slice(said).filter(({ text }) => text && text !== line), [], what);
          assert.deepEqual(f.opened.slice(opened), [], `${what}: an interface`);
          assert.equal(exited, 0, `${what}: the shipyard's exit`);
          if (name === "a logout") {
            f.player.setRegistered(true);
            h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
            tick(f, 5);
            assert.equal(h.stage(f), was.stage, `${what}: back`);
            assert.equal(f.player.getMovementQueue().isMovementBlocked(), false, `${what}: held after the login`);
            assert.equal(varbit(f, MINIMAP), 0, `${what}: the minimap after the login`);
            return;
          }
          assert.ok(near(f, LUMBRIDGE), `${what}: at ${at(f)}`);
          free(f, what);
        });
      }
    }
  });
  test(`${scene}: a click at any tick breaks nothing`, async () => {
    const whole = await each(async (t) => { const f = actor(t, who); await start(f); await quiet(f); return end(f); });
    for (const [index, [name, press]] of Object.entries(CLICKS).entries()) {
      // In the long salvage each tick has two of the six clicks.
      for (let wait = ticks > 20 ? index % 3 : 0; wait < ticks; wait += ticks > 20 ? 3 : 1) {
        await each(async (t) => {
          const f = actor(t, who), what = `${name} at ${wait}`;
          await start(f);
          for (let i = 0; i < wait; i++) await onward(f);
          const was = state(f);
          await press(f);
          await quiet(f);
          const now = end(f);
          assert.ok(now.stage === whole.stage || now.stage >= was.stage && now.stage < whole.stage, `${what}: stage ${now.stage}`);
          assert.equal(f.player.getMovementQueue().isMovementBlocked(), false, `${what}: held`);
          assert.equal(f.player.isUntargetable(), false, what);
          assert.deepEqual([dark(f) || f.dark(), f.view], [false, { hidden: false, moved: false }], what);
        });
      }
    }
  });
}

for (const [name, who, start, text] of [
  ["the docking point", { stage: 30, at: DOCK }, dockJim, "LhIFh_"],
  ["the notice board", { stage: 44, at: DOCK, items: () => [I.CAPTAINS_LOG] }, dockJim, "VOIS_P"],
  ["the captain's log", { stage: 44, at: DOCK, items: () => [I.CAPTAINS_LOG] }, dockJim, "mBygf3"],
]) {
  test(`${name}'s camera (${text}) is let go by every way out of its box`, async () => {
    for (const [exit, leave] of Object.entries({ ...AWAY, ...CLICKS, "a logout": logout })) for (const wait of [0, 1, 3]) {
      await each(async (t) => {
        const f = actor(t, who), what = `${exit} after ${wait}`;
        const shots = [];
        h.PM.createApi("PandemoniumBox").onCustomEvent("npc-dialogue:action", ({ player, stepId }) => { if (player === f.player) shots.push(stepId); });
        await start(f);
        await until(f, () => shots.at(-1) === text && f.view.moved);
        assert.deepEqual(f.view, { hidden: true, moved: true });
        tick(f, wait);
        await leave(f);
        tick(f, AWAY[exit] ? 15 : 3);
        if (AWAY[exit]) { free(f, what); return; }
        if (exit === "a logout") return;
        // Some clicks leave the box as it is, with its camera; the others close both.
        const open = Boolean(h.shown(f)?.text);
        assert.deepEqual(f.view, { hidden: open, moved: open }, what);
        assert.equal(varbit(f, 4606) !== 0, open, what);
      });
    }
  });
}
