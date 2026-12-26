// Run after `yarn build`: node --test tests/wanted-scenes-left.test.cjs
// Wanted!'s CommOrb scenes left behind: the player dies, logs out, teleports or is moved, or something else opens. Nothing more of
// the scene happens, nobody stays held, and a stop whose trail had not moved on can be scanned again. The clicks that would close a
// held line do nothing. Ours: no public recording shows it.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const W = require("./helpers/wanted-scenes.cjs");
const { h, S, STOPS, hunt, CUTSCENE, KNIGHT, MINE_EXIT, HAT, LUMBRIDGE, OTHERS, Scenes, scanned, finale, boxes, owned, kill, slay, orb, packet, progress, varbit, chat, pack } = W;
const { AWAY, CLICKS, readyToTeleport, logout } = require("./helpers/tears-of-guthix-interrupts.cjs");

before(W.setup);
after(() => h.teardown());

const trail = (f) => { const { stage, wire, saved } = progress(f); return { stage, wire, saved }; };
const free = (f) => assert.deepEqual([varbit(f, CUTSCENE), owned(f)?.getId() ?? null, f.player.getMovementQueue().isMovementBlocked?.() ?? false], [0, null, false]);
const texts = (f, from = 0) => boxes(f, from).map(([, text]) => text);
const LONG = 8;

/** Two ticks into a scene, halfway to its trail step, just after it, and its last line. */
const moments = (position) => {
  const { lines, advance, off } = Scenes.POSITION_SCENES[position];
  return [...new Set([1, 3, Math.floor((advance ?? off) / 2), (advance ?? off) + 1, lines.at(-1)])];
};
const LEAVES = {
  "a death": AWAY["a death"],
  "a move": AWAY["a move"],
  "a move of one tile": (f) => { const at = f.player.getLocation(); f.player.moveTo(new h.core.Location(at.getX() + 1, at.getY(), at.getZ())); },
};
for (const position of Object.keys(STOPS)) {
  for (const [name, leave] of Object.entries(LEAVES)) test(`stop ${position}: ${name} ends its scene, with nothing more of it`, async () => {
    for (const ticks of moments(position)) {
      const f = await scanned(position, ticks), was = trail(f), items = pack(f).length;
      await leave(f);
      const said = boxes(f).length;
      h.ticks(f, LONG);
      assert.deepEqual([trail(f), texts(f, said)], [was, []], `at ${ticks}`);
      assert.ok(pack(f).length <= items);
      free(f);
      assert.equal(chat(f), -1);
      const left = Scenes.POSITION_SCENES[position].lines.at(-1) - ticks;
      h.ticks(f, Math.min(left, 40));
      assert.deepEqual([trail(f), texts(f, said)], [was, []], `later, at ${ticks}`);
      f.leave();
    }
  });
  test(`stop ${position}: a logout ends its scene, and an unfinished stop is scanned again`, async () => {
    for (const ticks of moments(position)) {
      const f = await scanned(position, ticks), was = trail(f), items = pack(f);
      logout(f);
      assert.deepEqual([trail(f), pack(f)], [was, items], `at ${ticks}`);
      assert.ok(!owned(f));
      f.leave();
    }
    const f = await scanned(position, 3), first = texts(f).at(-1);
    f.player.moveTo(new h.core.Location(...LUMBRIDGE));
    h.ticks(f, 3);
    f.player.moveTo(new h.core.Location(...STOPS[position].at));
    h.ticks(f, 2);
    await orb("Scan")(f);
    h.ticks(f, 2);
    assert.deepEqual([texts(f).at(-1), varbit(f, CUTSCENE)], [first, 1]);
    f.leave();
  });
  test(`stop ${position}: another box ends its scene and stays`, async () => {
    for (const [kind, [group, open]] of Object.entries(OTHERS)) for (const ticks of moments(position).slice(0, 3)) {
      const f = await scanned(position, ticks), was = trail(f);
      open(f.player);
      h.ticks(f, LONG);
      assert.deepEqual([chat(f), trail(f)], [group, was], `${kind} at ${ticks}`);
      free(f);
      f.leave();
    }
  });
  test(`stop ${position}: the clicks that close a chat do nothing in its scene`, async () => {
    const { lines, off } = Scenes.POSITION_SCENES[position];
    const play = async (click) => {
      const f = await scanned(position, 3), at = [f.player.getLocation().getX(), f.player.getLocation().getY()], from = f.from;
      const end = Math.min(off, 40);
      while (f.tick - from < end - 1) {
        if (click && f.tick - from < Math.min(off - 1, 21)) await click(f);
        h.tick(f);
      }
      const now = [f.player.getLocation().getX(), f.player.getLocation().getY()];
      const result = { said: boxes(f), moved: now[0] !== at[0] || now[1] !== at[1] };
      f.leave();
      return result;
    };
    const undisturbed = await play();
    assert.ok(undisturbed.said.length >= lines.filter((tick) => tick < Math.min(off, 40)).length - 2);
    for (const [name, click] of Object.entries(CLICKS)) assert.deepEqual(await play(click), undisturbed, name);
  });
}

