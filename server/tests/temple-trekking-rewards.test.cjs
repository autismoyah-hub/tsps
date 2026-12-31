// Run after yarn build. Real inventory, skills and modal mounts, with the plugin's registered callbacks.
const assert = require("node:assert/strict");
const { before, test } = require("node:test");
const { boot, scenario } = require("./helpers/scenario.cjs");
const { CachePipeline } = require("../dist/game/cache/CachePipeline");
const { PluginManager } = require("../dist/plugins/PluginManager");
const { Player } = require("../dist/game/entity/impl/player/Player");
const { PlayerSession } = require("../dist/net/PlayerSession");
const Common = require("../plugins/minigames/templetrekking/Common.TempleTrekking");
const Rewards = require("../plugins/minigames/templetrekking/Rewards.TempleTrekking");

const MAIN = (161 << 16) | 16;
const hooks = {};
let core, token, tome;
before(async () => {
  await CachePipeline.initialize(require("node:path").resolve(__dirname, ".."));
  core = PluginManager.getCoreApi();
  const api = {
    core, emitCustomEvent() {},
    onItemAction(name, actions) { hooks[name] = actions; },
    onInterfaceActionClick(callback) { hooks.click = callback; },
    onCustomEvent(name, callback) { hooks[name] = callback; },
    getItemOnGroundManager() { return { registerLocation() { assert.fail("reward dropped"); } }; },
  };
  for (const name of ["onPlayerDeath", "onPlayerDisconnect", "onPlayerLogout", "onServerShutdown"]) {
    api[name] = callback => { hooks[name] = callback; };
  }
  Common.init(api);
  Rewards.attachRewards(api);
  token = Common.data.directions.temple.tokens[1];
  tome = Common.data.rewards.tomes.items.FISHING[0];
});

function setup(t, id = token) {
  const player = new Player(new PlayerSession({
    kind: "test", remoteAddress: "127.0.0.1", isOpen: () => true, send: () => true,
    close() {}, onData() {}, onError() {}, onClose() {},
  }));
  player.setRegistered(true);
  const inv = player.getInventory(), sender = player.getPacketSender();
  inv.adds(id, 1);
  const item = inv.getItems()[0];
  const event = { player, item, itemId: id, slot: 0 };
  const mount = () => sender.getSubInterfaceAt(MAIN);
  const click = (childId, extra) => hooks.click({
    player, groupId: 274, childId, buttonId: (274 << 16) | childId, opId: 1, clickedMount: mount(), ...extra,
  });
  const open = (slot = 5) => {
    hooks["Reward token"]["Look-at"](event);
    assert.equal(mount()?.groupId, 274);
    click(6, { slot });
  };
  const claim = extra => click(11, extra);
  const read = () => hooks["Fishing tome"].Read(event);
  const points = () => player.getAttribute(Common.TOKEN_POINTS_ATTRIBUTE)[token];
  player.setAttribute(Common.TOKEN_POINTS_ATTRIBUTE, { [token]: [8000, 325] });
  t.after(() => hooks["interface:closed"]({ player, interfaceId: 274 }));
  return { player, inv, sender, mount, item, open, claim, read, points };
}

for (const change of ["move", "replace", "remove then refill"]) {
  test(`claim refuses a token after ${change}`, t => {
    const { inv, item, open, claim, points } = setup(t);
    open();
    if (change === "move") {
      inv.setItem(1, item);
      inv.setItem(0, new core.Item(-1, 0));
    } else if (change === "replace") inv.setItem(0, item.clone());
    else {
      inv.deleteAtSlot(0);
      inv.adds(token, 1);
    }
    claim();
    assert.equal(inv.getAmount(token), 1);
    assert.deepEqual(points(), [8000, 325]);
    assert.equal(inv.getAmount(5321), 0);
  });
}

test("a capped seed stack keeps the token and its points until the full amount fits", t => {
  const { inv, open, claim, points } = setup(t);
  inv.adds(5321, 2147483647 - 19);
  open();
  claim();
  assert.equal(inv.getAmount(token), 1);
  assert.deepEqual(points(), [8000, 325]);
  inv.deleteAtSlot(1);
  claim();
  claim();
  assert.equal(inv.getAmount(5321), 2147483647);
  assert.deepEqual(points(), [325]);
});

for (const reward of [3, 4]) {
  test(`a full pack cannot spend one token slot twice for reward ${reward}`, t => {
    const { inv, open, claim, points } = setup(t);
    while (inv.getFreeSlots()) inv.adds(Common.data.items.knife, 1);
    open(reward);
    claim();
    assert.equal(inv.getAmount(token), 1);
    assert.deepEqual(points(), [8000, 325]);
    inv.deleteAtSlot(1);
    claim();
    assert.equal(inv.getAmount(token), 0);
    assert.deepEqual(points(), [325]);
    assert.equal(inv.getFreeSlots(), 0);
  });
}

