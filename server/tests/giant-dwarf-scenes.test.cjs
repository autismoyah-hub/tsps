// Run after `yarn build`: node --test tests/giant-dwarf-scenes.test.cjs
// The Giant Dwarf's held scenes against rsprox.com 8017ab2242fd47ef8478bff7deebbb86 and
// 598f5cc8f41148bda65c723b8fa1995b (rev 243 and 241): their ticks, and every way out of them.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const h = require("./between-a-rock-harness.cjs");
const { NPC, ITEM, BY, CLOTHES_AGAIN, stage, count, attr, held, varbit, shows, actor, talkTo, go } = require("./giant-dwarf-harness.cjs");

before(h.boot);
after(h.shutdown);

const calls = (f, name, from) => h.callsNamed(f, name, from).map(({ tick, args }) => [tick - from, ...args]);
const fades = (f, from) => h.callsNamed(f, "mountSubInterface", from).filter(({ args }) => args[1] === 174)
  .map(({ tick, args }) => [tick - from, args[3].postScripts[0].args[1] === 255 ? "out" : "in"]);
const fadeUp = (f) => f.player.getPacketSender().getSubInterfaceAt((161 << 16) | 1)?.groupId === 174;
const busy = (f, from) => calls(f, "sendVarbit", from).filter(([, id]) => id === 12393).map(([at, , on]) => [at, on]);

/** Each held scene: how it is reached (up to the click that starts it), and what must not have happened if it is left. */
const SCENES = {
  climb: {
    setup: { at: BY.ladder, attributes: { librarian: true, clothes: 1 } },
    start: (f) => h.objectOption(f, 6092, [2859, 10228]),
    ticks: 8, done: (f) => count(f, ITEM.BOOK) === 1,
  },
  fuel: {
    setup: { at: BY.vermundi, items: [ITEM.COAL, ITEM.LOGS], attributes: { clothes: 2 } },
    start: (f) => h.useOnObject(f, ITEM.COAL, 6080, [2885, 10188]),
    ticks: 2, done: (f) => attr(f, "machine") === 1 || count(f, ITEM.COAL) === 0 || count(f, ITEM.LOGS) === 0,
  },
  spin: {
    setup: { at: BY.vermundi, items: [[ITEM.COINS, 200]], attributes: { clothes: 2, machine: 2, "book-given": true } },
    async start(f) {
      await talkTo(f, NPC.VERMUNDI);
      await go(f, CLOTHES_AGAIN, "I'll pay.");
    },
    ticks: 14, done: (f) => count(f, ITEM.CLOTHES) === 1 || count(f, ITEM.COINS) !== 200 || !!shows(f)?.startsWith("There we go!"),
  },
  repair: {
    setup: { at: BY.thurgo, items: [ITEM.AXE_SAPPHIRES, ITEM.IRON_BAR], attributes: { "axe-started": true, pie: true } },
    async start(f) {
      await talkTo(f, NPC.THURGO);
      await go(f, "Can you repair that axe now?");
    },
    ticks: 5, done: (f) => count(f, ITEM.AXE_RESTORED) === 1 || count(f, ITEM.IRON_BAR) === 0,
  },
  meeting: {
    setup: { at: BY.veldaban, stage: 40, attributes: { company: 3, joined: true, points: 104 } },
    async start(f) {
      await talkTo(f, NPC.VELDABAN);
      await go(f, "I'm ready.", "I do NOT want to attend, I don't have time to waste.", "I just have a lot of smithing to do today, I can't attend.");
    },
    ticks: 5, done: (f) => stage(f) === 50,
  },
};

async function begin(t, name) {
  const f = actor(t, SCENES[name].setup);
  await SCENES[name].start(f);
  return f;
}

