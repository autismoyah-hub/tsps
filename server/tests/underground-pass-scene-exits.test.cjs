// From server/: node --test tests/underground-pass-scene-exits.test.cjs (after yarn build).
//
// Underground Pass's timed scenes, left half-way by a real death, a teleport spell's cast or anything that moves the
// player: the scene stops there. Nothing pulls the player back, hands them anything or speaks later, and what it held
// (movement, busy, its box, its fade, the camera, the minimap) is given back. Real clicks, packets, plugins, cache and map.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const H = require("./between-a-rock-harness.cjs");
const QuestRuntime = require("../plugins/quests/QuestRuntime");
const { STAGE, BIT, ITEM, BITS_ATTRIBUTE } = require("../plugins/quests/undergroundpass/Common.UndergroundPass");
const Upper = require("../plugins/quests/undergroundpass/Upper.UndergroundPass");
const Lair = require("../plugins/quests/undergroundpass/Lair.UndergroundPass");

const BUSY = 12393, MINIMAP = 6719, ATMOSPHERE = (161 << 16) | 1;
const LUMBRIDGE = [3222, 3218, 0], AWAY = [3210, 3424, 0];
const ELEMENTS = [BIT.VENOM, BIT.DOVE, BIT.ASHES, BIT.SHADOW].reduce((mask, bit) => mask | (1 << bit), 0);
let core;
const upass = () => QuestRuntime.getRegisteredQuests().findLast((entry) => entry.key === "underground_pass");

before(async () => {
  core = await H.boot();
  for (const [x, y] of [[2150, 4546], [2336, 9794], [2162, 4663], [2147, 4583], [2335, 9821], [2158, 4566], [2356, 9800],
    [2138, 4647], [2482, 9607], [2454, 9682], LUMBRIDGE, AWAY]) core.RegionManager.loadMapFiles(x, y);
});
after(() => H.shutdown());

const click = (id, tile, clickType = 1) => (f) => H.objectOption(f, id, tile, clickType);
const use = (item, id, tile) => (f) => H.useOnObject(f, item, id, tile);

/** `ticks`: how far into the scene to leave; `random`: the roll it is given; `keeps`: what must be so after leaving. */
const SCENES = {
  "the tunnel down to the dwarves": { stage: STAGE.LAIR, at: [2150, 4546, 1], start: click(Lair.LOC.TUNNEL_DOWN, [2150, 4545]) },
  "a lair bridge crossed": { stage: STAGE.CHEST, at: [2162, 4666, 1], random: 0, start: click(Lair.LOC.BRIDGES[0], [2162, 4663]) },
  "the view of the temple": { stage: STAGE.CHEST, at: [2162, 4666, 1], random: 0, start: click(Lair.LOC.BRIDGES[0], [2162, 4663]), ticks: 7, camera: true },
  "a fall from a lair bridge": { stage: STAGE.CHEST, at: [2150, 4583, 1], random: 0.999, start: click(Lair.LOC.BRIDGES[1], [2147, 4583]) },
  "the witch's cat at the door": { stage: STAGE.NILOOF, at: [2158, 4567, 1], items: [ITEM.CAT], start: click(Lair.LOC.WITCH_DOOR, [2158, 4566]), ticks: 2,
    keeps: (f) => { assert.equal(count(f, ITEM.CAT), 1); assert.equal(bitOn(f, BIT.GAVECAT), false); } },
  "Iban's tomb lit": { stage: STAGE.CHEST, bits: (1 << BIT.READ_IBAN_BOOK) | (1 << BIT.BREW_TOMB), at: [2357, 9799, 0], items: [ITEM.TINDERBOX],
    start: click(Lair.LOC.TOMBS[0], [2356, 9800]), ticks: 2, keeps: (f) => assert.equal(count(f, ITEM.ASHES), 0) },
  "an orb thrown into the furnace": { stage: STAGE.BRIDGE, at: [2454, 9682, 0], items: [ITEM.ORBS[0]],
    start: click(Upper.LOC.FURNACE, [2454, 9683], 2), keeps: (f) => { assert.equal(count(f, ITEM.ORBS[0]), 1); assert.equal(bitOn(f, BIT.ORB[0]), false); } },
};
const count = (f, id) => f.player.getInventory().getAmount(id);
const bitOn = (f, bit) => ((Number(f.player.getAttribute(BITS_ATTRIBUTE)) >>> bit) & 1) === 1;

