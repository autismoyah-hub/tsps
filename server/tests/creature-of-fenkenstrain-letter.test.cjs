// Run after `yarn build`: node --test tests/creature-of-fenkenstrain-letter.test.cjs
//
// Reading the clock's letter, against rsprox.net 369 tick 3801 (revision 231, a normal world): "You read the letter." in the
// chat and letterscroll (70), its title in child 2 and its lines from child 3. The recorded lines are checked by number.
const { before, after, test } = require("node:test");
const { encodeWidgetSetText } = require("../dist/net/protocol/ClientProtocol");
const { h, assert, STAGE, setup, enter, send, said, itemId } = require("./creature-of-fenkenstrain-harness.cjs");

const LETTER_SCROLL = 70, TITLE = 2, FIRST = 3, LAST = 102, TITLE_WORDS = "Rologarric, ";
/** Line number -> what the recording's line holds. */
const RECORDED = { 11: "letting Him rule in my stead.", 16: "and that soon our", 18: "vampyres", 25: "to send another 'gift'.", 29: "vampyre's",
  37: "my people to them, in exchange for ... this castle.", 42: "Your brother,", 43: "", 44: "Rologarth,", 45: "", 46: "15th Lord of the North Coast" };

before(setup);
after(h.teardown);

const read = (f) => {
  const slot = f.player.getInventory().getSlotForItemId(itemId("LETTER"));
  return send(f, { type: "inventory_action", slot, itemId: itemId("LETTER"), widgetId: 149 << 16, option: "Read" });
};
const strings = (f) => new Map(f.calls.filter(({ name, args }) => name === "sendString" && args[1] >>> 16 === LETTER_SCROLL).map(({ args }) => [args[1] & 0xffff, args[0]]));

test("the chat line, the letter scroll, its title and live's words on the recorded lines", async (t) => {
  const f = enter(t, { stage: STAGE.PARTS, items: ["LETTER"] });
  await read(f);
  assert.equal(said(f).filter((text) => text === "You read the letter.").length, 1);
  assert.equal(f.player.getInterfaceId(), LETTER_SCROLL);
  const lines = strings(f);
  assert.equal(lines.get(TITLE), TITLE_WORDS);
  for (const [line, words] of Object.entries(RECORDED)) {
    const text = lines.get(Number(line) + FIRST - 1);
    if (words === "") assert.equal(text, "", `line ${line}`);
    else assert.ok(text.includes(words), `line ${line}: ${text}`);
  }
  assert.ok(lines.get(25 + FIRST - 1).includes("vampyres"));
  const whole = [...lines.values()].join(" ");
  assert.doesNotMatch(whole, /vampire|letting him/);
  assert.deepEqual([...lines].filter(([child, text]) => child >= FIRST + 46 && text !== ""), [], "nothing after the signature");
  assert.equal(lines.size, LAST - TITLE + 1);
  assert.ok(f.packets.some(({ packet }) => packet.equals(Buffer.from(encodeWidgetSetText((LETTER_SCROLL << 16) | TITLE, TITLE_WORDS)))), "sent to the client");
});

test("it closes, opens again whole, and gives way to a walk or a teleport", async (t) => {
  const f = enter(t, { stage: STAGE.COMPLETE, items: ["LETTER"] });
  await read(f);
  await send(f, { type: "interface_close" });
  assert.notEqual(f.player.getInterfaceId(), LETTER_SCROLL);
  f.calls.length = 0;
  await read(f);
  assert.equal(f.player.getInterfaceId(), LETTER_SCROLL);
  assert.equal(strings(f).get(FIRST + 45), "15th Lord of the North Coast");
  const at = f.player.getLocation();
  await send(f, { type: "move", worldX: at.getX() + 1, worldY: at.getY(), modifierFlags: 0 });
  assert.notEqual(f.player.getInterfaceId(), LETTER_SCROLL);
  await read(f);
  h.core.TeleportHandler.teleport(f.player, new h.core.Location(3488, 3480, 0), h.core.TeleportType.TELE_TAB, false);
  h.ticks(f, 6);
  assert.notEqual(f.player.getInterfaceId(), LETTER_SCROLL);
  assert.equal(f.player.getPacketSender().getVarbit(12393), 0);
});