test("the scenes' ticks, fades, cameras and sounds are the recorded ones", async (t) => {
  const climb = await begin(t, "climb");
  h.ticks(climb, 3);
  const up = climb.animations.find(({ id }) => id === 2146).tick - 2;
  h.ticks(climb, 12);
  assert.equal(shows(climb).startsWith("You dust off the book"), true);
  assert.equal(climb.said.at(-1).tick - up, 8, "t1032-t1040");
  assert.deepEqual(h.xy(climb.player.getLocation()), BY.ladder);

  const spin = await begin(t, "spin");
  h.ticks(spin, 2);
  const at = h.callsNamed(spin, "sendCameraMoveTo")[0].tick;
  h.ticks(spin, 16);
  assert.deepEqual(calls(spin, "sendCameraMoveTo", at).map((c) => c.slice(0, 4)), [[0, 2889, 10189, 300]]);
  assert.deepEqual(calls(spin, "sendCameraLookAt", at).map((c) => c.slice(0, 4)), [[0, 2888, 10189, 250]]);
  assert.deepEqual(calls(spin, "sendSound", at).map(([tick, id]) => [tick, id]), [[0, 1139]]);
  assert.deepEqual(calls(spin, "sendCameraReset", at), [[13]], "t1205-t1218");
  assert.equal(spin.said.at(-1).text, "There we go! And look how beautiful these clothes look!");
  assert.equal(count(spin, ITEM.CLOTHES), 0, "only on the Continue");
  assert.equal(held(spin), false);

  const repair = await begin(t, "repair");
  const dark = h.callsNamed(repair, "mountSubInterface").find(({ args }) => args[1] === 174).tick;
  h.ticks(repair, 10);
  assert.deepEqual(fades(repair, dark), [[0, "out"], [5, "in"]], "t1857, t1862");
  assert.deepEqual(busy(repair, dark), [[1, 1], [5, 0]]);
  assert.equal(shows(repair).startsWith("Here you go"), true);
  assert.equal(fadeUp(repair), false);
  assert.equal(varbit(repair, 2781), 1);

  const statue = actor(t, { at: BY.blasidar, attributes: { model: 7 } });
  await talkTo(statue, NPC.BLASIDAR);
  await go(statue);
  const out = h.callsNamed(statue, "mountSubInterface").find(({ args }) => args[1] === 174).tick;
  assert.equal(stage(statue), 30);
  assert.equal(varbit(statue, 575), 0);
  h.ticks(statue, 21 - (statue.tick - out));
  assert.equal(held(statue), true);
  h.ticks(statue, 1);
  assert.equal(held(statue), false);
  assert.deepEqual(fades(statue, out), [[0, "out"], [4, "in"], [14, "out"], [18, "in"]], "t1948, t1952, t1962, t1966");
  assert.deepEqual(calls(statue, "sendCameraMoveTo", out).map((c) => c.slice(0, 4)), [[4, 2888, 10176, 780]]);
  assert.deepEqual(calls(statue, "sendCameraLookAt", out).map((c) => c.slice(0, 4)), [[4, 2880, 10178, 555]]);
  assert.deepEqual(calls(statue, "sendCameraReset", out), [[18]]);
  assert.deepEqual(busy(statue, out), [[1, 1], [22, 0]]);
  assert.equal(fadeUp(statue), false);

  const meeting = await begin(t, "meeting");
  const leaves = h.callsNamed(meeting, "mountSubInterface").find(({ args }) => args[1] === 174).tick;
  h.ticks(meeting, 4 - (meeting.tick - leaves));
  assert.deepEqual([count(meeting, ITEM.NOTES), stage(meeting)], [1, 40], "the minutes first (598f5cc8 t9075)");
  h.ticks(meeting, 1);
  assert.equal(stage(meeting), 50, "t9076");
  assert.deepEqual(fades(meeting, leaves), [[0, "out"], [4, "in"]]);
  assert.ok(meeting.messages.some(({ text }) => /unlocked a new music track.*The Consortium/.test(text)));
});

const EXITS = {
  death: (f) => { f.player.setHitpoints(0); f.player.appendDeath(); },
  teleport: (f) => f.player.moveTo(new h.core.Location(...BY.away)),
  "the same tile": (f) => f.player.moveTo(f.player.getLocation().clone()),
  logout: (f) => h.PM.emitPlayerLogout({ player: f.player, username: f.player.getUsername() }),
};

test("a scene left by a death, a teleport, a move or a logout does nothing more and lets go", async (t) => {
  for (const [name, scene] of Object.entries(SCENES)) {
    for (const [exit, leave] of Object.entries(EXITS)) {
      for (let wait = 0; wait < scene.ticks - 1; wait += name === "spin" ? 4 : 2) {
        const f = await begin(t, name);
        h.ticks(f, wait);
        if (scene.done(f)) break; // the climb has the book from its sixth tick on
        leave(f);
        h.ticks(f, 20);
        const label = `${name}, ${exit}, ${wait}`;
        assert.equal(scene.done(f), false, label);
        assert.equal(fadeUp(f), false, `${label}: the screen is clear`);
        if (exit !== "death") assert.equal(held(f), false, `${label}: free to walk`);
        const cameras = h.callsNamed(f, "sendCameraMoveTo").length;
        if (cameras && exit !== "logout") assert.ok(h.callsNamed(f, "sendCameraReset").length >= cameras, `${label}: the camera is back`);
      }
    }
  }
});