const LEAVE = {
  "moved elsewhere": (f) => f.player.moveTo(new core.Location(...AWAY)),
  "moved to the tile they stand on": (f) => f.player.moveTo(f.player.getLocation().clone()),
  "a teleport's cast": (f) => core.TeleportHandler.teleport(f.player, new core.Location(...LUMBRIDGE), core.TeleportType.NORMAL, false),
  "a death": (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
};

async function underway(t, scene) {
  const f = H.actor(t, { at: scene.at, items: scene.items ?? [] });
  upass().setStage(f.player, scene.stage);
  f.player.setAttribute(BITS_ATTRIBUTE, scene.bits ?? 0);
  f.varbits = new Map();
  const sender = f.player.getPacketSender(), varbit = sender.sendVarbit.bind(sender);
  sender.sendVarbit = (id, value, ...rest) => { f.varbits.set(id, value); return varbit(id, value, ...rest); };
  const random = Math.random;
  if (scene.random !== undefined) Math.random = () => scene.random;
  try {
    await scene.start(f);
    for (let i = 0; i < 6 && f.varbits.get(BUSY) !== 1; i++) H.tick(f);
    assert.equal(f.varbits.get(BUSY), 1, "the scene has the player");
    H.ticks(f, (scene.ticks ?? 1) - 1);
  } finally { Math.random = random; }
  return f;
}

/** Leaves the scene, waits it out, and checks that nothing of it is left. */
async function leaveAndCheck(t, scene, way) {
  const f = await underway(t, scene);
  const messages = () => f.messages.map(({ text }) => String(text)).filter((text) => !/new music track|you are dead/i.test(text));
  LEAVE[way](f);
  const from = xyz(f), said = messages().length;
  H.ticks(f, 2);
  const sender = f.player.getPacketSender();
  assert.equal(sender.getSubInterfaceAt(ATMOSPHERE), undefined, `${way}: the fade is down`);
  assert.equal(sender.getChatboxGroupId(), -1, `${way}: its box is gone`);
  if (scene.camera) assert.ok(H.callsNamed(f, "sendCameraReset").length > 0, `${way}: the camera is given back`);
  H.ticks(f, 28);
  if (way.startsWith("moved")) assert.deepEqual(xyz(f), from, `${way}: nothing moves them again`);
  if (way === "a teleport's cast") assert.ok(Math.abs(xyz(f)[0] - LUMBRIDGE[0]) <= 3 && Math.abs(xyz(f)[1] - LUMBRIDGE[1]) <= 3, `${way}: they land where it goes`);
  if (way === "a death") assert.ok(!inPass(f), `${way}: they stay at their respawn`);
  assert.deepEqual(messages().slice(said), [], `${way}: nothing more is said`);
  assert.equal(sender.getChatboxGroupId(), -1, `${way}: no box follows`);
  assert.equal(f.varbits.get(BUSY), 0, `${way}: busy is down`);
  assert.notEqual(f.varbits.get(MINIMAP), 2, `${way}: the minimap is back`);
  assert.equal(f.player.getMovementQueue().isMovementBlocked?.() ?? false, false, `${way}: they can walk`);
  scene.keeps?.(f);
  return f;
}
const xyz = (f) => H.xy(f.player.getLocation());
const inPass = (f) => { const [x, y] = xyz(f); return (y > 9500 && y < 9960) || (x >= 2100 && x <= 2200 && y >= 4540 && y <= 4760); };

for (const [name, scene] of Object.entries(SCENES)) {
  for (const way of Object.keys(LEAVE)) test(`${name}: ${way} ends it`, (t) => leaveAndCheck(t, scene, way));
}

const DOLL = { stage: STAGE.TEMPLE, bits: ELEMENTS, at: [2138, 4647, 1], items: [ITEM.DOLL], start: use(ITEM.DOLL, Lair.LOC.ALTAR, [2136, 4647]) };
for (const way of Object.keys(LEAVE)) {
  test(`the doll in the pit: after ${way} Iban's end still stands, once`, async (t) => {
    for (const ticks of [3, 9]) {
      const f = await leaveAndCheck(t, { ...DOLL, ticks }, way);
      assert.equal(upass().getStage(f.player), STAGE.DOLL);
      if (way !== "a death") assert.equal(count(f, ITEM.STAFF), 1);
      assert.equal(count(f, ITEM.DOLL), 0);
    }
  });
}