test("a capped second ore stack blocks even the first stack", t => {
  const { inv, open, claim, points } = setup(t);
  inv.adds(core.ItemDefinition.forId(440).getNoteId(), 2147483647);
  open(4);
  claim();
  assert.equal(inv.getAmount(core.ItemDefinition.forId(453).getNoteId()), 0);
  assert.deepEqual(points(), [8000, 325]);
});

for (const [name, extra] of [
  ["occupied button slot", { slot: 7 }],
  ["dialogue continue", { opId: undefined }],
  ["contradictory widget group", { buttonId: (275 << 16) | 11 }],
  ["contradictory child", { buttonId: (274 << 16) | 6 }],
  ["queued without a mount", { clickedMount: null }],
]) {
  test(`${name} cannot claim a reward`, t => {
    const { inv, open, claim } = setup(t);
    open();
    claim(extra);
    assert.equal(inv.getAmount(token), 1);
    claim();
    assert.equal(inv.getAmount(5321), 20);
  });
}

test("Play redraws the selected reward and rejects the prior mount", t => {
  const { player, sender, mount, inv, open, claim } = setup(t);
  open();
  const old = mount();
  sender.forgetClosedSubInterfaces();
  player.getDialogueManager().refreshCurrent();
  hooks["gameframe:ready"]?.({ player });
  assert.notEqual(mount(), old);
  claim({ clickedMount: old });
  assert.equal(inv.getAmount(token), 1);
  claim();
  assert.equal(inv.getAmount(5321), 20);
});

for (const group of [274, 329]) {
  test(`a replacement window (group ${group}) survives a stale claim`, t => {
    const { sender, mount, inv, open, claim } = setup(t);
    open();
    sender.sendInterface(group);
    const replacement = mount();
    claim();
    assert.equal(inv.getAmount(token), 1);
    assert.equal(mount(), replacement);
  });
}

for (const hook of ["onPlayerDeath", "onPlayerDisconnect", "onPlayerLogout", "onServerShutdown"]) {
  test(`${hook} retires the choice and a fresh one still works`, t => {
    const { player, inv, open, claim, mount } = setup(t);
    open();
    hooks[hook]?.({ player });
    assert.equal(mount(), undefined);
    claim();
    assert.equal(inv.getAmount(token), 1);
    open();
    claim();
    assert.equal(inv.getAmount(5321), 20);
  });
}

for (const method of ["getTeleportSerial", "getTeleportStarts", "getForceMovementGeneration", "isLeavingWorld"]) {
  test(`${method} changing invalidates an open choice`, t => {
    const { player, inv, open, claim } = setup(t);
    open();
    t.mock.method(player, method, () => true);
    claim();
    assert.equal(inv.getAmount(token), 1);
  });
}

test("a stale Read cannot consume another copy of the same tome", t => {
  const { inv, item, read } = setup(t, tome);
  inv.setItem(0, item.clone());
  read();
  assert.equal(inv.getAmount(tome), 1);
});

test("the checked XP is the rolled award, with lock and cap checked before consumption", t => {
  const { player, inv, read } = setup(t, tome);
  const skills = player.getSkillManager(), skill = core.Skill.FISHING;
  t.mock.method(Common, "randomInt", () => 1650);
  const check = t.mock.method(skills, "canGainExperience");
  player.setAttribute(skills.constructor.XP_LOCKED_ATTRIBUTE, true);
  read();
  assert.equal(inv.getAmount(tome), 1);
  player.setAttribute(skills.constructor.XP_LOCKED_ATTRIBUTE, false);
  skills.setExperience(skill, 200000000);
  read();
  assert.equal(inv.getAmount(tome), 1);
  skills.setExperience(skill, 0);
  read();
  assert.deepEqual(check.mock.calls[2].arguments, [skill, 1650, true]);
  assert.equal(inv.getAmount(tome), 0);
  assert.ok(skills.getExperience(skill) > 0);
});

test("a tome replaced during XP preflight survives and gives no experience", t => {
  const { player, inv, item, read } = setup(t, tome);
  const skills = player.getSkillManager();
  t.mock.method(skills, "canGainExperience", () => { inv.setItem(0, item.clone()); return true; });
  const grant = t.mock.method(skills, "addExperience");
  read();
  assert.equal(inv.getAmount(tome), 1);
  assert.equal(grant.mock.callCount(), 0);
});

const Trek = require("../plugins/minigames/templetrekking/Trek.TempleTrekking");
const Followers = require("../plugins/minigames/templetrekking/Followers.TempleTrekking");

