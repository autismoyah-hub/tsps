// Run after `yarn build`: node --test tests/wanted-exits.test.cjs
// Every talk, menu, delayed answer, scene, walk-off, hand-over and fight of Wanted! by the exits the other wanted-* files leave out:
// the client's teleport spell and tablet, a logout, a walk, Escape, the run orb, an emote, a side tab, a forced movement, any window
// and a second player. Ours: no public recording leaves one.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const W = require("./helpers/wanted-scenes.cjs");
const { h, S, TALKS, OTHERS, STOPS, CUTSCENE, KNIGHT, HAT, FILLER, COMMORB, COINS, DAQUARIUS, CASTLE, CANIFIS, LUMBRIDGE, MINE_EXIT,
  Scenes, begin, stand, answer, until, walkThrough, nothingMore, continueNow, progress, orb, varbit, chat, pack, boxes, owned, kill, slay, packet, scanned, finale, partners } = W;
const { AWAY, CLICKS, readyToTeleport, logout, home } = require("./helpers/tears-of-guthix-interrupts.cjs");

before(W.setup);
after(() => h.teardown());

const OVERLAY = (161 << 16) | 17, SUB = 700;
/** Windows, each opened by the real call. */
const WINDOWS = {
  "the bank": [(f) => f.player.getBank(0).open(), (f) => f.player.getInterfaceId() === 12],
  "a creation menu": [(f) => f.player.getPacketSender().sendCreationMenu(new h.core.CreationMenu("How many?", [FILLER], { execute() {} })),
    (f) => f.player.getPacketSender().getSubInterfaceAt((162 << 16) | 568)?.groupId === 270],
  "an amount prompt": [(f) => {
    f.player.setEnteredAmountAction(f.action = { execute() {} });
    f.player.getPacketSender().sendEnterAmountPrompt("How many?");
  }, (f) => f.player.getEnteredAmountAction() === f.action],
  "a sub-interface modal": [(f) => f.player.getPacketSender().sendSubInterface(OVERLAY, SUB, 0),
    (f) => f.player.getPacketSender().getSubInterfaceAt(OVERLAY)?.groupId === SUB],
};
const force = (f) => {
  const { ForceMovement, Location } = h.core;
  f.player.setForceMovement(new ForceMovement(f.player.getLocation().clone(), new Location(0, 2), 0, 60, 0, 819));
};
const trail = (f) => { const { stage, wire, saved } = progress(f); return { stage, wire, saved }; };
/** The quest's own items; a teleport uses up runes or a tablet. */
const quests = (f) => pack(f).filter((item) => /^(6635|6636|995|7936|7937|4155|1775) /.test(item));
const said = (f, from) => f.said.slice(from).map(({ text }) => text);
const texts = (f, from = 0) => boxes(f, from).map(([, text]) => text);
const free = (f) => assert.deepEqual([varbit(f, CUTSCENE), owned(f)?.getId() ?? null, f.player.getMovementQueue().isMovementBlocked?.() ?? false], [0, null, false]);