for (const name of ["a teleport spell", "a teleport tablet"]) test(`${name} between the scan and Solus: no scene`, async () => {
  const f = await scanned(1, 0), was = trail(f);
  readyToTeleport(f);
  await AWAY[name](f);
  h.ticks(f, 12);
  assert.deepEqual([trail(f), texts(f)], [was, []]);
  free(f);
  f.leave();
});

test("the Flames of Zamorak: the hit comes with the player's hurt voice, in the voice they chose; with 10 Hitpoints neither comes", async () => {
  // 8f6aed1f: 1655 at t806, then the hit of 64 and 518 at t807, both sounds at delay 20; ded1bb52: 1655 at t1140, 63 and 521 at t1141.
  for (const [hitpoints, type, voices] of [[74, 0, [518, 519, 520, 521]], [73, 1, [509, 510]], [10, 0, null]]) {
    const f = hunt(4, { ...STOPS[4] }), { player } = f, sender = player.getPacketSender(), sounds = [], hits = [];
    player.setAttribute("hit-sounds:type", type);
    player.getSkillManager().setMaxLevels(h.core.Skill.HITPOINTS, 80, false);
    player.setHitpoints(hitpoints);
    const { sendSoundEffect } = sender, { addTickHit } = player;
    sender.sendSoundEffect = function (id, loop, delay, ...rest) { sounds.push([f.tick - f.from, id, delay]); return sendSoundEffect.call(this, id, loop, delay, ...rest); };
    player.addTickHit = function (hit) { hits.push([f.tick - f.from, hit.getDamage()]); return addTickHit.call(this, hit); };
    await orb("Scan")(f);
    f.from = f.tick;
    h.ticks(f, 52);
    assert.deepEqual(hits, voices ? [[50, hitpoints - 10]] : [], `from ${hitpoints}`);
    assert.deepEqual(sounds.map(([tick, id, delay]) => [tick, voices?.includes(id) ? "voice" : id, delay]), [[49, 1655, 20], ...(voices ? [[50, "voice", 20]] : [])], `from ${hitpoints}`);
    assert.equal(player.getHitpoints(), 10);
    f.leave();
  }
});

test("a step between the scan and Solus: the scene plays from there", async () => {
  const f = await scanned(1, 0);
  await CLICKS["a one-tile walk"](f);
  h.ticks(f, 3);
  assert.equal(varbit(f, CUTSCENE), 1);
  f.leave();
});

