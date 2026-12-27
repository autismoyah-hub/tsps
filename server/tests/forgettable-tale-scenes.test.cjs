// Run after `yarn build`: node --test tests/forgettable-tale-scenes.test.cjs
//
// Forgettable Tale...'s held scenes on their recorded ticks: the opening (rsprox.com A 3038ef54154c46ea9989051591be23bb from t1497,
// B f0da29f3acf84751a16bf9cf54d3e906 from t10459), the toast (A t2566, B t11415), and the drunken dwarf's tale (A t5950,
// C 327b24a21c014aa1ae5d4efdccc117b8 t228). Then each left in every way at every few ticks. Real packets, every plugin, the client's messages read as it gets them.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
require("./helpers/clean-hook-log.cjs");
const X = require("./helpers/shadows-of-custodia.cjs"); // its ways out; nothing of that quest
const { h, AWAY, CLICKS, each, send } = X;
/** FORGETTABLE_TALE_EVERY=1 opens every kind of window and chat at each of the ticks, not a third of them. */
const EVERY = process.env.FORGETTABLE_TALE_EVERY === "1";

const KEY = "quest.forgettable_tale.";
const STAGE = 822, BOARDING = 825, REGION = 837, CUTSCENE = 542;
const LINES = { [(217 << 16) | 6]: "player", [(231 << 16) | 6]: "npc" }, BOX = (229 << 16) | 3;
/** The client's answer, dealt with on the tick after: a scene it starts is then at its first. */
const reply = async (f, packet = X.packetFor(f)) => { await send(f, packet); tick(f); };
const RED_AXE = "I need to know about the Red Axe...";
const SILENCE = 147;
let I, N, core;

before(async () => {
  ({ I, N, core } = await X.setup());
  for (const [x, y] of [[2826, 10214], [2913, 10218], [2876, 10180], [1861, 4955], [1884, 4935], [2917, 10163]]) core.RegionManager.loadMapFiles(x, y);
  h.key = "forgettable_tale";
});
after(h.teardown);

/** World ticks, with the scene's own people walking. */
function tick(f, count = 1) {
  for (let i = 0; i < count; i++) {
    h.tick(f);
    for (const npc of core.World.getNpcs()) {
      if (npc?.__questSceneOwner !== f.player) continue;
      npc.getMovementQueue().beginCycle();
      npc.getMovementQueue().process();
    }
  }
}
const varbit = (f, id) => Number(f.player.getPacketSender().getVarbit(id)) || 0;
const at = (f) => { const here = f.player.getLocation(); return [here.getX(), here.getY(), here.getZ()]; };
const clean = (text) => text.replaceAll("<br>", " ");

/** An actor whose view, sounds, chat and overhead words are noted by tick. */
function actor(t, { stage, tile, items = () => [], attributes = {} }) {
  const f = X.actor(t, { stage, at: tile, items, done: ["giant_dwarf", "fishing_contest"] });
  for (const [key, value] of Object.entries(attributes)) f.player.setAttribute(KEY + key, value);
  for (const skill of ["COOKING", "FARMING"]) f.player.getSkillManager().setMaxLevels(core.Skill[skill], 30);
  h.PM.emitCustomEvent("player:bootstrap-complete", { player: f.player });
  f.seen = [];
  const sender = f.player.getPacketSender(), note = (kind, ...what) => f.seen.push([f.tick, kind, ...what]);
  const spy = (on, name, write) => { const real = on[name].bind(on); on[name] = (...args) => { write(...args); return real(...args); }; };
  const source = (x, y) => {
    const area = f.player.getPrivateArea();
    if (!area?.toSource) return [x, y];
    const place = area.toSource(new core.Location(x, y, 0));
    return [place.getX(), place.getY()];
  };
  spy(sender, "sendCameraMoveTo", (x, y, height, { rate, rate2 }) => note("move", ...source(x, y), height, rate, rate2));
  spy(sender, "sendCameraLookAt", (x, y, height, { rate, rate2 }) => note("look", ...source(x, y), height, rate, rate2));
  spy(sender, "sendJingle", (id, length) => note("jingle", id, length));
  spy(sender, "sendSong", (id) => note("song", id));
  spy(sender, "sendSoundEffect", (id, loops, delay) => note("sound", id, loops, delay));
  spy(sender, "sendString", (text, widget) => {
    if (LINES[widget]) note("line", clean(text));
    else if (widget === BOX && text === " ") note("blank");
  });
  spy(sender, "sendInterfaceAnimation", (widget, head) => note("head", head));
  spy(sender, "mountSubInterface", (uid, group, type, { postScripts = [] } = {}) => {
    if (group === 174) note(postScripts[0].args[3] === 0 ? "dark" : "light");
    else if (group === 152) note("titles");
  });
  spy(sender, "sendInterfaceDisplayState", (widget, hidden) => { if (widget >> 16 === 152) note(hidden ? "hide" : "show", widget & 0xffff); });
  spy(sender, "sendProjectile", (from, to, delay, speed, id, startHeight, endHeight) => note("bolt", id, startHeight, endHeight));
  spy(f.player, "forceChat", (words) => note("shout", words));
  return f;
}
/** What was noted from `start` on, of the given kinds, with ticks counted from it. */
const since = (f, start, ...kinds) => f.seen.filter(([when, kind]) => when >= start && kinds.includes(kind)).map(([when, ...what]) => [when - start, ...what]);
const first = (f, kind) => f.seen.find((entry) => entry[1] === kind)?.[0];
/** The scene's own people by id, as they stand now. */
function cast(f) {
  return [...core.World.getNpcs()].filter((npc) => npc?.__questSceneOwner === f.player)
    .map((npc) => { const spot = f.player.getPrivateArea().toSource(npc.getLocation()); return [npc.getId(), spot.getX(), spot.getY()]; }).sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
}
async function until(f, line, picks = []) {
  const queue = [...picks];
  for (let i = 0; i < 80 && !h.shown(f)?.text.includes(line); i++) {
    if (h.shown(f)?.who === "menu") await h.choose(f, queue.shift());
    else await h.continueLine(f);
  }
  assert.ok(h.shown(f)?.text.includes(line), `${line}: ${JSON.stringify(h.shown(f))}`);
}

