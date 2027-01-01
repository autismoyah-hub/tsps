// Run after `yarn build`: node --test tests/nex-private-overlay.test.cjs
// A private chamber of Nex, entered by its own menu: on the way out the essence counters go, and another feature's fade stays.
const { before, after, test } = require("node:test");
const assert = require("node:assert/strict");
const h = require("./quest-capture-harness.cjs");
const Instance = require("../plugins/bosses/nex/Instance.Nex");
const Nex = require("../plugins/bosses/nex/Common.Nex");

const SLOT = (161 << 16) | 1, FADE = 174, ESSENCE = 406, DARKNESS = 96, AWAY = [3213, 3424, 0], CAVE = [3168, 9572, 0];
let core;
before(async () => {
  await h.setup([AWAY, CAVE, [2900, 5203], [2910, 5203]], { definitions: true });
  core = h.core;
});
after(h.teardown);

const go = (ticks) => { for (let i = 0; i < ticks; i++) core.World.process(); };
const mounted = (f) => f.player.getPacketSender().getSubInterfaceAt(SLOT);

async function inside(t) {
  const f = h.actor(t, { at: AWAY }), { player } = f, emit = h.PM.emitCustomEvent.bind(h.PM);
  t.mock.method(Nex.api, "emitCustomEvent", (name, e) => {
    if (name === "combat-achievements:tier") e.unlocked = true;
    else if (name !== "nex:barrier") emit(name, e); // Ashuelot has been spoken to
  });
  player.getSession().setTurnPacketProcessor(() => f.connection.processTurnPackets(), () => f.connection.hasTurnInput());
  go(2);
  player.moveTo(new core.Location(2900, 5203, 0));
  go(3);
  player.getInventory().add(new core.Item(core.ItemIdentifiers.COINS, 150_000));
  player.setAttribute(Nex.SKIP_WARNING_ATTRIBUTE, true);
  Instance.passPrivate({ player });
  await f.connection.dispatch([{ type: "dialogue_continue", widgetId: h.MultiChatboxPrompt.OPTIONS_WIDGET_ID, childIndex: 1 }]);
  go(4);
  assert.equal(player.getArea()?.getName(), "Nex (private)");
  assert.equal(mounted(f)?.groupId, ESSENCE);
  return f;
}

for (const [where, to, after] of [["Varrock", AWAY, undefined], ["a dark cave", CAVE, DARKNESS]]) {
  test(`moved out to ${where}: the counters go`, async (t) => {
    const f = await inside(t);
    f.player.moveTo(new core.Location(...to));
    go(6);
    assert.equal(mounted(f)?.groupId, after);
  });
}

test("moved out under another feature's fade: the fade stays", async (t) => {
  const f = await inside(t), fade = f.player.getPacketSender().mountSubInterface(SLOT, FADE, 1);
  f.player.moveTo(new core.Location(...AWAY));
  go(4);
  assert.ok(mounted(f) === fade);
});
