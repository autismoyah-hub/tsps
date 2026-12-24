// Run after `yarn build`: node --test tests/twilights-promise-leaving.test.cjs
//
// Twilight's Promise lets go of a player who dies, teleports or is moved on any tick of its scenes and timed errands: they
// stay where that takes them, free and with the screen back, and nothing of the scene follows them there. (Mezan's match
// and the battle have the same in their own files.) No public recording shows a player leaving; this is ours. Real packets,
// every plugin, the real transcripts, cache and map.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");

const CREST = 28973, LETTER = 28974, FEED = 28975, AMULET = 28976;
const AZALI_FOLLOWER = 13393, PUB = 4, MINIMAP = 6719, CUTSCENE = 542, FADE = 174;
const ELSEWHERE = [3222, 3218, 0], FOUNTAIN = [1756, 3070, 0], PALACE = [1684, 3157, 0], TEOMAT = [1453, 3173, 0];
const RECRUITS = "quest.twilights_promise.recruits";
const LEAVES = {
  death: (f) => f.player.setHitpoints(0),
  teleport: (f) => h.core.TeleportHandler.teleport(f.player, new h.core.Location(...ELSEWHERE), h.core.TeleportType.NORMAL, false),
  move: (f) => f.player.moveTo(new h.core.Location(...ELSEWHERE)),
};

before(async () => {
  h.key = "twilights_promise";
  await h.setup([[1721, 3074], FOUNTAIN, PALACE, TEOMAT, [1648, 3143], [1682, 3104], [1696, 3141], ELSEWHERE], { definitions: true });
});
after(() => h.teardown());

function actor(t, options) {
  const f = h.actor(t, { done: ["children_of_the_sun"], ...options });
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  h.ticks(f, 3);
  return f;
}
const at = (f) => { const tile = f.player.getLocation(); return [tile.getX(), tile.getY(), tile.getZ()]; };
const dark = (f) => f.player.getPacketSender().subInterfaceTargets.has(FADE);
const last = (f, varbit) => f.calls.findLast(({ name, args }) => name === "sendVarbit" && args[0] === varbit)?.args[1] ?? 0;
const blocked = (f) => f.player.getMovementQueue().isMovementBlocked();
const step = (f) => h.shown(f)?.text ? h.continueLine(f) : h.tick(f);

/** Each scene from the moment the screen goes dark. */
const SCENES = {
  async "the fountain"(t) {
    const f = actor(t, { stage: 14, items: [CREST], at: [1721, 3074, 0], attributes: { [RECRUITS]: 1 << PUB } });
    await h.talk(f, h.spawn(f, 13392, [1721, 3075, 0]));
    const { World, Location } = h.core;
    const find = () => [...World.getNpcs(), ...World.getAddNPCQueue()].find((npc) => npc?.getId() === AZALI_FOLLOWER && npc.getOwner() === f.player);
    for (let i = 0; i < 20 && !find(); i++) await step(f);
    for (let i = 0; i < 20 && h.shown(f); i++) await step(f);
    const azali = find(), queue = World.getAddNPCQueue();
    if (queue.includes(azali)) { queue.splice(queue.indexOf(azali), 1); World.getNpcs().add(azali); }
    f.npcs.push(azali);
    f.player.moveTo(new Location(...FOUNTAIN));
    azali.moveTo(new Location(1756, 3069, 0));
    h.PM.emitPlayerProcess({ player: f.player });
    return f;
  },
  async "the judgement"(t) {
    const f = actor(t, { stage: 28, items: [LETTER], at: PALACE });
    await h.talk(f, h.spawn(f, 13375, [1684, 3156, 0]));
    for (let i = 0; i < 30 && !blocked(f); i++) await step(f);
    return f;
  },
  async "the aftermath"(t) {
    const f = actor(t, { stage: 46, at: TEOMAT });
    await f.connection.dispatch([{ type: "npc_option", index: h.spawn(f, 13379, [1454, 3173, 0]).getIndex(), clickType: 1 }]);
    for (let i = 0; i < 10 && !blocked(f); i++) h.tick(f);
    return f;
  },
};