const OFFICE = [2826, 10214, 0], BY_VELDABAN = [2826, 10215, 0];
async function startQuest(t) {
  const f = actor(t, { stage: 0, tile: OFFICE });
  await h.talk(f, h.spawn(f, N.COMMANDER_VELDABAN_2, BY_VELDABAN));
  await until(f, "Excellent, good luck to you in your quest!", ["Very interested!", "No.", "Yes."]);
  return f;
}
const HOUSE = [2913, 10218, 0];
async function tellTale(t) {
  const f = actor(t, { stage: 9, tile: [2913, 10221, 0], items: () => [I.KELDA_STOUT] });
  f.dwarf = h.spawn(f, N.DRUNKEN_DWARF_2, [2914, 10221, 0]);
  await h.talk(f, f.dwarf);
  await until(f, "First of all...", [RED_AXE]);
  return f;
}
test("the opening is the recorded one, and ends at the drunken dwarf's door (A t1497-1565, B t10459-10527)", async (t) => {
  const f = await startQuest(t);
  await reply(f);
  const zero = first(f, "dark");
  assert.equal(zero, f.tick, "the screen fades on the tick of the last Continue");
  assert.deepEqual([h.stage(f), varbit(f, STAGE)], [1, 10]);
  assert.ok(f.messages.some(({ text }) => text.startsWith("You've started a new quest: ") && text.includes("Forgettable Tale...")), JSON.stringify(f.messages));
  tick(f, 3);
  assert.equal(varbit(f, CUTSCENE), 0);
  tick(f, 1);
  assert.equal(varbit(f, CUTSCENE), 1);
  tick(f, 64);
  assert.deepEqual(since(f, zero, "dark", "light"), [[0, "dark"], [7, "light"], [60, "dark"], [65, "light"]]);
  assert.deepEqual(since(f, zero, "move", "look"), [
    [8, "move", 2888, 10176, 1200, 232, 232], [8, "look", 2880, 10178, 700, 232, 232], [16, "move", 2911, 10182, 1200, 2, 2],
    [25, "look", 2914, 10220, 700, 2, 2], [49, "move", 2909, 10214, 1200, 2, 2],
  ]);
  assert.deepEqual(since(f, zero, "titles", "show", "hide"), [[29, "titles"], [29, "show", 13], [39, "hide", 13], [43, "show", 16], [55, "hide", 16]]);
  assert.deepEqual(since(f, zero, "jingle", "song", "blank").slice(0, 3), [[7, "blank"], [7, "song", SILENCE], [7, "jingle", 106, 35572]]);
  assert.deepEqual([at(f), varbit(f, CUTSCENE), f.player.getPrivateArea()], [HOUSE, 0, null]);
  assert.match(h.shown(f)?.text ?? "", /^Well, here I am\.\.\. at the drunken dwarf's relative's residence/);
  await h.continueLine(f);
  assert.equal(h.shown(f), null);
  assert.equal(f.player.getMovementQueue().isMovementBlocked(), false);
});