for (const [name, talk] of Object.entries(TALKS)) {
  for (const way of ["a teleport spell", "a teleport tablet"]) test(`${way} at any line: nothing goes on: ${name}`, async () => {
    await walkThrough(talk, async (f, option) => {
      const was = trail(f), items = quests(f), heard = f.said.length;
      readyToTeleport(f);
      await AWAY[way](f);
      await answer(f, option);
      h.ticks(f, 10);
      assert.ok(home(f), "away");
      assert.deepEqual([trail(f), quests(f), said(f, heard), chat(f)], [was, items, [], -1]);
    });
  });
  test(`a logout at any line: nothing goes on: ${name}`, async () => {
    await walkThrough(talk, async (f, option) => {
      const was = trail(f), items = quests(f), heard = f.said.length;
      logout(f);
      f.player.setRegistered(false);
      await answer(f, option);
      h.ticks(f, 8);
      assert.deepEqual([trail(f), quests(f), said(f, heard)], [was, items, []]);
      f.player.setRegistered(true);
    });
  });
  for (const [way, click] of Object.entries(CLICKS)) test(`${way} at any line closes it for good or leaves it: ${name}`, async () => {
    await walkThrough(talk, async (f) => {
      const was = progress(f), line = h.shown(f)?.text, heard = f.said.length, group = chat(f);
      await click(f);
      const left = h.shown(f);
      if (left) assert.equal(left.text, line);
      else await continueNow(f, group, 1);
      h.ticks(f, 8);
      assert.deepEqual([progress(f), said(f, heard), h.shown(f)?.text ?? null], [was, [], left ? line : null]);
    });
  });
  for (const [kind, [open, stays]] of Object.entries(WINDOWS)) test(`${kind} over any line ends it and stays: ${name}`, async () => {
    await walkThrough(talk, async (f, option) => {
      const was = progress(f), heard = f.said.length, group = chat(f);
      const child = option === undefined ? -1 : h.shown(f).text.split("|").indexOf(option) + 1;
      open(f);
      await continueNow(f, group, child);
      h.ticks(f, 8);
      assert.ok(stays(f), "still up");
      assert.deepEqual([progress(f), said(f, heard), h.shown(f), f.player.getDialogueManager().isActive()], [was, [], null, false]);
    });
  });
}

// What comes a tick or two after a click, and the CommOrb's own menu.
const DELAYED = {
  "Savant's call from Canifis": { talk: { stage: S.EAST, at: CANIFIS, items: [COMMORB] }, start: orb("Scan"), ticks: 1 },
  "Savant's answer to a scan of the wrong place": { talk: { stage: S.HUNT, items: [COMMORB], attributes: { "quest.wanted.mission": 1, "wanted:destination": 1 } }, start: orb("Scan"), ticks: 2 },
};
for (const [name, { talk, start, ticks }] of Object.entries(DELAYED)) {
  test(`${name}: nothing comes to a player who has left or has something open`, async () => {
    const play = async (act) => {
      const f = stand(talk);
      await start(f);
      await act?.(f);
      h.ticks(f, ticks + 10);
      const result = { heard: said(f, 0).length, stage: h.stage(f) };
      return Object.assign(f, { result });
    };
    const undisturbed = await play();
    assert.ok(undisturbed.result.heard > 0);
    undisturbed.leave();
    for (const [way, act] of [...Object.entries(AWAY), ["a forced movement", force], ["a logout", (f) => { logout(f); f.player.setRegistered(false); }]]) {
      const f = await play(async (g) => { readyToTeleport(g); await act(g); });
      assert.deepEqual(f.result, { heard: 0, stage: talk.stage }, way);
      f.player.setRegistered(true);
      f.leave();
    }
    for (const [kind, [open, stays]] of Object.entries(WINDOWS)) {
      const f = await play(open);
      assert.deepEqual([f.result.heard, stays(f)], [0, true], kind);
      f.leave();
    }
    for (const [way, click] of Object.entries(CLICKS)) {
      const f = await play(click);
      assert.deepEqual(f.result, undisturbed.result, way);
      f.leave();
    }
    for (const [kind, [group, open]] of Object.entries(OTHERS)) {
      const f = await play((g) => open(g.player));
      assert.deepEqual([chat(f), h.stage(f)], [group, talk.stage], kind);
      f.leave();
    }
  });
}

test("the CommOrb used with another chatbox up still answers", async () => {
  for (const [kind, [, open]] of Object.entries(OTHERS)) for (const [option, talk, line] of [
    ["Contact", TALKS["Savant, first"], /./], ["Playback", { stage: S.CONTACTED, at: CASTLE, items: [COMMORB] }, /Current Assignment/],
    ["Contact", { stage: S.HUNT, items: [COMMORB], attributes: { "quest.wanted.mission": 1, "wanted:destination": 1 } }, /./],
  ]) {
    const f = stand(talk);
    open(f.player);
    await orb(option)(f);
    h.ticks(f, 3);
    const shown = h.shown(f)?.text ?? "";
    assert.ok(line.test(shown) && !/Something else|One.Two/.test(shown), `${option} over ${kind}: "${shown}"`);
    f.leave();
  }
});

