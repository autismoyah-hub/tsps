// Run after `yarn build`: node --test tests/twilights-promise-walks.test.cjs
//
// Who walks about in Twilight's Promise and who stands still, as the public recordings in
// docs/quests/twilights-promise/README.md show it (rsprox.com 7c529e18, c01f812a, f767aa45 and 5cf2495e, rsprox.net 1695): every tile Metzli, Nel and Mezan
// were seen on is one their spawn lets them reach, and one a player can walk to. Real cache and map.
const assert = require("node:assert/strict");
const { test, before, after } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const SPAWNS = require("../data/definitions/npc-spawns.json");

/** The corners of the tiles each was seen on: [minX, maxX, minY, maxY]. */
const WALKERS = {
  13376: ["Metzli at the temple", [1696, 1700, 3084, 3087]],
  13377: ["Metzli at the Teomat", [1448, 1451, 3194, 3196]],
  13388: ["Nel", [1745, 1749, 3118, 3122]],
  13396: ["Mezan", [1803, 1805, 9520, 9522]],
};
/** Each one's tile and facing (a Direction id: 1 north, 3 west, 4 east, 6 south). */
const STANDING = {
  13372: ["Furia by the stairs", 1686, 3142, 6], 13374: ["Ennius by the stairs", 1687, 3141, 3],
  13373: ["Furia in the palace", 1683, 3155, 1], 13375: ["Ennius in the palace", 1684, 3156, 3],
  13378: ["Itzla in the crypt", 1683, 9515, 4], 13381: ["Servius in the crypt", 1684, 9516, 6],
  13379: ["Itzla at the Teomat", 1454, 3173, 3], 13382: ["Servius at the Teomat", 1453, 3172, 1],
  13384: ["Arrun", 1682, 3104, 1], 13386: ["Claudia", 1683, 3105, 3],
  13390: ["Velam", 1722, 3074, 1], 13392: ["Azali", 1721, 3075, 4], 13394: ["Azali at the fountain", 1756, 3069, 4],
};
const spawnOf = (id) => SPAWNS.filter((spawn) => spawn.id === Number(id));
let core;

before(async () => {
  await h.setup([...Object.keys(WALKERS).map((id) => [spawnOf(id)[0].x, spawnOf(id)[0].y]), [1453, 3173]], { definitions: true });
  core = h.core;
});
after(() => h.teardown());

for (const [id, [name, [minX, maxX, minY, maxY]]] of Object.entries(WALKERS)) {
  test(`${name} walks where the recordings show`, () => {
    const [spawn, ...others] = spawnOf(id);
    assert.deepEqual(others, []);
    const reach = [spawn.x - spawn.wanderRadius, spawn.x + spawn.wanderRadius, spawn.y - spawn.wanderRadius, spawn.y + spawn.wanderRadius];
    assert.ok(reach[0] <= minX && reach[1] >= maxX && reach[2] <= minY && reach[3] >= maxY, `${reach} holds ${[minX, maxX, minY, maxY]}`);
    assert.ok(reach[1] - reach[0] - (maxX - minX) <= 1 && reach[3] - reach[2] - (maxY - minY) <= 2, "and hardly more");
    assert.equal(core.RegionManager.blocked(new core.Location(spawn.x, spawn.y, spawn.level ?? 0)), false, "their own tile is open");
  });
}

for (const [id, [name, x, y, direction]] of Object.entries(STANDING)) {
  test(`${name} stands still, facing as recorded`, () => {
    assert.deepEqual(spawnOf(id).map((spawn) => [spawn.x, spawn.y, spawn.direction, spawn.wanderRadius]), [[x, y, direction, 0]]);
  });
}

test("Servius is at the Teomat from the search of the headquarters to the attack, and not after", (t) => {
  h.key = "twilights_promise";
  for (const [stage, there] of [[14, false], [22, false], [24, true], [38, true], [44, true], [46, false], [50, false]]) {
    const { player } = h.actor(t, { stage, at: [1453, 3173, 0], done: ["children_of_the_sun"] });
    h.PM.emitCustomEvent("player:bootstrap-complete", { player });
    const servius = core.NPC.create(13382, new core.Location(1453, 3172, 0));
    assert.equal(servius.getContentId(player) === 12899, there, `stage ${stage}`);
  }
});