test("a player without the levels does not start, and hears nothing of the house", async (t) => {
  const f = await startQuest(t);
  f.player.getSkillManager().setMaxLevels(core.Skill.COOKING, 21);
  await h.continueLine(f);
  tick(f, 10);
  assert.deepEqual([h.stage(f), at(f), h.shown(f)], [0, OFFICE, null]);
  assert.ok(f.messages.some(({ text }) => /Cooking level of at least 22/.test(text)));
});

test("the toast takes three ticks, and the seed comes with Gauss's next line (A t2566-2572, B t11415-11420)", async (t) => {
  const f = actor(t, { stage: 3, tile: [2913, 10221, 0], items: () => [I.BEER_GLASS], attributes: { seeds: 1 } });
  const gauss = h.spawn(f, N.GAUSS, [2914, 10221, 0]);
  await h.talk(f, gauss);
  await until(f, "Hurrah for the human!");
  await h.continueLine(f);
  await h.continueLine(f);
  assert.deepEqual([h.shown(f).who, h.shown(f).text], ["Gauss", "Cheers!"]);
  const poses = [];
  const pose = gauss.performAnimation.bind(gauss);
  gauss.performAnimation = (animation) => { poses.push([f.tick, animation.getId(), animation.getDelay()]); return pose(animation); };
  await reply(f);
  const start = f.tick;
  assert.deepEqual([f.animations.at(-1), poses], [{ tick: start, id: 2343 }, [[start, 2342, 30]]]);
  assert.deepEqual(since(f, start, "sound"), [[0, "sound", 1115, 1, 30]]);
  tick(f, 2);
  assert.equal(h.shown(f), null);
  assert.equal(f.player.getInventory().getAmount(I.KELDA_SEED), 0);
  tick(f);
  assert.match(h.shown(f).text, /^That was fun!/);
  assert.equal(f.player.getInventory().getAmount(I.KELDA_SEED), 1);
});