test("walked out of the stop before Solus comes, two ticks after the scan: a failed scan; a tile inside it, his scene", async () => {
  // Canifis's zone begins at x 3456. The client's own walk click and Scan, on the world's order of a tick.
  const tick = h.tick;
  h.tick = h.worldTick;
  try {
    for (const [from, out] of [[3456, true], [3462, false]]) {
      const f = hunt(1, { at: [from, 3484, 0], destination: 1, pending: 6 }), was = trail(f);
      await packet(f, { type: "move", worldX: from - 4, worldY: 3484, modifierFlags: 0 });
      await orb("Scan")(f);
      h.ticks(f, 6);
      assert.equal(f.player.getLocation().getX() < 3456, out);
      assert.deepEqual([varbit(f, CUTSCENE), !!owned(f), !!h.shown(f)], out ? [0, false, true] : [1, true, false], `from ${from}`);
      if (out) {
        assert.equal(h.shown(f).who, "Savant");
        assert.deepEqual(trail(f), was);
      }
      f.leave();
    }
  } finally { h.tick = tick; }
});

test("Scan and Contact while a scene plays do nothing, and it plays on", async () => {
  // The fifth stop's last lines come after its cutscene: a click in the pack closes the one that is up, as anywhere, and the next comes.
  for (const [position, ticks] of [[1, 0], [1, 10], [2, 10], [3, 10], [4, 10], [5, 10], [5, 157], [6, 10]]) for (const option of ["Scan", "Contact"]) {
    const f = await scanned(position, ticks), told = f.messages.length, up = chat(f), cut = varbit(f, CUTSCENE);
    await orb(option)(f);
    assert.deepEqual([f.messages.length, chat(f), varbit(f, CUTSCENE), h.shown(f)], [told, ticks === 157 ? -1 : up, cut, null], `stop ${position} +${ticks}: ${option}`);
    h.ticks(f, Scenes.POSITION_SCENES[position].lines.at(-1) - ticks);
    assert.ok(h.shown(f), `stop ${position} +${ticks}: ${option}: its last line comes`);
    f.leave();
  }
});

test("the sixth stop's last line: only its own continue calls the knight, and only for a player still there", async () => {
  const last = Scenes.POSITION_SCENES[6].lines.at(-1);
  for (const [name, act] of [...Object.entries(CLICKS), ...Object.entries(LEAVES)]) {
    const f = await scanned(6, last);
    await act(f);
    h.ticks(f, 4);
    if (h.shown(f)) await h.continueLine(f); // a click that closes no chat
    else assert.ok(!owned(f, KNIGHT), name);
    f.leave();
  }
  for (const [name, leave] of Object.entries(LEAVES)) {
    const f = await scanned(6, last);
    await f.connection.dispatch([{ type: "dialogue_continue", widgetId: (231 << 16) | 5, childIndex: -1 }]);
    f.connection.processTurnPackets();
    await leave(f); // the same tick as the continue
    h.ticks(f, 4);
    assert.ok(!owned(f, KNIGHT), `continued, then ${name}`);
    f.leave();
  }
});

/** The knight up and beaten. */
async function knightBeaten(before) {
  const f = await scanned(6, Scenes.POSITION_SCENES[6].lines.at(-1));
  await h.continueLine(f);
  h.ticks(f, 2);
  const knight = owned(f, KNIGHT);
  assert.ok(knight);
  await before?.(f);
  kill(f, knight);
  h.core.World.getNpcs().remove?.(knight);
  return f;
}
test("the knight's death: Savant's results stop with the player's leaving; the clue and the trail step are theirs", async () => {
  for (const [name, leave] of Object.entries(LEAVES)) {
    const f = await knightBeaten();
    assert.equal(h.stage(f), S.HUNT);
    assert.equal(f.player.getAttribute("quest.wanted.mission"), 7);
    assert.ok(pack(f).includes("7937 x20"));
    h.ticks(f, 6);
    const was = trail(f);
    await leave(f);
    const said = boxes(f).length;
    h.ticks(f, 40);
    assert.deepEqual([trail(f), texts(f, said), chat(f)], [was, [], -1], name);
    f.leave();
  }
  for (const [kind, [group, open]] of Object.entries(OTHERS)) {
    const f = await knightBeaten((g) => open(g.player));
    assert.equal(f.player.getAttribute("quest.wanted.mission"), 7);
    h.ticks(f, 10);
    assert.equal(chat(f), group, kind);
    f.leave();
  }
  const f = await knightBeaten((g) => g.player.setHitpoints(0));
  assert.equal(f.player.getAttribute("quest.wanted.mission"), 6, "dead with him: the stop is scanned again");
  f.leave();
});