test("Escape, the run orb and a walk do not break a scene, and it still ends", async (t) => {
  for (const [name, scene] of Object.entries(SCENES)) {
    for (const packet of [{ type: "interface_close" }, { type: "varp_transmit", varpId: 173, value: 1 }, { type: "move", x: 2890, y: 10180, ctrl: false }]) {
      const f = await begin(t, name), from = h.xy(f.player.getLocation());
      await f.connection.dispatch([packet]);
      h.ticks(f, scene.ticks + 2);
      assert.equal(scene.done(f), true, `${name}, ${packet.type}`);
      assert.deepEqual(h.xy(f.player.getLocation()), from, `${name}, ${packet.type}`);
    }
  }
});

test("Vermundi speaks three ticks after she is handed the book", async (t) => {
  const f = actor(t, { at: BY.vermundi, items: [ITEM.BOOK], attributes: { clothes: 1, librarian: true } });
  await talkTo(f, NPC.VERMUNDI);
  await go(f, CLOTHES_AGAIN);
  const line = f.said.find(({ text }) => text.startsWith("Yes, I have a book"));
  await h.until(f, "Oh, I see, I see!");
  assert.equal(f.said.at(-1).tick - line.tick, 4, "a Continue and three ticks (8017ab22 t1116-t1119, 598f5cc8 t6843-t6846)");
});

test("the fuel comes from the slot that was used, and only if it is still there", async (t) => {
  const f = actor(t, { at: BY.vermundi, items: [ITEM.COAL, ITEM.LOGS, ITEM.LOGS], attributes: { clothes: 2 } });
  const pack = f.player.getInventory();
  await f.connection.dispatch([{ type: "item_on_object", objectId: 6080, x: 2885, y: 10188, itemId: ITEM.LOGS, slot: 2, widgetId: h.core.Inventory.INTERFACE_ID }]);
  h.ticks(f, 12);
  assert.deepEqual([0, 1, 2].map((slot) => pack.getItems()[slot]?.getId() ?? -1), [-1, ITEM.LOGS, -1]);
  const gone = actor(t, { at: BY.vermundi, items: [ITEM.COAL, ITEM.LOGS], attributes: { clothes: 2 } });
  await gone.connection.dispatch([{ type: "item_on_object", objectId: 6080, x: 2885, y: 10188, itemId: ITEM.COAL, slot: 0, widgetId: h.core.Inventory.INTERFACE_ID }]);
  for (let i = 0; i < 10 && !held(gone); i++) h.tick(gone);
  assert.equal(held(gone), true, "it is going in");
  gone.player.getInventory().deleteNumber(ITEM.COAL, 1);
  h.ticks(gone, 5);
  assert.deepEqual([count(gone, ITEM.LOGS), attr(gone, "machine")], [1, undefined]);
});

test("Thurgo eats his pie over three boxes, the first two going on by themselves", async (t) => {
  const f = actor(t, { at: BY.thurgo, items: [ITEM.AXE, ITEM.PIE], attributes: { "axe-started": true } });
  await talkTo(f, NPC.THURGO);
  await h.until(f, "Would you like a redberry pie?");
  await h.choose(f, "Would you like a redberry pie?");
  await h.until(f, "I'd never say no");
  await h.continueLine(f);
  h.ticks(f, 12);
  const words = (args) => args.find((arg) => String(arg).startsWith("You hand over the pie"));
  const boxes = f.calls.filter(({ args }) => words(args)).map(({ tick, args }) => [tick, words(args).replaceAll("<br>", " ").replace(/ +/g, " ").trim()]);
  const from = boxes[0][0];
  assert.deepEqual(boxes.map(([tick, text]) => [tick - from, text]), [
    [0, "You hand over the pie."],
    [3, "You hand over the pie. Thurgo eats the pie."],
    [9, "You hand over the pie. Thurgo eats the pie. Thurgo pats his stomach."],
  ], "8017ab22 t1787, t1790, t1796");
  assert.deepEqual(calls(f, "sendSound", from).filter(([, id]) => id === 2393).map(([tick]) => tick), [3]);
});
