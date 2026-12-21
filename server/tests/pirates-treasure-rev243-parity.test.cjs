// Run after `yarn build`: node --test tests/pirates-treasure-rev243-parity.test.cjs
// Pirate's Treasure against rsprox f1b34443 and 1bf7a1b8 (rev 243): the start message and the completion scroll,
// through Redbeard Frank's real talk with every plugin loaded.
const assert = require("node:assert/strict");
const path = require("node:path");
const { after, before, test } = require("node:test");
const { Server } = require("../dist/Server");
Server.installProductionPathResolver();
const ROOT = path.resolve(__dirname, "..");
const FRANK = 3643;
const CASKET = 7956;
const SCROLL_MODEL = (153 << 16) | 5;
let PluginManager, core, Player, NPC, MultiChatboxPrompt, quest;

before(async () => {
  await require("../dist/game/cache/CachePipeline").CachePipeline.initialize(ROOT);
  ({ PluginManager } = require("../dist/plugins/PluginManager"));
  PluginManager.loadPluginSwitches = () => ({ switches: new Map() });
  const quiet = [console.log, console.info, console.debug, console.warn];
  console.log = console.info = console.debug = console.warn = () => {};
  try {
    PluginManager.loadFromDirectory(path.join(ROOT, "plugins"));
    core = PluginManager.getCoreApi();
    core.RegionManager.init();
  } finally {
    [console.log, console.info, console.debug, console.warn] = quiet;
  }
  ({ Player } = require("../dist/game/entity/impl/player/Player"));
  ({ NPC } = require("../dist/game/entity/impl/npc/NPC"));
  ({ MultiChatboxPrompt } = require("../dist/game/model/menu/MultiChatboxPrompt"));
  quest = require("../plugins/quests/QuestRuntime").getRegisteredQuests().find((entry) => entry.key === "pirates_treasure");
});
// Plugin startup leaves world timers running; end the process once the tests are done.
after(() => setImmediate(() => process.exit()));

/** A real player whose packets land, in order, in `sent`. */
function player() {
  const p = new Player(null), sent = [];
  p.setUsername("pirate");
  p.setLocation(new core.Location(3053, 3251, 0));
  const sender = new Proxy({}, { get: (_, key) => (...args) => {
    sent.push([key, ...args]);
    if (key === "getVarbit" || key === "getVarp") return 0;
    if (key === "getChatboxGroupId") return -1;
    return sender;
  } });
  p.getPacketSender = () => sender;
  p.sendMessage = (text) => sent.push(["message", text]);
  p.isRegistered = () => true;
  return { p, sent };
}
const showing = (p) => String(p.getDialogueManager().getCurrent()?.getText?.() ?? "");
const choose = (p, slot) => assert.ok(MultiChatboxPrompt.handleInterfaceActionClick(
  { player: p, buttonId: MultiChatboxPrompt.OPTIONS_WIDGET_ID, slot }));

test("Yes. to Redbeard Frank starts the quest with its chat message, before the player's line (f1b34443 t354, 1bf7a1b8 t3286)", () => {
  const { p, sent } = player();
  const frank = new NPC(FRANK, new core.Location(3053, 3252, 0));
  assert.ok(PluginManager.emitNpcInteraction({ player: p, npc: frank, npcId: FRANK, npcIndex: 1, clickType: 1,
    location: { x: 3053, y: 3252, z: 0 }, handled: false }));
  const continueToMenu = () => { while (p.getDialogueManager().isActive()) p.getDialogueManager().advance(); };
  const started = () => sent.filter(([key, text]) => key === "message" && /started a new quest/.test(text));
  continueToMenu();
  choose(p, 1); // I'm in search of treasure.
  continueToMenu();
  assert.equal(quest.getStage(p), 0);
  assert.deepEqual(started(), []);
  sent.length = 0;
  choose(p, 1); // Start the Pirate's Treasure quest? Yes.
  assert.equal(quest.getStage(p), 1);
  assert.equal(started().length, 1);
  assert.match(started()[0][1].replace(/<[^>]*>/g, ""), /^You've started a new quest: Pirate's Treasure$/);
  const at = (find) => sent.findIndex(find);
  assert.ok(at(([key, id, value]) => key === "sendConfig" && id === 71 && value === 1) < at((entry) => entry === started()[0]),
    "varp 71 first, as recorded");
  assert.match(showing(p), /^Ok, I will bring you some/);
});

test("the completion scroll shows the casket at zoom 400, at 77,126 (f1b34443 t814, 1bf7a1b8 t3812)", () => {
  const { p, sent } = player();
  p.setLocation(new core.Location(2999, 3383, 0));
  p.getInventory().adds(core.ItemIdentifiers.SPADE, 1);
  p.setAttribute("pirates-treasure.dug", 1); // the gardener has been and gone
  quest.setStage(p, 3);
  PluginManager.emitCanUseItem(p, core.ItemIdentifiers.SPADE, "item-option", "Dig");
  for (let tick = 0; tick < 5; tick++) core.TaskManager.process();
  assert.ok(quest.isComplete(p));
  assert.ok(sent.some(([key, uid, item, zoom]) => key === "sendItemOnInterfaces" && uid === SCROLL_MODEL && item === CASKET && zoom === 400));
  assert.ok(sent.some(([key, uid, x, y]) => key === "sendInterfacePosition" && uid === SCROLL_MODEL && x === 77 && y === 126));
});