test("the knight's death is counted once, whatever the orb does while he fights or falls", async () => {
  // With the client's packets and the world's own death task: the option on each tick from the killing hit on, or a box or a window then.
  const clue = (f) => [f.player.getAttribute("quest.wanted.mission"), pack(f).filter((item) => item.startsWith("7937 "))];
  const acts = { nothing: null, ...Object.fromEntries(["Scan", "Contact", "Playback"].map((option) => [option, orb(option)])),
    ...Object.fromEntries(Object.entries(OTHERS).map(([kind, [, open]]) => [kind, (f) => open(f.player)])) };
  for (const [name, act] of Object.entries(acts)) for (const wait of act ? [0, 1, 2, 3, 4, 5, 6] : [0]) {
    const f = await scanned(6, Scenes.POSITION_SCENES[6].lines.at(-1));
    await h.continueLine(f);
    h.ticks(f, 2);
    slay(f, owned(f, KNIGHT), wait);
    await act?.(f);
    h.ticks(f, 12);
    assert.deepEqual([clue(f), !!owned(f, KNIGHT)], [[7, ["7937 x20"]], false], `${name}, ${wait} after the blow`);
    h.ticks(f, 50);
    if (chat(f) >= 0) f.player.getPacketSender().sendInterfaceRemoval();
    await orb("Scan")(f);
    h.ticks(f, 4);
    assert.deepEqual(clue(f), [7, ["7937 x20"]], "and no second");
    f.leave();
  }
});
test("a Scan between the last line's continue and the knight, or with him up, brings no second scene; he still counts", async () => {
  for (const ticks of [0, 1, 3]) {
    const f = await scanned(6, Scenes.POSITION_SCENES[6].lines.at(-1));
    await packet(f, { type: "dialogue_continue", widgetId: (231 << 16) | 5, childIndex: -1 });
    h.ticks(f, ticks);
    const heard = f.said.length;
    await orb("Scan")(f);
    h.ticks(f, 5);
    assert.deepEqual([varbit(f, CUTSCENE), !!owned(f, KNIGHT)], [0, true], `${ticks} after it`);
    if (ticks === 3) assert.ok(f.said.length > heard, "with him up, the scan finds nothing");
    slay(f, owned(f, KNIGHT), 12);
    assert.equal(f.player.getAttribute("quest.wanted.mission"), 7);
    f.leave();
  }
});
test("the knight falling as his owner runs off, out of his reach, still counts", async () => {
  for (const wait of [0, 1, 2, 3, 4]) {
    const f = await scanned(6, Scenes.POSITION_SCENES[6].lines.at(-1));
    await h.continueLine(f);
    h.ticks(f, 1 + wait);
    slay(f, owned(f, KNIGHT));
    const [x, y] = STOPS[6].at;
    f.player.setLocation(new h.core.Location(x + 20, y, 0));
    h.ticks(f, 12);
    assert.equal(f.player.getAttribute("quest.wanted.mission"), 7, `${wait}`);
    f.leave();
  }
});

