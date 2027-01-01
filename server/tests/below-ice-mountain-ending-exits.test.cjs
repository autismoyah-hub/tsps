// Run after `yarn build`: node --test tests/below-ice-mountain-ending-exits.test.cjs
//
// Every way out of Below Ice Mountain's ending, resumed after a login and played straight through, at each tick of its last words.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./quest-capture-harness.cjs");
const { decodeClientPackets } = require("../dist/net/protocol/ClientProtocol");
const { TeleportHandler } = require("../dist/game/model/teleportation/TeleportHandler");
const { TeleportType } = require("../dist/game/model/teleportation/TeleportType");

const RAMARNO = 10685, GUARDIAN = 10654, GUARDIAN_STAGE = 3, DEAD = 4, COMPLETE = 5;
const FADE_UID = (161 << 16) | 1, HOME = [3222, 3218], ENDING = [2950, 5769], ENTRANCE = [2996, 3494];

before(async () => {
  h.key = "below_ice_mountain";
  await h.setup([[2950, 5769], ENTRANCE, HOME]);
});
after(h.teardown);

const at = (f) => [f.player.getLocation().getX(), f.player.getLocation().getY()];
const home = () => new h.core.Location(...HOME, 0);
const bytes = (f, hex) => f.connection.dispatch(decodeClientPackets(Buffer.from(hex, "hex")));
const u8 = (n) => (n & 255).toString(16).padStart(2, "0"), leAdd = (n) => u8(n >> 8) + u8(n + 128), beAdd = (n) => u8(n + 128) + u8(n >> 8), le = (n) => u8(n) + u8(n >> 8);
const walk = (f, x, y) => bytes(f, `10${leAdd(y)}00${leAdd(x)}${beAdd(0)}`);
const config = (f, id) => f.calls.findLast((c) => c.name === "sendConfig" && c.args[0] === id)?.args[1] ?? 0;
/** What is still wrong for a player who is out of the scene. */
function left(f) {
  const s = f.player.getPacketSender(), wrong = [];
  if (f.player.getMovementQueue().isMovementBlocked()) wrong.push("held");
  if (f.player.isUntargetable()) wrong.push("untargetable");
  if (f.player.isInvisible?.() === true) wrong.push("invisible");
  if (s.getSubInterfaceAt(FADE_UID)) wrong.push("overlay 174");
  if (s.cameraState.mode !== "follow") wrong.push("camera");
  if (s.getVarbit(6719)) wrong.push("minimap and tabs");
  if (s.getVarbit(4606) || s.getVarbit(18141) || config(f, 5588) || config(f, 5589)) wrong.push("view");
  return wrong;
}
const login = (f) => h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
async function talk(f, text) {
  for (let i = 0; i < 200; i++) {
    const shown = h.shown(f);
    if (shown?.text.startsWith(text)) return;
    if (shown && shown.text) await h.continueLine(f); else h.tick(f);
  }
  assert.fail(`no "${text}"`);
}
async function resumed(t) {
  const f = h.actor(t, { stage: DEAD, at: [...ENDING, 0], done: [] });
  login(f);
  assert.ok(f.player.getPrivateArea());
  h.QuestRuntime.startTranscript(h.PM.createApi("BelowIceMountainExits"), f.player, RAMARNO, "Below Ice Mountain", "finishing-up");
  return f;
}
async function straight(t) {
  const f = h.actor(t, { stage: GUARDIAN_STAGE, at: [...ENTRANCE, 0], done: [] });
  await h.dispatch(f, { type: "object_option", id: h.core.ObjectIdentifiers.RUINS_ENTRANCE, x: 2999, y: 3493, clickType: 1 });
  for (let i = 0; i < 12 && !f.player.getPrivateArea(); i++) h.tick(f);
  let guardian;
  f.player.getPrivateArea().entities.forEach((e) => { if (e.isNpc?.() && e.getId() === GUARDIAN) guardian = e; });
  h.PM.emitNpcDeath({ npc: guardian, npcId: GUARDIAN, killer: f.player });
  return f;
}
const OUT = {
  // Refused while the scene holds or carries the player: then it just plays on.
  teleport: (f) => { if (f.player.getMovementQueue().isMovementBlocked() || f.player.getForceMovement() || !TeleportHandler.checkReqs(f.player, home(), 20)) return "refused"; TeleportHandler.teleport(f.player, home(), TeleportType.NORMAL, false); },
  "forced move": (f) => { f.player.moveTo(home()); },
  death: (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
};
const LINES = ["Looks like Willow left a bag", "Those will do nicely!", "What the!", "Bless my beard..."];

for (const [way, begin] of Object.entries({ resumed, straight })) for (const [out, leave] of Object.entries(OUT)) {
  test(`${way}: a ${out} at each tick of the ending takes the scene along`, async (t) => {
    const bad = [];
    let tried = 0;
    for (const line of LINES) for (const continued of [false, true]) for (const wait of continued ? [0, 1, 2, 3, 4, 5, 6] : [0]) {
      const f = await begin(t);
      await talk(f, line);
      if (continued) await h.continueLine(f);
      h.ticks(f, wait);
      // The four-tick run to the bag brings a player whom something else moved back to it: no exit of a player's own does that.
      if (out === "forced move" && f.player.getForceMovement()) continue;
      if (leave(f) === "refused") continue;
      tried++;
      h.ticks(f, 20);
      if (h.stage(f) === COMPLETE) { await bytes(f, "37"); h.ticks(f, 3); } // the reward came first
      const wrong = f.player.getPrivateArea() ? ["still inside"] : left(f);
      if (wrong.length) bad.push(`${line}${continued ? ` +${wait}` : ""}: ${wrong} at ${at(f)}`);
    }
    assert.deepEqual(bad, []);
    t.diagnostic(`${tried} exits`);
    if (way === "resumed" || out !== "teleport") assert.ok(tried >= 20, `${tried} exits tried`);
  });
}

test("resumed: Escape and a walk leave nothing black, and the bag goes on with it", async (t) => {
  const bad = [];
  for (const line of LINES) for (const act of ["escape", "walk"]) for (const continued of [false, true]) {
    const f = await resumed(t);
    await talk(f, line);
    if (continued) await h.continueLine(f);
    const [x, y] = at(f);
    if (act === "escape") await bytes(f, "37"); else await walk(f, x + 2, y);
    h.ticks(f, 12);
    f.player.moveTo(home());
    h.ticks(f, 3);
    if (h.stage(f) === COMPLETE) continue;
    const wrong = left(f);
    if (wrong.length) bad.push(`${line} ${act} ${continued}: ${wrong}`);
    assert.equal(h.stage(f), DEAD);
  }
  assert.deepEqual(bad, []);
});

test("resumed: another scene's layer over the screen stays when the room is left", async (t) => {
  for (const ownFade of [false, true]) {
    const f = await resumed(t);
    await talk(f, "Bless my beard...");
    await h.continueLine(f);
    if (ownFade) h.ticks(f, 3);
    const sender = f.player.getPacketSender();
    sender.sendSubInterface(FADE_UID, 174, 1, { postScripts: [{ scriptId: 948, args: [0, 255, 0, 0, 50] }] });
    const theirs = sender.getSubInterfaceAt(FADE_UID);
    f.player.moveTo(home());
    h.ticks(f, 1);
    assert.equal(sender.getSubInterfaceAt(FADE_UID), theirs, `own fade first: ${ownFade}`);
  }
});

test("leaving the world in the tick of the reward, with a full pack, keeps the coins for the next login", async (t) => {
  const f = h.actor(t, { stage: DEAD, at: [...ENTRANCE, 0], done: [] }), { World, Item } = h.core;
  // Back by the entrance, not by a login: the ending of every version of the quest begins again there.
  await h.dispatch(f, { type: "object_option", id: h.core.ObjectIdentifiers.RUINS_ENTRANCE, x: 2999, y: 3493, clickType: 1 });
  for (let i = 0; i < 12 && !f.player.getPrivateArea(); i++) h.tick(f);
  assert.ok(f.player.getPrivateArea());
  h.QuestRuntime.startTranscript(h.PM.createApi("BelowIceMountainExits"), f.player, RAMARNO, "Below Ice Mountain", "finishing-up");
  for (let i = 0; i < 28; i++) f.player.getInventory().add(new Item(1931, 1), false);
  await talk(f, "Bless my beard...");
  await h.continueLine(f);
  h.ticks(f, 7);
  assert.equal(h.stage(f), DEAD);
  World.getRemovePlayerQueue().push(f.player); // where World's answer to the logout button puts them, earlier in the same tick
  t.after(() => { const queue = World.getRemovePlayerQueue(), i = queue.indexOf(f.player); if (i >= 0) queue.splice(i, 1); });
  assert.equal(f.player.isLeavingWorld(), true);
  h.tick(f);
  assert.equal(h.stage(f), COMPLETE);
  const floor = World.getItems().filter((i) => !i.isPendingRemoval() && i.getItem().getId() === 995).map((i) => i.getItem().getAmount());
  assert.deepEqual(floor, [], "nobody is there to pick them up");
  const waiting = (f.player.getAttribute("inventory:window-items") ?? []).filter((i) => i.id === 995).reduce((n, i) => n + i.amount, 0);
  assert.equal(waiting, 2000);
});