function trip(t, id, begin = false) {
  const state = setup(t, id);
  const { player, sender } = state;
  const listeners = new Map(), tasks = [];
  const listen = (name, callback) => {
    if (!listeners.has(name)) listeners.set(name, []);
    listeners.get(name).push(callback);
  };
  function emit(name, data = {}) {
    const event = { player, handled: false, ...data };
    for (const callback of listeners.get(name) ?? []) callback(event);
    return event;
  }
  const api = Common.api;
  const registration = new Proxy({
    onCustomEvent: listen, onNpcsInteraction() {}, onObjectInteraction() {},
  }, { get: (obj, name) => obj[name] ?? (callback => listen(name, callback)) });
  Trek.attachTrek(registration);
  Followers.attachFollowers(registration);
  t.mock.method(core.TaskManager, "submit", task => { task.setRunning(true); tasks.push(task); });
  if (!begin) t.mock.method(Trek.Trek.prototype, "begin", () => {});
  const follower = Common.data.followers[0];
  const start = () => Trek.start(player, follower);
  const chat = () => sender.getSubInterfaceAt((162 << 16) | 568);
  const advance = () => player.getDialogueManager().advance();
  t.after(() => {
    emit("onPlayerLogout");
    Trek.trekOf(player)?.finish();
    assert.equal(tasks.filter(task => task.isRunning()).length, 0);
  });
  return { ...state, emit, start, chat, advance, tasks, api, follower };
}

for (const type of ["dialogue_continue", "widget_action"]) {
  test(`${type} cannot advance a redrawn follower line or its replacement`, t => {
    const { player, sender, chat, emit, advance, follower } = trip(t);
    let completed = 0;
    Common.chat(player, [["npc", follower.id, "Wait."]], () => completed++);
    const old = chat();
    sender.forgetClosedSubInterfaces();
    player.getDialogueManager().refreshCurrent();
    emit("gameframe:ready");
    const packet = { type, groupId: 231, childId: 5, widgetId: (231 << 16) | 5 };
    assert.notEqual(chat(), old);
    assert.equal(emit("player:input", { packet, clickedMount: old }).handled, true);
    if (type === "widget_action") {
      assert.equal(emit("player:input", { packet: { ...packet, widgetId: 217 << 16 }, clickedMount: chat() }).handled, true);
    }
    const fresh = chat();
    assert.equal(emit("player:input", { packet, clickedMount: fresh }).handled, type === "widget_action");
    if (type === "dialogue_continue") advance();
    assert.equal(completed, 1);
    sender.sendChatboxInterface(231);
    const replacement = chat();
    assert.equal(emit("player:input", { packet, clickedMount: fresh }).handled, true);
    assert.equal(chat(), replacement);
    const native = { type, groupId: 219, widgetId: 219 << 16 };
    assert.equal(emit("player:input", { packet: native, clickedMount: fresh }).handled, false);
  });
}

test("a route requires the current map, a matching widget and a real button", t => {
  const { start, mount, emit } = trip(t);
  const trek = start();
  const choose = t.mock.method(trek, "chooseRoute", () => {});
  trek.showMap(0);
  const old = mount();
  emit("gameframe:ready");
  const select = extra => emit("onInterfaceActionClick", {
    groupId: 329, childId: 21, buttonId: (329 << 16) | 21, opId: 1, clickedMount: mount(), ...extra,
  });
  select({ clickedMount: old });
  select({ opId: undefined });
  select({ buttonId: (274 << 16) | 21 });
  assert.equal(choose.mock.callCount(), 0);
  select();
  assert.equal(choose.mock.callCount(), 1);
});

test("leaving the trek preserves a replacement main window", t => {
  const { start, sender, mount } = trip(t);
  const trek = start();
  trek.showMap(0);
  sender.sendInterface(274);
  const replacement = mount();
  t.mock.method(Common, "restoreTabs", () => {});
  t.mock.method(trek.player, "moveTo", () => {});
  trek.leave(trek.player.getLocation());
  assert.equal(mount(), replacement);
});

test("replacing the offered food during Supply leaves the new food alone", t => {
  const id = Number(Object.keys(Common.data.food.items).find(key => Number(key) > 0));
  const { inv, item, emit, advance, follower, player } = trip(t, id);
  emit("onItemOnNpc", { npcId: follower.id, target: { isRegistered: () => true }, slot: 0, itemId: id, item });
  inv.setItem(0, item.clone());
  advance();
  assert.equal(inv.getAmount(id), 1);
  assert.equal(player.getAttribute(Common.PACK_ATTRIBUTE) ?? null, null);
});