test("the finale: a forced movement around the way home lands first, and the player is home all the same", async () => {
  // The engine's own task (an agility obstacle, a knockback), begun at each tick around the fade and the way home, +13 and +17 after Solus.
  const { ForceMovement, Location, ForceMovementTask, TaskManager } = h.core;
  for (const begins of [0, 12, 14, 15, 16, 17, 18, 21]) for (const lasts of [1, 3, 6]) {
    const f = finale(120);
    kill(f, owned(f));
    h.ticks(f, begins);
    TaskManager.submit(new ForceMovementTask(f.player, lasts, new ForceMovement(f.player.getLocation().clone(), new Location(0, 1), 0, 60, 0, 819)));
    h.ticks(f, 17 - Math.min(begins, 17) + lasts + 8);
    const { player } = f, at = [player.getLocation().getX() - MINE_EXIT[0], player.getLocation().getY() - MINE_EXIT[1]], when = `${lasts} ticks from +${begins}`;
    assert.ok(at[0] === 0 && [0, 1].includes(at[1]), `${when}: ${at}`);
    assert.equal(at[1], begins < 17 ? 0 : 1, `${when}: a movement begun in the mine never moves the player at home`);
    assert.deepEqual([h.stage(f), player.getPrivateArea() ?? null, player.getForceMovement(), player.getMovementQueue().isMovementBlocked?.() ?? false], [S.DEFEATED, null, null, false], when);
    assert.equal(player.getPacketSender().getSubInterfaceAt((161 << 16) | 1)?.groupId === 174, false, `${when}: the fade is gone`);
    if (begins < 17) assert.ok(texts(f).at(-1).startsWith("VERY well done"), when);
    f.leave();
  }
});

test("the finale: a death on the way leaves the hunt where it was; Solus beaten first, the hat and the stage are theirs", async () => {
  for (const tick of [10, 40, 80, 110, 120]) {
    const f = finale(tick), was = trail(f);
    await AWAY["a death"](f);
    h.ticks(f, 12);
    assert.deepEqual([trail(f), varbit(f, CUTSCENE), owned(f)?.getId() ?? null, chat(f)], [was, 0, null, -1], `at ${tick}`);
    const said = boxes(f).length;
    h.ticks(f, 30);
    assert.deepEqual(texts(f, said), []);
    f.leave();
  }
  for (const wait of [0, 1, 5, 15]) {
    const f = finale(120);
    kill(f, owned(f));
    h.ticks(f, wait);
    await AWAY["a death"](f);
    h.ticks(f, 14);
    assert.equal(h.stage(f), S.DEFEATED, `${wait} after him`);
    assert.ok(pack(f).includes(`${HAT} x1`) || wait > 1, `${wait}: ${pack(f)}`);
    const said = boxes(f).length;
    h.ticks(f, 20);
    assert.deepEqual(texts(f, said), []);
    f.leave();
  }
});

test("the finale: the clicks that close a chat do nothing in its cutscene, and another box is left alone", async () => {
  const run = async (act) => {
    const f = finale(9);
    await act?.(f);
    h.ticks(f, 14);
    const said = boxes(f);
    f.leave();
    return said;
  };
  const undisturbed = await run();
  assert.ok(undisturbed.length >= 2);
  for (const [name, click] of Object.entries(CLICKS)) assert.deepEqual(await run(click), undisturbed, name);
  for (const [kind, [group, open]] of Object.entries(OTHERS)) {
    const f = finale(9);
    open(f.player);
    h.ticks(f, 10);
    assert.deepEqual([chat(f), varbit(f, CUTSCENE)], [group, 1], kind);
    h.ticks(f, 87 - 19);
    assert.deepEqual([chat(f), varbit(f, CUTSCENE)], [group, 0], kind);
    f.leave();
  }
});

test("Savant's farewell waits for a player who is home and has nothing else open", async () => {
  const play = async (act) => {
    const f = finale(120);
    kill(f, owned(f));
    h.ticks(f, 18);
    assert.deepEqual([f.player.getLocation().getX(), f.player.getLocation().getY()], MINE_EXIT.slice(0, 2));
    const said = boxes(f).length;
    await act?.(f);
    h.ticks(f, 10);
    const heard = texts(f, said).some((text) => text.startsWith("VERY well done"));
    f.leave();
    return heard;
  };
  assert.equal(await play(), true);
  assert.equal(await play(LEAVES["a move"]), false);
  assert.equal(await play(AWAY["a death"]), false);
  assert.equal(await play((f) => OTHERS["a menu"][1](f.player)), false);
});