test("the tale comes in three glimpses, and goes on with a Continue (A t5950-5995, C t228-273)", async (t) => {
  const f = await tellTale(t);
  await reply(f);
  const zero = first(f, "dark");
  tick(f, 45);
  assert.deepEqual(since(f, zero, "dark", "light"),
    [[0, "dark"], [4, "light"], [14, "dark"], [18, "light"], [26, "dark"], [30, "light"], [38, "dark"], [42, "light"]]);
  assert.deepEqual(since(f, zero, "line").slice(0, 3),
    [[7, "line", "...and then I nearly fell into the Abyss! But I..."], [21, "line", "...so I had to run for my life, but then..."], [33, "line", "...pink dragons..."]]);
  assert.deepEqual(since(f, zero, "head").slice(0, 3), [[7, "head", 571], [21, "head", 567], [33, "head", 571]]);
  assert.match(h.shown(f)?.text ?? "", /^\.\.\.and I don't really remember anything after that/);
  assert.equal(varbit(f, STAGE), 65);
  await until(f, "If you shay sho...");
  assert.equal(varbit(f, STAGE), 70);
});

/** Scene -> [how it is reached, how it starts, its length, the stage once it is cut short from tick `from` on, where it leaves them]. */
const SCENES = {
  "the opening": [startQuest, (f) => reply(f), 68, () => 1, HOUSE, 4],
  "the tale": [tellTale, (f) => reply(f), 45, () => 9, null, 99],
};
/** Nothing of a scene is left on its player. */
function letGo(f, what) {
  const { player } = f;
  assert.deepEqual([player.getMovementQueue().isMovementBlocked(), player.isUntargetable(), varbit(f, CUTSCENE), varbit(f, X.MINIMAP), f.dark()], [false, false, 0, 0, false], what);
  assert.deepEqual([player.getPrivateArea(), player.getRenderAnimations(), player.getAttribute("music:hold") === true], [null, null, false], what);
  assert.equal([...core.World.getNpcs()].filter((npc) => npc?.__questSceneOwner === player).length, 0, `${what}: its people`);
  assert.equal(player.getPacketSender().getSubInterfaceAt((161 << 16) | 8), undefined, `${what}: the titles`);
}
for (const [name, [reach, start, length, stageAt, exit, copied]] of Object.entries(SCENES)) {
  const ticks = [...new Set([0, 1, 3, 4, 5, 7, 8, 9, 10, 13, 17, 30, 44, 62, 64, 66, 100, 121, 140, 160, 163, 166, 175, 185, length - 1])].filter((when) => when < length);
  test(`${name}: a player who dies, teleports, is moved or logs out is let go at any tick, and it does not go on`, async () => {
    for (const when of ticks) for (const [out, leave] of Object.entries({ ...AWAY, "a logout": X.logout, "a shove": (f) => X.force(f) })) await each(async (t) => {
      const f = await reach(t), what = `${out} at tick ${when} of ${name}`;
      await start(f);
      tick(f, when);
      const said = f.said.length, inCopy = !!f.player.getPrivateArea();
      leave(f);
      if (out === "a death" && exit && when >= copied && at(f).join() !== exit.join()) {
        tick(f);
        assert.deepEqual(at(f), exit, `${what}: they fall, and leave their grave, on the real map`);
      }
      tick(f, 14);
      assert.equal(h.stage(f), stageAt(when), what);
      assert.deepEqual(f.said.slice(said).filter(({ text }) => text?.trim()), [], what);
      if (out === "a logout") {
        if (exit && when >= copied) assert.ok(!f.player.getPrivateArea(), what);
        assert.ok(at(f)[0] < 6400, `${what}: saved on the real map, at ${at(f)}`);
        return;
      }
      letGo(f, what);
      if (out === "a shove" && inCopy) assert.deepEqual(at(f), exit, `${what}: not where it would have landed in the copy`);
      if (out === "a move by the server") assert.ok(X.near(f, X.LUMBRIDGE) || (exit && at(f).join() === exit.join()), `${what}: at ${at(f)}`);
      assert.ok(at(f)[0] < 6400, `${what}: at ${at(f)}`);
    });
  });

  test(`${name}: the player's own clicks change nothing`, async () => {
    for (const [out, press] of Object.entries(CLICKS)) await each(async (t) => {
      const f = await reach(t);
      await start(f);
      for (let when = 0; when < length; when += 5) {
        const here = at(f).join();
        await press(f);
        tick(f, 0);
        assert.equal(at(f).join(), here);
        tick(f, Math.min(5, length - when));
      }
      const done = { "the opening": () => /^Well, here I am/.test(h.shown(f)?.text), "the tale": () => /^\.\.\.and I don't really/.test(h.shown(f)?.text),
      }[name];
      assert.ok(done(), `${out}: it is played to its end`);
    });
  });

  test(`${name}: a window, a prompt or another chat over it ends it, and stays`, async () => {
    const kinds = [...Object.keys(X.WINDOWS), ...X.KINDS];
    for (const when of ticks) for (const [index, kind] of kinds.entries()) {
      if (!EVERY && ticks.indexOf(when) % 3 !== index % 3) continue;
      await each(async (t) => {
        const f = await reach(t), what = `${kind} at tick ${when} of ${name}`;
        await start(f);
        tick(f, when);
        const other = X.WINDOWS[kind] ? null : X.replaceTalk(f, kind);
        if (!other) X.WINDOWS[kind][0](f);
        tick(f, 6);
        if (other) X.stillUp(f, other, what);
        else assert.ok(X.WINDOWS[kind][1](f), `${what}: still up`);
        assert.equal(h.stage(f), stageAt(when), what);
        letGo(f, what);
        if (exit && when >= copied) assert.deepEqual(at(f), exit, what);
      });
    }
  });
}

test("two players in the opening: one leaves, the other's goes on to its end", async (t) => {
  const stays = await startQuest(t), goes = await startQuest(t);
  await reply(stays);
  await reply(goes);
  tick(stays, 20);
  AWAY["a move by the server"](goes);
  tick(stays, 50);
  assert.match(h.shown(stays)?.text ?? "", /^Well, here I am/);
  assert.deepEqual(at(stays), HOUSE);
  letGo(stays, "the one who stays");
  letGo(goes, "the one who goes");
});

test("a tale cut short is told again without another stout", async (t) => {
  const f = await tellTale(t);
  await reply(f);
  tick(f, 10);
  X.replaceTalk(f, X.KINDS[1]);
  tick(f, 3);
  await reply(f, { type: "interface_close" });
  tick(f, 2);
  await h.talk(f, f.dwarf);
  assert.match(h.shown(f)?.text ?? "", /^The Red Axe\? You want to know about them/);
});
