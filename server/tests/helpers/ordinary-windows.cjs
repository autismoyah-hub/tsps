// Windows a player opens in ordinary play, by the bytes the real client sends, and the clicks that answer a chatbox under them.
const assert = require("node:assert/strict");
const { decodeClientPackets } = require("../../dist/net/protocol/ClientProtocol");

const hex = (bytes, value) => (value & (2 ** (8 * bytes) - 1)).toString(16).padStart(2 * bytes, "0");
const IF_OPS = [, 23, 25, 31, 63, 69, 11, 14, 19, 20, 84];
/** A click on a component: its op, and the slot and item it has, if any. */
const button = (group, child, op = 1, slot = -1, item = -1) => hex(1, IF_OPS[op]) + hex(2, group) + hex(2, child) + hex(2, slot) + hex(2, item);
/** The answer to a chatbox: Continue, or `option` (1 and up) of a menu. */
const resume = (group, child, option = -1) => `3e${hex(1, option >> 8)}${hex(1, option + 128)}${hex(2, group)}${hex(2, child)}`;
const CLOSE = "37";

/** What opens each, and the main interface it then is. */
const WINDOWS = {
  "All Settings": { open: (h) => allSettings(h), group: 134 },
  "equipment stats": { open: "5b01830001ffffffff01", group: 84 },
  "items kept on death": { open: "5b01830005ffffffff01", group: 4 },
  "the XP drops setup": { open: "1900a00006ffffffff", group: 137 },
};

function allSettings(h) {
  const uid = h.core.CacheDefinitions.getComponentId("settings_side:settings_open");
  return button(uid >>> 16, uid & 0xffff);
}

/** Opens one of `WINDOWS`, and closes it again if asked. */
async function openWindow(h, f, name, { close = false } = {}) {
  const { open, group } = WINDOWS[name];
  await send(h, f, typeof open === "function" ? open(h) : open);
  assert.equal(f.player.getInterfaceId(), group, `${name} is open`);
  if (close) await send(h, f, CLOSE);
}

async function send(h, f, bytes) {
  await f.connection.dispatch(decodeClientPackets(Buffer.from(bytes, "hex")));
  h.tick(f);
}
/** Continue, or an option of the menu that is up. */
function answer(h, f, option) {
  const group = f.player.getPacketSender().getChatboxGroupId();
  if (group < 0) return h.tick(f);
  return send(h, f, group === 219 ? resume(219, 1, option) : resume(group, [231, 217].includes(group) ? 5 : group === 229 ? 4 : 0));
}

/** An NPC that stays where it is put. */
function stand(h, f, id, at) {
  const npc = h.spawn(f, id, at);
  npc.getMovementQueue().setBlockMovement(true);
  return npc;
}

/** Clicks an NPC's option and waits for what it opens. */
async function choose(h, f, npc, option, limit = 15) {
  const clickType = npc.getCurrentDefinition(f.player).getActions().findIndex((action) => action?.toLowerCase() === option.toLowerCase()) + 1;
  assert.ok(clickType, `the NPC has ${option}`);
  await f.connection.dispatch([{ type: "npc_option", index: npc.getIndex(), clickType }]);
  h.tick(f);
  for (let i = 0; i < limit && !h.shown(f) && f.player.getInterfaceId() < 0; i++) h.tick(f);
}

/**
 * Plays `steps` with a window opened before step `at` ("open", or "closed" again at once), and holds the
 * player to `end`, where the same steps lead with no window.
 */
function playBeside(test, h, { name, at, windows = Object.keys(WINDOWS), how = ["open"], start, steps, end }) {
  for (const window of [null, ...windows]) for (const state of window ? how : ["open"]) {
    test(`${name}, ${window ? `${window} ${state === "open" ? "left open" : "opened and closed"}` : "no window"}`, async (t) => {
      const f = await start(t);
      for (const [i, step] of steps.entries()) {
        if (window && i === at) await openWindow(h, f, window, { close: state === "closed" });
        await step(f);
      }
      await end(f);
    });
  }
}

module.exports = { CLOSE, WINDOWS, answer, button, choose, openWindow, playBeside, resume, send, stand };