for (const interrupt of ["onServerShutdown", "onPlayerLogout", "onPlayerDeath", "replacement", "forced movement"]) {
  test(`arrival before the token: ${interrupt} clears the follower and its watch`, t => {
    const { start, player, sender, chat, emit, tasks, api } = trip(t);
    const trek = start();
    let live = true;
    const npc = { isRegistered: () => live, getId: () => trek.follower.id, getIndex: () => 1 };
    api.spawnNpc = () => npc;
    api.removeNpc = removed => { assert.equal(removed, npc); live = false; };
    t.mock.method(player, "moveTo", () => {});
    t.mock.method(Common, "restoreTabs", () => {});
    t.mock.method(trek, "schedule", (_ticks, run) => run());
    trek.route = 1;
    trek.arrive();
    assert.equal(chat().groupId, 231);
    if (interrupt === "replacement" || interrupt === "forced movement") {
      if (interrupt === "replacement") sender.sendChatboxInterface(217);
      else t.mock.method(player, "getForceMovement", () => ({}));
      for (const task of tasks) task.tick();
      if (interrupt === "replacement") assert.equal(chat()?.groupId, 217);
    } else emit(interrupt);
    assert.equal(live, false);
    assert.equal(Trek.trekOf(player), null);
    assert.equal(player.getInventory().getAmount(token), 1);
    assert.equal(tasks.some(task => task.isRunning()), false);
  });
}


test("shutdown returns an instanced trek once, even if the server continues", t => {
  const { player, start, emit, mount } = trip(t);
  const trek = start();
  trek.showMap(0);
  let destroyed = 0;
  trek.area = { isDestroyed: () => false, destroy: () => destroyed++ };
  t.mock.method(player, "getPrivateArea", () => trek.area);
  const move = t.mock.method(player, "moveTo", () => {});
  t.mock.method(Common, "restoreTabs", () => {});
  emit("onServerShutdown");
  emit("onServerShutdown");
  assert.equal(destroyed, 1);
  assert.equal(move.mock.callCount(), 1);
  assert.equal(mount(), undefined);
  assert.equal(Trek.trekOf(player), null);
  assert.ok(start());
});

test("closing an old fade leaves a newer overlay in the same slot", t => {
  const { player, sender } = trip(t);
  const fade = Common.fade(player, true);
  const target = (161 << 16) | 1;
  const replacement = sender.mountSubInterface(target, 174, 1);
  Common.closeFade(player, fade);
  assert.equal(sender.getSubInterfaceAt(target), replacement);
});

test("a replacement dialogue during reward selection survives a late claim", t => {
  const { player, sender, inv, open, claim } = setup(t);
  open();
  const owner = {};
  sender.withChatboxOwner(owner, () => sender.sendChatboxInterface(231));
  claim();
  assert.equal(sender.getChatboxOwner(), owner);
  assert.equal(inv.getAmount(token), 1);
  assert.equal(player.getInterfaceId(), -1);
});

test("a window opened before the thanks survives, and the thanks still come", t => {
  const { start, player, sender, mount, chat, api } = trip(t);
  const trek = start();
  const hub = {};
  let area = hub;
  t.mock.method(player, "getPrivateArea", () => area);
  t.mock.method(player, "moveTo", () => {});
  const restore = t.mock.method(Common, "restoreTabs", () => {});
  const npc = { isRegistered: () => true, getId: () => trek.follower.id, getIndex: () => 1 };
  api.spawnNpc = () => npc;
  const removed = api.removeNpc = t.mock.fn();
  let next;
  t.mock.method(trek, "schedule", (_ticks, run) => { next = run; });
  trek.showMap(0);
  trek.arrive();
  area = null;
  sender.sendInterface(274);
  const replacement = mount();
  next();
  assert.equal(restore.mock.callCount(), 1);
  assert.equal(mount(), replacement);
  assert.equal(chat()?.groupId, 231);
  assert.equal(removed.mock.callCount(), 0);
  assert.equal(Trek.trekOf(player), trek);
});

const { ClientConnection } = require("../dist/net/NetworkBuilder");
const { decodeClientPackets } = require("../dist/net/protocol/ClientProtocol");
const Obstacle = require("../plugins/skills/agility/ObstacleRunner.Agility");

function connection(t, id) {
  const state = trip(t, id);
  const { player, emit } = state;
  const client = new ClientConnection(player.getSession().getChannel());
  client.player = player;
  // Keep registration local to this test. Use the actual packet queue and core fallback.
  t.mock.method(PluginManager, "hasCustomEventListeners", name => name === "player:input");
  t.mock.method(PluginManager, "emitCustomEvent", (name, event) => {
    if (name === "player:input") event.handled = emit(name, event).handled;
  });
  return { ...state, client };
}

function reply(groupId, type = "dialogue_continue", childId = 5, packed = childId) {
  const widgetId = (groupId << 16) | packed;
  return type === "dialogue_continue" ? { type, widgetId, childIndex: -1 }
    : { type, widgetId, groupId, childId, buttonNum: 1, slot: -1 };
}