for (const [name, start] of Object.entries(SCENES)) for (const [how, leave] of Object.entries(LEAVES)) {
  test(`${name}: ${how} on any tick lets the player go`, async (t) => {
    let scene = 0, inside = false, done = false;
    for (let beats = 0; beats < 120 && !done; beats++) {
      const f = await start(t);
      assert.ok(blocked(f) && dark(f), "the screen goes dark");
      for (let i = 0; i < beats; i++) await step(f);
      if (f.player.getPrivateArea()) { inside = true; scene++; }
      if (inside && !f.player.getPrivateArea() && !blocked(f)) { done = true; break; } // it has played to its end
      const when = `${how} after ${beats}`;
      const stage = h.stage(f), said = f.said.length, copied = f.player.getPrivateArea() !== null;
      leave(f);
      for (let i = 0; i < 16; i++) {
        h.tick(f);
        assert.ok(copied || !f.player.getPrivateArea(), `${when}: not taken into the scene`);
      }
      assert.deepEqual(at(f), ELSEWHERE, when);
      assert.equal(blocked(f), false, `${when}: may walk`);
      assert.equal(f.player.isUntargetable(), false, `${when}: may be attacked`);
      assert.deepEqual([last(f, MINIMAP), last(f, CUTSCENE)], [0, 0], `${when}: has the minimap and the menus`);
      assert.equal(dark(f), false, `${when}: sees`);
      assert.equal(h.stage(f), stage, `${when}: the quest waits`);
      assert.deepEqual(f.said.slice(said).filter(({ text }) => text), [], `${when}: nobody speaks to them there`);
      assert.equal([...h.core.World.getNpcs()].some((npc) => npc?.__questSceneOwner === f.player), false, `${when}: the actors go`);
      if (name === "the aftermath") assert.equal(last(f, 11123), 1, `${when}: the Prince is at the Teomat`);
    }
    assert.ok(done && scene > 10, `${name} was left on every tick (${scene})`);
  });
}

/** What a moment's work gives, a tick or more after the click. */
const ERRANDS = {
  "the citizen's pocket": {
    ticks: 1,
    async start(t) {
      const f = actor(t, { stage: 14, at: [1680, 3107, 0], attributes: { [RECRUITS]: 1 } });
      const citizen = h.spawn(f, 13399, [1680, 3106, 0]);
      await f.connection.dispatch([{ type: "npc_option", index: citizen.getIndex(), clickType: 3 }]);
      for (let i = 0; i < 10 && !f.messages.some(({ text }) => text.startsWith("You attempt to pick")); i++) h.tick(f);
      return f;
    },
    got: (f) => f.player.getInventory().getAmount(AMULET) === 1,
  },
  "Velam's chest": {
    ticks: 1,
    async start(t) {
      const f = actor(t, { stage: 24, at: [1648, 3143, 2] });
      await f.connection.dispatch([{ type: "object_option", id: 50866, x: 1648, y: 3142, clickType: 1 }]);
      for (let i = 0; i < 10 && !f.animations.some(({ id }) => id === 536); i++) h.tick(f);
      return f;
    },
    got: (f) => f.player.getInventory().getAmount(LETTER) === 1,
  },
  "Renu's feed": {
    ticks: 9,
    async start(t) {
      const f = actor(t, { stage: 36, items: [FEED], at: [1697, 3140, 0] });
      h.PM.emitCustomEvent("quetzal:introduce", { player: f.player });
      await h.talk(f, h.spawn(f, 13355, [1696, 3141, 0]));
      for (let i = 0; i < 20 && !f.animations.some(({ id }) => id === 10939); i++) await step(f);
      return f;
    },
    got: (f) => h.stage(f) === 38,
  },
};

for (const [name, { ticks, start, got }] of Object.entries(ERRANDS)) {
  test(`${name}: a player who dies, teleports or is moved before it is done gets nothing, and one who stays does`, async (t) => {
    const stayed = await start(t);
    assert.equal(got(stayed), false);
    h.ticks(stayed, ticks);
    assert.equal(got(stayed), true);
    for (const [how, leave] of Object.entries(LEAVES)) for (let beats = 0; beats < ticks; beats++) {
      const f = await start(t);
      h.ticks(f, beats);
      const stage = h.stage(f), said = f.said.length;
      leave(f);
      h.ticks(f, 16);
      assert.equal(got(f), false, `${how} after ${beats}`);
      assert.equal(h.stage(f), stage);
      assert.deepEqual(f.said.slice(said).filter(({ text }) => text), [], `${how} after ${beats}`);
      assert.deepEqual(at(f), ELSEWHERE);
    }
  });
}
