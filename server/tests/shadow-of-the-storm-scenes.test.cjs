// Run after `yarn build`: node --test tests/shadow-of-the-storm-scenes.test.cjs
//
// Shadow of the Storm's three cutscenes: the escort, the first ritual's end and the summoning. That a cutscene holds the player's own clicks, and
// what each leaves behind for one taken out of it, are ours: no recording tries either.
process.env.DISABLE_PLAYER_BOTS = "1";
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const X = require("./helpers/shadow-of-the-storm.cjs");
const { h, S, BIT, ALL_ARRIVED, NPC, ROOM, DOWN, HELPERS, DENATH_ORDER, BOOK_ORDER, tick, at, varbit, own, each, actor, talkTo, itemOption, speaks, free } = X;

let core, I, N;
before(async () => { ({ core, I, N } = await X.setup()); });
after(() => h.PM.emitServerShutdown({}));

const BLACK = () => [["CAPE_SLOT", I.BLACK_CAPE], ["BODY_SLOT", I.BLACK_DESERT_SHIRT], ["LEG_SLOT", I.BLACK_DESERT_ROBE]];
const helpers = (f) => Number(f.player.getAttribute(HELPERS)) || 0;
const inScene = (f) => varbit(f, 542) === 1;

/** Goes through the talk with `picks` for its menus until `done`. */
async function goTo(f, picks, done) {
  for (let i = 0; i < 80 && !done(f); i++) {
    const line = speaks(f);
    if (!line) tick(f);
    else if (line.who === "menu") await h.choose(f, picks.shift());
    else await h.continueLine(f);
  }
  assert.ok(done(f), `reached, stage ${h.stage(f)} at ${at(f)}: ${JSON.stringify(f.said.slice(-6))}`);
}
async function chant(t, stage, order, helperBits) {
  const f = actor(t, { stage, at: ROOM, items: () => [I.DEMONIC_SIGIL, I.SILVERLIGHT_2, I.DEMONIC_TOME], helpers: helperBits });
  h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
  tick(f, 2);
  f.player.moveTo(new core.Location(...(stage === S.READY ? [2720, 4903, 2] : [2718, 4902, 2])));
  tick(f, 2);
  await itemOption(f, I.DEMONIC_SIGIL, "Chant");
  await goTo(f, [...order], inScene);
  return f;
}
const SCENES = {
  "the escort": async (t) => {
    const f = actor(t, { stage: S.INFILTRATE, at: DOWN, items: () => [I.SILVERLIGHT_2], worn: BLACK });
    await talkTo(NPC.DAVE_PORTAL)(f);
    await goTo(f, ["I want to join your group.", "I'm evil!"], () => h.stage(f) === S.IN_GROUP);
    return f;
  },
  "the first ritual's end": (t) => chant(t, S.RITUAL, DENATH_ORDER, 0),
  "the summoning": (t) => chant(t, S.READY, BOOK_ORDER, ALL_ARRIVED),
};
/** Ticks into the scene at which each exit is tried. */
const AT = { "the escort": [0, 1, 12, 38], "the first ritual's end": [0, 6, 14], "the summoning": [0, 4, 9] };

for (const [name, enter] of Object.entries(SCENES)) {
  test(`${name}: the player's own clicks leave the scene and its line as they are`, async () => {
    for (const [index, [click, press]] of Object.entries(X.CLICKS).entries()) await each(async (t) => {
      const f = await enter(t), ticks = AT[name][index % AT[name].length];
      tick(f, ticks);
      const before = [f.player.getPacketSender().getChatboxGroupId(), speaks(f)?.text, ...at(f)], what = `${click} ${ticks} ticks in`;
      const running = f.player.isRunningReturn();
      await press(f);
      assert.deepEqual([f.player.getPacketSender().getChatboxGroupId(), speaks(f)?.text, ...at(f)], before, what);
      assert.equal(f.player.isRunningReturn(), running, what);
    });
  });

  test(`${name}: one taken out of it is free, with no box, camera or cutscene left on`, async () => {
    for (const [exit, leave] of Object.entries(X.AWAY)) for (const ticks of AT[name]) await each(async (t) => {
      const f = await enter(t), what = `${exit} ${ticks} ticks in`;
      tick(f, ticks);
      const stage = h.stage(f);
      await leave(f);
      if (exit === "a spell" || exit === "a teleport tab") {
        // The scene refuses a teleport; nothing changes for one who tried.
        tick(f, 8);
        if (at(f)[0] > 2600 && at(f)[0] < 2800) return;
      }
      tick(f, 45);
      assert.equal(h.stage(f), stage, what);
      assert.ok(!(at(f)[0] > 2600 && at(f)[0] < 2800), `${what}: ${at(f)}`);
      free(f, what);
      if (stage >= S.RITUAL_DONE) assert.ok(helpers(f) & BIT.DENATH, `${what}: Denath is gone`);
      if (stage >= S.SUMMONED) assert.ok(helpers(f) & BIT.MATTHEW, `${what}: Matthew is dead`);
      await X.send(f, { type: "move", worldX: at(f)[0] + 2, worldY: at(f)[1], modifierFlags: 0, run: false });
      const was = at(f);
      tick(f, 3);
      assert.notDeepEqual(at(f), was, `${what}: walks`);
    });
  });
}

test("the portal closing behind one who is carried off on that tick shows them nothing; the portal shows it when they are back", async () => {
  await each(async (t) => {
    const f = actor(t, { stage: S.RITUAL_DONE, at: [2720, 4884, 2], helpers: BIT.DENATH });
    h.PM.emitPlayerLogin({ player: f.player, username: f.player.getUsername(), isNewAccount: false });
    f.player.moveTo(new core.Location(...X.LUMBRIDGE));
    tick(f, 14);
    assert.equal(helpers(f) & BIT.TANYA, 0);
    assert.equal(h.stage(f), S.RITUAL_DONE);
    free(f, "carried off");
    assert.equal(own(f, 919), undefined);
  });
});

test("falling rocks hit nobody who has left before they land", async () => {
  await each(async (t) => {
    const f = actor(t, { stage: S.PREPARE, at: [2721, 4886, 0], helpers: BIT.DENATH | BIT.TANYA });
    const before = f.player.getHitpoints(), message = f.player.getPacketSender().sendMessage;
    // Taken away on the tick they fall, before the hit of the tick after.
    f.player.getPacketSender().sendMessage = function (text, ...rest) {
      if (text === "You are hit by falling rocks!") { f.fell = true; f.player.moveTo(new core.Location(...X.LUMBRIDGE)); }
      return message.call(this, text, ...rest);
    };
    await h.clickObject(f, 6372, [2721, 4884]);
    assert.ok(f.fell, "control: they fall");
    tick(f, 4);
    assert.equal(f.player.getHitpoints(), before);
  });
});