function play({ player, sender, emit }) {
  sender.forgetClosedSubInterfaces();
  player.getDialogueManager().refreshCurrent();
  emit("gameframe:ready");
  hooks["gameframe:ready"]?.({ player });
}

for (const group of [217, 231]) {
  const line = id => group === 217 ? ["player", "Wait."] : ["npc", id, "Wait."];
  for (const type of ["dialogue_continue", "widget_action"]) {
    for (const delay of [0, 1]) {
      for (const source of ["plain", "advanced", "Play"]) {
        test("queued " + group + " " + type + " after " + source + " leaves replacement intact at tick " + delay, async t => {
          const state = connection(t);
          const { player, sender, chat, follower, client, tasks } = state;
          const manager = player.getDialogueManager();
          if (source === "advanced") {
            Common.chat(player, [["player", "First."], line(follower.id)], () => assert.fail("old action"));
            await client.dispatch([reply(217)]);
            client.processTurnPackets();
          } else Common.chat(player, [line(follower.id)]);
          if (source === "Play") play(state);
          assert.equal(chat()?.groupId, group);
          await client.dispatch([reply(group, type)]);
          sender.sendInterfaceRemoval();
          let calls = 0;
          const next = group === 217 ? new core.PlayerDialogue(0, "Next.") : new core.NpcDialogue(0, follower.id, "Next.");
          manager.startDialogues(new core.DialogueChainBuilder().add(next)
            .add(new core.ActionDialogue(1, { execute: () => calls++ })));
          const replacement = chat();
          for (let i = 0; i < delay; i++) for (const task of tasks) if (task.isRunning()) task.tick();
          client.processTurnPackets();
          assert.equal(calls, 0);
          assert.equal(chat(), replacement);
          await client.dispatch([reply(group)]);
          client.processTurnPackets();
          assert.equal(calls, 1);
        });
      }
    }
  }

  for (const child of [5, 6]) {
    test("split child " + child + " conflicts with packed child on " + group, async t => {
      const { player, client, follower, chat } = connection(t);
      let calls = 0;
      Common.chat(player, [line(follower.id)], () => calls++);
      const mount = chat();
      await client.dispatch([reply(group, "widget_action", child, 11 - child)]);
      client.processTurnPackets();
      assert.equal(chat(), mount);
      assert.equal(calls, 0);
      await client.dispatch([reply(group)]);
      client.processTurnPackets();
      assert.equal(calls, 1);
    });
  }
}

async function dispatch(client, packet) {
  await client.dispatch([packet]);
  client.processTurnPackets();
}

for (const group of [217, 231]) {
  const widget = reply(group, "widget_action");
  const { slot, ...noSlot } = widget;
  const { widgetId, ...split } = widget;
  for (const [name, invalid, valid] of [
    ["wrong Continue child", reply(group, "dialogue_continue", 6), reply(group)],
    ["occupied Continue index", { ...reply(group), childIndex: 7 }, { ...reply(group), childIndex: 65535 }],
    ["wrong widget child", reply(group, "widget_action", 6), widget],
    ["occupied widget slot", { ...widget, slot: 7 }, { ...widget, slot: 65535 }],
    ["wrong operation", { ...widget, buttonNum: 2 }, noSlot],
    ["conflicting widget group", { ...widget, widgetId: ((group === 217 ? 231 : 217) << 16) | 5 }, split],
  ]) {
    test(group + " rejects " + name + " then resumes once", async t => {
      const { player, client, chat, emit, item, inv, follower } = connection(t, 329);
      let calls = 0;
      if (group === 217) Common.chat(player, [["player", "Wait."]], () => calls++);
      else emit("onItemOnNpc", { npcId: follower.id, target: { isRegistered: () => true }, slot: 0, itemId: 329, item });
      const mount = chat();
      assert.equal(mount?.groupId, group);
      await dispatch(client, invalid);
      assert.equal(chat(), mount);
      assert.equal(calls, 0);
      assert.equal(inv.getAmount(329), 1);
      await dispatch(client, valid);
      if (group === 217) assert.equal(calls, 1);
      else {
        assert.equal(inv.getAmount(329), 0);
        assert.deepEqual(player.getAttribute(Common.PACK_ATTRIBUTE), [{ id: 329, amount: 1 }]);
      }
    });
  }
}

test("a route button rejects an occupied slot and accepts an unused slot", t => {
  const { start, mount, emit } = trip(t);
  const trek = start();
  trek.showMap(0);
  t.mock.method(trek, "walk", () => {});
  const select = slot => emit("onInterfaceActionClick", {
    groupId: 329, childId: 21, buttonId: (329 << 16) | 21, opId: 1, clickedMount: mount(), slot,
  });
  select(7);
  assert.equal(trek.route, null);
  select(65535);
  assert.equal(trek.route, 1);
});