test("Playback: the records are classified outside the White Knights' Castle, the dossiers and Cancel are not", async () => {
  const pick = async (talk, ...options) => {
    const f = await begin(talk);
    for (const option of options) await h.choose(f, option);
    for (let i = 0; i < 5 && !h.shown(f); i++) h.tick(f);
    const text = h.shown(f)?.text ?? null, box = chat(f);
    f.leave();
    return [text, box];
  };
  const inside = TALKS.Playback, outside = TALKS["Playback outside the castle"], RECORD = ["Current Assignment", "Solus Observation Record 1"];
  assert.equal((await pick(inside, ...RECORD))[0], "Lord Daquarius!");
  assert.match((await pick(outside, ...RECORD))[0], /^Our observation records are classified/);
  for (const talk of [inside, outside]) {
    assert.equal((await pick(talk, "Current Assignment", "Dossier on Solus Dellagar"))[0], "CLASSIFIED");
    assert.equal((await pick(talk, "Current Assignment", "Related Dossiers", "Lord Daquarius"))[0], "CLASSIFIED");
    assert.deepEqual(await pick(talk, "Cancel"), [null, -1]);
  }
});

test("a Black Knight killed with a window or another chatbox up: it stays and the kill counts; with neither, Daquarius speaks", async () => {
  const beaten = async (open) => {
    const f = stand({ stage: S.DAQUARIUS, items: [COMMORB], attributes: { "wanted:daquarius-hint": 1 } });
    open?.(f);
    const knight = h.spawn(f, 516, [2997, 3375, 0]);
    h.PM.emitNpcDeath({ killer: f.player, npc: knight, npcId: 516, location: { x: 2997, y: 3375, z: 0 } });
    h.ticks(f, 3);
    return f;
  };
  for (const [kind, [open, stays]] of Object.entries(WINDOWS)) {
    const f = await beaten(open);
    assert.deepEqual([stays(f), said(f, 0), f.player.getAttribute("quest.wanted.black-knight-dead")], [true, [], 1], kind);
    f.leave();
  }
  for (const [kind, [group, open]] of Object.entries(OTHERS)) {
    const g = await beaten((of) => open(of.player));
    assert.deepEqual([chat(g), g.player.getAttribute("quest.wanted.black-knight-dead")], [group, 1], kind);
    assert.ok(h.quest().buildJournal(g.player, h.quest()).join(" ").includes("ready to talk"));
    g.leave();
  }
  const f = await beaten();
  assert.match(h.shown(f).text, /^Stop! I will tell you/);
  f.leave();
});

