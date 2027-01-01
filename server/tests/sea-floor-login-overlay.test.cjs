// Run after `yarn build`: node --test tests/sea-floor-login-overlay.test.cjs
// Main's fault, for the next part: a login on the sea floor off Fossil Island opens its overlay (609), and The Blood Moon Rises'
// login reset (resetBloodMoonScene, Scenes.closeFade) then closes the slot without looking at what is in it.
let core;
const world = require("./helpers/inferno-world.cjs")("sea-floor-login", (made) => ({ core } = made));
const assert = require("node:assert/strict");
const { test } = require("node:test");
const { ticks, client, leave, connect, saves } = world;
const SEA = [3732, 10281, 1], over = (player) => player.getPacketSender().getSubInterfaceAt((161 << 16) | 1)?.groupId;

test("a login on the sea floor shows the sea's overlay", async () => {
  const { name, player } = await client();
  core.RegionManager.loadMapFiles(SEA[0], SEA[1], true);
  player.moveTo(new core.Location(...SEA));
  await ticks(3);
  assert.equal(over(player), 609, "up before the logout");
  await leave(player);
  await saves().flush();
  const back = connect(name, saves().load(name)).player;
  back.needsPlacement = false;
  await ticks(2);
  assert.equal(back.getLocation().getY(), SEA[1], "still on the sea floor");
  assert.equal(over(back), 609);
});