for (const action of ["claim", "append"]) {
  test(action + " validates saved queues before changing inventory", t => {
    const { player, inv, open, claim, start } = trip(t);
    const key = Common.TOKEN_POINTS_ATTRIBUTE;
    for (const value of [["bad"], [-1], 8000, { 0: 8000 }, null, [8000, "bad"], [325.5], [8001], [false]]) {
      const saved = { [token]: value };
      const before = structuredClone(saved);
      player.setAttribute(key, saved);
      if (action === "claim") {
        open();
        claim();
      } else {
        const trek = start();
        trek.route = 1;
        trek.reward();
      }
      assert.deepEqual(player.getAttribute(key), before);
      assert.equal(inv.getAmount(token), 1);
      assert.equal(inv.getAmount(5321), 0);
    }
    player.setAttribute(key, { [token]: ["8000"] });
    if (action === "append") {
      const trek = start();
      trek.route = 1;
      trek.reward();
      assert.deepEqual(player.getAttribute(key)[token], ["8000", 325]);
      assert.equal(inv.getAmount(token), 2);
    } else {
      open();
      claim();
      assert.equal(inv.getAmount(5321), 20);
      const fallback = setup(t);
      fallback.player.setAttribute(key, {});
      fallback.open();
      fallback.claim();
      assert.equal(fallback.inv.getAmount(5321), 10);
    }
  });
}

for (const action of ["Supply", "Claim", "Route", 217, 231]) {
  test(action + " refuses a movement interruption across Play", t => {
    const state = trip(t, action === "Supply" ? 329 : token);
    const { player, item, inv, open, claim, start, sender, mount, follower, emit, advance } = state;
    let trek, calls = 0;
    if (action === "Supply") {
      emit("onItemOnNpc", { npcId: follower.id, target: { isRegistered: () => true }, slot: 0, itemId: 329, item });
    } else if (action === "Claim") open();
    else if (action === "Route") {
      trek = start();
      trek.showMap(0);
      t.mock.method(trek, "walk", () => {});
    } else Common.chat(player, [action === 217 ? ["player", "Wait."] : ["npc", follower.id, "Wait."]], () => calls++);
    Obstacle.init({ core, getTaskManager: () => core.TaskManager });
    Obstacle.run({ player }, [{ wait: 3 }]).finish(false);
    play(state);
    if (action === "Claim") {
      claim();
      assert.equal(inv.getAmount(token), 1);
    } else if (trek) {
      emit("onInterfaceActionClick", { groupId: 329, childId: 21, buttonId: (329 << 16) | 21, opId: 1, clickedMount: mount() });
      assert.equal(trek.route, null);
    } else {
      advance();
      assert.equal(calls, 0);
      if (action === "Supply") assert.equal(inv.getAmount(329), 1);
    }
  });
}

function departure(t) {
  const state = trip(t, token, true);
  const { tasks, start } = state;
  const trek = start();
  t.mock.method(trek, "enterHub", () => {});
  t.mock.method(Common, "restoreTabs", () => {});
  const tick = () => { for (const task of [...tasks]) if (task.isRunning()) task.tick(); };
  return { ...state, trek, tick };
}

for (const stage of ["departure", "question", "return", "escape"]) {
  test("a second busy 1 survives " + stage, t => {
    const { player, sender, advance, trek, tick, mount } = departure(t);
    if (stage !== "departure") {
      tick();
      tick();
      tick();
    }
    if (stage === "escape") {
      advance();
      trek.route = trek.trip = 1;
      trek.escape();
      tick();
      tick();
      tick();
    }
    sender.sendVarbit(12393, 1);
    const writes = sender.getBusyWrites();
    if (stage === "question") advance();
    else if (stage === "return") trek.returnHome();
    else {
      tick();
      tick();
      tick();
    }
    assert.equal(sender.getBusyWrites(), writes);
    assert.equal(sender.getVarbit(12393), 1);
    // A busy write alone ends nothing: every window that opens or closes makes one.
    assert.equal(mount()?.groupId, stage === "question" ? 329 : undefined);
    assert.equal(Trek.trekOf(player), ["departure", "question"].includes(stage) ? trek : null);
  });
}

for (const phase of ["question", "room"]) {
  test("new chat and overlay survive delayed " + phase, t => {
    const { trek, tick, sender, chat, player } = departure(t);
    tick();
    tick();
    if (phase === "room") {
      trek.interrupt();
      trek.route = 1;
      Trek.registerEvent("ghasts", { room: () => Common.data.rooms.swamp[0], start() {} });
      t.mock.method(trek, "move", () => {});
      t.mock.method(trek, "spawnFollower", () => {});
      trek.enterRoom("ghasts");
    }
    const uid = (161 << 16) | 1;
    const overlay = sender.mountSubInterface(uid, 174, 1);
    sender.sendChatboxInterface(229);
    const replacement = chat();
    tick();
    assert.equal(sender.getSubInterfaceAt(uid), overlay);
    assert.equal(chat(), replacement);
    assert.equal(Trek.trekOf(player), null);
  });
}