test("two players in one talk each: what one does moves nothing of the other's", async () => {
  for (const [name, last] of [["the mage, paid", S.EAST], ["Tiffy, the orb bought", S.COMMORB], ["Amik, deputised", S.MISSION]]) {
    const one = await begin(TALKS[name]), two = await begin(TALKS[name]), was = progress(two), line = h.shown(two)?.text;
    for (let i = 0; i < 90 && h.stage(one) !== last; i++) {
      const options = h.shown(one)?.who === "menu" ? h.shown(one).text.split("|") : [];
      await answer(one, options.find((option) => /Solus Dellagar|buy one|^Yes|I'll help/i.test(option)) ?? options[0]);
    }
    assert.equal(h.stage(one), last, name);
    assert.deepEqual([progress(two), h.shown(two)?.text], [was, line], name);
    one.leave();
    two.leave();
  }
});

const moments = (position) => {
  const { lines, advance, off } = Scenes.POSITION_SCENES[position];
  return [...new Set([1, 3, Math.floor((advance ?? off) / 2), (advance ?? off) + 1, lines.at(-1)])];
};
for (const position of Object.keys(STOPS)) {
  for (const way of ["a teleport spell", "a teleport tablet"]) test(`stop ${position}: ${way} at any moment is refused, or ends the scene for good`, async () => {
    for (const ticks of moments(position)) {
      const f = await scanned(position, ticks);
      readyToTeleport(f);
      const was = trail(f), items = quests(f);
      await AWAY[way](f);
      const heard = boxes(f).length;
      h.ticks(f, 12);
      const gone = home(f);
      if (!gone) assert.ok(Scenes.POSITION_SCENES[position].lines.some((tick) => tick > ticks && tick <= ticks + 12) === texts(f, heard).length > 0
        || varbit(f, CUTSCENE) === 1, `held at ${ticks}`);
      else {
        assert.deepEqual([trail(f), quests(f), texts(f, heard), chat(f)], [was, items, [], -1], `at ${ticks}`);
        free(f);
      }
      f.leave();
    }
  });
  test(`stop ${position}: a forced movement ends its scene`, async () => {
    for (const ticks of moments(position)) {
      const f = await scanned(position, ticks), was = trail(f), items = quests(f), heard = boxes(f).length;
      force(f);
      h.ticks(f, 2);
      f.player.setForceMovement(null);
      h.ticks(f, 10);
      assert.deepEqual([trail(f), quests(f), texts(f, heard), chat(f)], [was, items, [], -1], `at ${ticks}`);
      free(f);
      f.leave();
    }
  });
  for (const [kind, [open, stays]] of Object.entries(WINDOWS)) test(`stop ${position}: ${kind} ends its scene and stays`, async () => {
    for (const ticks of moments(position)) {
      const f = await scanned(position, ticks), was = trail(f), heard = boxes(f).length;
      open(f);
      h.ticks(f, 8);
      assert.deepEqual([stays(f), trail(f), texts(f, heard)], [true, was, []], `at ${ticks}`);
      free(f);
      f.leave();
    }
  });
  test(`stop ${position}: two players scan at once, and each has their own scene`, async () => {
    const one = await scanned(position, 0), two = await scanned(position, 0), last = Scenes.POSITION_SCENES[position].lines.at(-1);
    const both = [one, two];
    h.ticks(one, 3); // the world's: both scenes move on
    assert.ok(owned(one) && owned(two) && owned(one) !== owned(two));
    one.player.moveTo(new h.core.Location(...LUMBRIDGE));
    h.ticks(two, last);
    assert.ok(!owned(one));
    assert.equal(trail(one).saved.split(",")[0], String(position));
    assert.ok(boxes(two).length > boxes(one).length);
    both.forEach((f) => f.leave());
  });
}

/** The knight up and fighting. */
async function knight() {
  const f = await scanned(6, Scenes.POSITION_SCENES[6].lines.at(-1));
  await h.continueLine(f);
  h.ticks(f, 3);
  assert.ok(owned(f, KNIGHT));
  return f;
}
test("the summoned knight goes with a player who leaves, and the stop is scanned again", async () => {
  for (const [way, act] of [...Object.entries(AWAY), ["a logout", logout]]) {
    const f = await knight(), was = trail(f);
    readyToTeleport(f);
    await act(f);
    h.ticks(f, 16);
    assert.deepEqual([!!owned(f, KNIGHT), trail(f)], [false, was], way);
    f.leave();
  }
  const f = await knight();
  f.player.moveTo(new h.core.Location(LUMBRIDGE[0], LUMBRIDGE[1], 0));
  h.ticks(f, 8);
  f.player.moveTo(new h.core.Location(...STOPS[6].at));
  h.ticks(f, 2);
  await orb("Scan")(f);
  h.ticks(f, 3);
  assert.equal(varbit(f, CUTSCENE), 1);
  f.leave();
});
test("a forced movement in the knight's fight changes nothing: his death still gives the clue", async () => {
  const f = await knight(), npc = owned(f, KNIGHT);
  force(f);
  h.ticks(f, 2);
  f.player.setForceMovement(null);
  kill(f, npc);
  h.core.World.getNpcs().remove?.(npc);
  h.ticks(f, 2);
  assert.deepEqual([f.player.getAttribute("quest.wanted.mission"), pack(f).includes("7937 x20")], [7, true]);
  f.leave();
});
test("the knight beaten with a window open: the clue and the step are the player's, and the window stays", async () => {
  for (const [kind, [open, stays]] of Object.entries(WINDOWS)) {
    const f = await knight(), npc = owned(f, KNIGHT);
    open(f);
    kill(f, npc);
    h.core.World.getNpcs().remove?.(npc);
    h.ticks(f, 8);
    assert.deepEqual([stays(f), f.player.getAttribute("quest.wanted.mission"), pack(f).includes("7937 x20")], [true, 7, true], kind);
    f.leave();
  }
});
test("one player's leaving takes their own knight and no other's", async () => {
  const one = await knight(), two = await knight();
  const was = trail(two);
  one.player.moveTo(new h.core.Location(...LUMBRIDGE));
  h.ticks(one, 8);
  assert.deepEqual([!!owned(one, KNIGHT), !!owned(two, KNIGHT), trail(two)], [false, true, was]);
  one.leave();
  two.leave();
});

/** A level gained with nothing open: the game's own box of it (233) is up. */
function levelUp(f) {
  f.player.getSkillManager().addExperience(h.core.Skill.COOKING, 5000);
  for (let i = 0; i < 4 && chat(f) !== 233; i++) h.tick(f);
  assert.equal(chat(f), 233);
}
test("a kill with the level-up box up counts, and the box stays: a Black Knight, the summoned knight and Solus, by their own deaths", async () => {
  const f = stand({ stage: S.DAQUARIUS, items: [COMMORB], attributes: { "wanted:daquarius-hint": 1 } });
  levelUp(f);
  slay(f, h.spawn(f, 516, [2997, 3375, 0]), 12);
  assert.deepEqual([chat(f), f.player.getAttribute("quest.wanted.black-knight-dead"), said(f, 0)], [233, 1, []]);
  f.leave();
  const g = await knight();
  levelUp(g);
  slay(g, owned(g, KNIGHT), 12);
  assert.deepEqual([chat(g), g.player.getAttribute("quest.wanted.mission"), pack(g).includes("7937 x20")], [233, 7, true]);
  g.leave();
  const last = finale(120);
  levelUp(last);
  slay(last, owned(last), 40);
  assert.deepEqual([chat(last), h.stage(last), pack(last).includes(`${HAT} x1`), last.player.getLocation().getX()], [233, S.DEFEATED, true, MINE_EXIT[0]]);
  last.leave();
});
test("a Black Knight's death counts for the player who beat him and for no bystander", async () => {
  const talk = { stage: S.DAQUARIUS, items: [COMMORB], attributes: { "wanted:daquarius-hint": 1 } };
  const one = stand(talk), other = stand(talk), was = progress(other);
  const npc = h.spawn(one, 516, [2997, 3375, 0]);
  npc.getCombat().addDamage(other.player, 1);
  slay(one, npc);
  h.ticks(one, 12);
  h.tick(other);
  assert.match(h.shown(one).text, /^Stop! I will tell you/);
  assert.deepEqual([progress(other), h.shown(other)], [was, null]);
  one.leave();
  other.leave();
});
test("the last stop by the client's own clicks: Aubury's Teleport, the fight, and home with one hat", async () => {
  const f = W.hunt(7, { at: MINE_EXIT, destination: 4 });
  h.quest("rune_mysteries").setStage(f.player, h.quest("rune_mysteries").completionValue);
  f.player.getPacketSender().sendInterfaceRemoval(); // its scroll
  const aubury = h.spawn(f, 2886, [MINE_EXIT[0], MINE_EXIT[1] + 1, 0]);
  await packet(f, { type: "npc_option", index: aubury.getIndex(), clickType: 4 }); // as the recordings' players click him (B 1454, D 1740)
  h.ticks(f, 8);
  assert.deepEqual([varbit(f, CUTSCENE), !!f.player.getPrivateArea(), !!owned(f)], [1, true, true]);
  h.ticks(f, 118);
  const solus = owned(f, 4962);
  assert.ok(solus, "he fights");
  slay(f, solus, 40);
  assert.deepEqual([h.stage(f), pack(f).filter((item) => item.startsWith(`${HAT} `)), f.player.getPrivateArea() ?? null, f.player.getLocation().getX(), f.player.getLocation().getY()],
    [S.DEFEATED, [`${HAT} x1`], null, ...MINE_EXIT.slice(0, 2)]);
  assert.match(texts(f).at(-1), /^VERY well done/);
  f.leave();
});

const FINALE_TICKS = [10, 40, 60, 80, 86, 95, 120];
test("the finale: spells and tablets are refused, at any moment", async () => {
  for (const tick of FINALE_TICKS) for (const way of ["a teleport spell", "a teleport tablet"]) {
    const f = finale(tick);
    readyToTeleport(f);
    const was = trail(f);
    await AWAY[way](f);
    h.ticks(f, 8);
    assert.deepEqual([home(f), trail(f), !!owned(f)], [false, was, true], `${way} at ${tick}`);
    f.leave();
  }
});
test("the finale: a forced movement leaves out the lines meanwhile, and the scene goes on to the fight", async () => {
  const f = finale(9);
  force(f);
  h.ticks(f, 3);
  f.player.setForceMovement(null);
  h.ticks(f, 108);
  assert.deepEqual([varbit(f, CUTSCENE), !!owned(f, 4962), chat(f)], [0, true, -1]);
  f.leave();
});
test("the finale: a logout at any moment leaves the hunt where it was, and after Solus the hat and the stage are theirs", async () => {
  for (const tick of FINALE_TICKS) {
    const f = finale(tick), was = trail(f), items = quests(f);
    logout(f);
    assert.deepEqual([trail(f), quests(f), !!owned(f)], [was, items, false], `at ${tick}`);
    f.leave();
  }
  for (const wait of [0, 1, 5, 14, 18]) {
    const f = finale(120);
    kill(f, owned(f));
    h.ticks(f, wait);
    logout(f);
    assert.deepEqual([h.stage(f), pack(f).filter((item) => item.startsWith(`${HAT} `))], [S.DEFEATED, [`${HAT} x1`]], `${wait} after him`);
    f.leave();
  }
});
test("the finale: a window at any moment stays, and the scene goes on to the fight and, after it, home", async () => {
  for (const [kind, [open, stays]] of Object.entries(WINDOWS)) {
    for (const tick of FINALE_TICKS) {
      const f = finale(tick);
      open(f);
      h.ticks(f, 6);
      assert.ok(stays(f), `${kind} at ${tick}`);
      f.leave();
    }
    const f = finale(9);
    open(f);
    h.ticks(f, 111);
    assert.deepEqual([stays(f), varbit(f, CUTSCENE)], [true, 0], kind);
    kill(f, owned(f));
    h.ticks(f, 30);
    assert.deepEqual([stays(f), h.stage(f), f.player.getLocation().getX(), f.player.getLocation().getY()], [true, S.DEFEATED, ...MINE_EXIT.slice(0, 2)], kind);
    f.leave();
  }
});
test("the finale: two players at once each have their own mine", async () => {
  const one = finale(120), two = finale(20);
  const was = trail(two);
  assert.ok(owned(one) !== owned(two));
  kill(one, owned(one));
  h.ticks(one, 25);
  assert.deepEqual([h.stage(one), trail(two), !!owned(two)], [S.DEFEATED, was, true]);
  one.leave();
  two.leave();
});

test("the hat at the completion: gone or covered before he takes it, nothing is completed; and the scroll takes over no bank", async () => {
  const f = await begin(TALKS["Amik, the hat"]);
  await until(f, "Well hand it over then");
  f.player.getInventory().deleteNumber(HAT, 1);
  await h.continueLine(f);
  h.ticks(f, 4);
  assert.deepEqual([h.stage(f), f.player.getInterfaceId(), h.shown(f), chat(f)], [S.DEFEATED, -1, null, -1]);
  f.leave();
  for (const [kind, [open, stays]] of Object.entries(WINDOWS)) {
    const g = await begin(TALKS["Amik, the hat"]);
    await until(g, "Well hand it over then");
    const group = chat(g);
    open(g);
    await continueNow(g, group);
    h.ticks(g, 4);
    assert.deepEqual([stays(g), h.stage(g), pack(g).includes(`${HAT} x1`)], [true, S.DEFEATED, true], kind);
    g.leave();
  }
});