// Load the real world after the local fixtures so the registered room handlers run.
async function realWorld(t) {
  const { World } = await boot();
  require("./helpers/seeded-fights.cjs").loadNpcDefinitions();
  const { player } = await scenario(t, { at: [3478, 3237, 0], seed: 3 });
  player.setPlayerBot(false);
  const sender = player.getPacketSender();
  const client = new ClientConnection({
    kind: "test", remoteAddress: "127.0.0.1", isOpen: () => true, send: () => true,
    close() {}, onData() {}, onError() {}, onClose() {},
  });
  client.player = player;
  const frame = async hex => {
    await client.dispatch(decodeClientPackets(Buffer.from(hex, "hex")));
    client.processTurnPackets();
  };
  const chat = () => sender.getSubInterfaceAt((162 << 16) | 568)?.groupId;
  return { World, player, sender, client, frame, chat };
}

for (const phase of ["question", "room"]) {
  for (const replacement of ["main", "overlay", "chat"]) {
    test(replacement + " alone interrupts the delayed " + phase, async t => {
      const { World, player, sender, client } = await realWorld(t);
      const trek = Trek.start(player, Common.data.followers[0]);
      World.process();
      World.process();
      assert.equal(player.getPrivateArea(), trek.area);
      assert.ok(trek.area);
      if (phase === "room") {
        World.process();
        await dispatch(client, reply(231));
        assert.equal(player.getInterfaceId(), 329);
        trek.chooseRoute(1);
        trek.enterRoom("ghasts");
      }
      const room = trek.room;
      const overlay = (161 << 16) | 1;
      if (replacement === "main") sender.sendInterface(12);
      if (replacement === "overlay") sender.mountSubInterface(overlay, 174, 1);
      if (replacement === "chat") sender.sendChatboxInterface(229);
      const uid = replacement === "main" ? MAIN : replacement === "chat" ? (162 << 16) | 568 : overlay;
      const mount = sender.getSubInterfaceAt(uid);
      assert.ok(mount);
      World.process();
      function check() {
        assert.ok(Trek.trekOf(player) === null);
        assert.ok(!room?.started);
        assert.equal(sender.getSubInterfaceAt(uid), mount);
        assert.equal(sender.getChatboxGroupId(), replacement === "chat" ? 229 : -1);
        assert.equal(player.getInterfaceId(), replacement === "main" ? 12 : -1);
        assert.equal(sender.getSubInterfaceAt(MAIN)?.groupId ?? -1, player.getInterfaceId());
      }
      check();
      await dispatch(client, reply(231));
      check();
    });
  }
}

const CLOSE = "37";
/** IF_BUTTONX on Worn Equipment's stats button and on the settings tab's All Settings. */
const WINDOWS = { "equipment stats": [84, "5b01830001ffffffff01"], "All Settings": [134, "5b00740020ffffffff01"] };

/** A watched trek on route 1: ghasts evaded, 1234 points, nothing else met. `act` runs once at `stage`. */
async function wholeTrek(world, stage, act) {
  const { World, player, client, chat } = world;
  const trek = Trek.start(player, Common.data.followers[0]);
  let acted = false;
  const at = async name => {
    if (acted || name !== stage) return;
    acted = true;
    await act(trek);
  };
  for (let n = 0; n < 90 && !trek.ended; n++) {
    World.process();
    if (trek.room && !trek.room.started) await at("room entry");
    else if (trek.room) {
      trek.noEvents = true;
      trek.evade();
      World.process();
      await at("evade fade");
    } else if (trek.area && !trek.route && chat() === 231) {
      await at("route question");
      await dispatch(client, reply(231));
    } else if (trek.area && !trek.route && player.getInterfaceId() === 329) {
      await dispatch(client, reply(329, "widget_action", 21));
      trek.forcedEvent = "ghasts";
      trek.points = 1234;
    } else if (trek.area && !trek.route) await at("hub");
    else if (trek.area && trek.trip === 1) await at("walk");
    else if (!trek.area && trek.trip === 11 && chat() === 231) {
      await at("thanks");
      await dispatch(client, reply(231));
    } else if (!trek.area && trek.trip === 11) await at("arrival");
  }
  assert.equal(acted, true);
  return trek;
}

for (const [name, [group, open]] of Object.entries(WINDOWS)) {
  for (const [stage, closed] of [
    ["hub", false], ["hub", true], ["route question", false], ["walk", false], ["walk", true],
    ["room entry", false], ["room entry", true], ["evade fade", false], ["evade fade", true], ["arrival", false], ["thanks", false],
  ]) {
    test(`${name} ${closed ? "opened and closed" : "left open"} at the ${stage} keeps the trek and its points`, async t => {
      const world = await realWorld(t);
      const { player, sender, frame } = world;
      await wholeTrek(world, stage, async () => {
        await frame(open);
        assert.equal(player.getInterfaceId(), group);
        if (closed) await frame(CLOSE);
      });
      assert.deepEqual(player.getAttribute(Common.TOKEN_POINTS_ATTRIBUTE), { [token]: [1234] });
      assert.equal(player.getInventory().getAmount(token), 1);
      if (player.getInterfaceId() === -1) assert.equal(sender.getVarbit(12393), 0);
    });
  }

  for (const line of [217, 231]) {
    test(`${name} over line ${line} leaves its Continue working`, async t => {
      const { player, client, frame, chat } = await realWorld(t);
      let calls = 0;
      Common.chat(player, [line === 217 ? ["player", "Wait."] : ["npc", Common.data.followers[0].id, "Wait."]], () => calls++);
      await frame(open);
      assert.equal(player.getInterfaceId(), group);
      assert.equal(chat(), line);
      await dispatch(client, reply(line));
      assert.equal(calls, 1);
    });
  }
}

for (const how of ["Escape", "a walk click"]) {
  test(`closing the map with ${how} as an event starts still enters the room`, async t => {
    const world = await realWorld(t);
    const { World, player, frame } = world;
    await wholeTrek(world, "room entry", async trek => {
      assert.equal(player.getInterfaceId(), 329);
      if (how === "Escape") await frame(CLOSE);
      else await dispatch(world.client, { type: "move", worldX: player.getLocation().getX() + 1, worldY: player.getLocation().getY(), modifierFlags: 0 });
      assert.equal(player.getInterfaceId(), -1);
      World.process();
      assert.equal(trek.ended, false);
      assert.equal(trek.room?.started, true);
    });
    assert.deepEqual(player.getAttribute(Common.TOKEN_POINTS_ATTRIBUTE), { [token]: [1234] });
  });
}

/** The production dialogue_continue tool, acting on `player` through the packet queue. */
function continueTool({ player, client }) {
  const { createContext } = require("../plugins/agent/mcp/Context.AgentMcp");
  const ctx = createContext(core, { registerTool() {} });
  // Track before a line opens: the SDK reads the chatbox from what the client was sent.
  require("../plugins/player-sdk/client/mirror/ClientView.PlayerSdk").track(player, core.World);
  const sent = [], pending = [], tools = {};
  Object.assign(ctx, {
    find: () => player,
    send: (_player, message) => { sent.push(message); pending.push(dispatch(client, message)); },
    sleepTicks: () => Promise.all(pending),
    tool: (name, _description, _schema, handler) => { tools[name] = handler; },
  });
  require("../plugins/agent/mcp/Dialogue.AgentMcp")(ctx);
  return { sent, next: () => tools.dialogue_continue({ player: player.getUsername() }) };
}

test("the agent's dialogue_continue answers follower lines and the route question", async t => {
  const world = await realWorld(t);
  const { World, player } = world;
  const { next } = continueTool(world);
  for (const line of [["player", "Wait."], ["npc", Common.data.followers[0].id, "Wait."]]) {
    let calls = 0;
    Common.chat(player, [line], () => calls++);
    await next();
    assert.equal(calls, 1, line[0]);
  }
  Trek.start(player, Common.data.followers[0]);
  for (let i = 0; i < 3; i++) World.process();
  assert.equal(world.chat(), 231);
  await next();
  assert.equal(player.getInterfaceId(), 329);
});

test("the SDK and the agent name the Continue component the client shows", async t => {
  const world = await realWorld(t);
  const { player } = world;
  const { sent, next } = continueTool(world);
  const Messages = require("../plugins/player-sdk/client/write/Messages.PlayerSdk");
  const open = {
    217: () => Common.chat(player, [["player", "Wait."]]),
    231: () => Common.chat(player, [["npc", Common.data.followers[0].id, "Wait."]]),
    229: () => Common.statement(player, "Wait."),
    193: () => Common.itemStatement(player, token, "Wait."),
  };
  for (const [group, child] of [[217, 5], [231, 5], [229, 4], [193, 0]]) {
    open[group]();
    assert.equal(world.chat(), group);
    const expected = { type: "dialogue_continue", widgetId: (group << 16) | child, childIndex: -1 };
    assert.deepEqual(Messages.continueDialogue(player), expected);
    await next();
    assert.deepEqual(sent.pop(), expected);
    assert.equal(world.chat(), undefined);
  }
});
