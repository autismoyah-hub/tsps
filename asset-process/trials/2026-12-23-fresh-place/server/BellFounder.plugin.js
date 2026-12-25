"use strict";
// The bellfounder's yard: Osric talks; a bell stands in its clay; after a few seconds the clay cracks at the next band; the player strikes it off,
// crown, waist, lip; struck before it has cracked, the bell takes the blow (three of those and it rings flat); twenty true bells earn the handbell.
//
// NOT RUN IN ANY SERVER. Ids are those the exports beside this file were made with. Calls taken from kit/craft/server.md and
// kit/extra/Encounter.plugin.js are api.core, api.onServerStartup, api.spawnNpc, api.onObjectFirstClick and the dialogue classes. GUESSED, check them
// against the server's plugin API: api.onNpcFirstClick, api.onButtonClick, api.onItemSecondClick, sendInterface, and the packet names in `show`.
const NPC = 50200, ITEM = 50200, RING = 50210, SMITHING = 898, NEEDED = 20;
const MOULD = { whole: 63400, crown: 63403, waist: 63404, bare: 63405, cracked: 63406 };
const BURST = { crown: 50200, waist: 50201, lip: 50202 };
const BANDS = ["crown", "waist", "lip"], AFTER = ["crown", "waist", "bare"];
const WINDOW = 30980;
const UI = require("./data/30980-states.json");          // copy window/30980-states.json there
const AT = { x: 3204, y: 3203 };          // south-west tile of the 2x2 mould: set it to where room.json puts piece 63400
const bells = new Map();          // name -> true bells struck out (kept in memory only: a server would save it)
let core = null, object = null, off = 0, sound = 3, cracksAt = 0, busyUntil = 0, timer = null, crackTimer = null;

const loc = (x, y) => new core.Location(x, y, 0);
const cracked = () => Date.now() >= cracksAt;
function become(id) {
  if (object) core.ObjectManager.deregister(object, true);
  object = new core.GameObject(id, loc(AT.x, AT.y), 10, 0, null);
  core.ObjectManager.register(object, true);
}
function say(player, lines, mood = 589) {
  const chain = new core.DialogueChainBuilder();
  lines.forEach((l, i) => chain.add(new core.NpcDialogue(i, NPC, l, "Bellfounder Osric", mood)));
  player.getDialogueManager().startDialogues(chain);
}
/** The window as it should look now. It opens as "waiting"; the export lists the calls from each state to the next, so they are replayed up to where the mould is. */
const ORDER = ["waiting", "whole", "crown_waiting", "crown", "waist_waiting", "waist", "true"];
const viewers = new Set();          // who has the window open (a server should drop them when it closes)
function show(player) {
  const out = player.getPacketSender(), upTo = off >= 3 ? 6 : off * 2 + (cracked() ? 1 : 0);
  for (let i = 0; i < upTo; i++) for (const [kind, part, value, more] of UI.steps[`${ORDER[i]} > ${ORDER[i + 1]}`]) {
    if (kind === "text") out.sendString(value, part);
    else if (kind === "hide") out.sendInterfaceDisplayState(part, value);
    else if (kind === "place") out.sendInterfacePosition(part, value, more);
    else if (kind === "colour") out.sendInterfaceColour(part, value);
  }
  out.sendInterfacePosition(UI.parts["sound.fill"], -21 * (3 - sound), 0);          // the meter's fill slides 21 px for each third lost
}
function next() {          // two to six ticks, then the clay cracks at the next band
  const wait = 1200 + Math.floor(Math.random() * 5) * 600;
  cracksAt = Date.now() + wait; clearTimeout(crackTimer);
  if (off < 3) crackTimer = setTimeout(() => viewers.forEach(show), wait);
}
function reset() { off = 0; sound = 3; become(MOULD.whole); next(); viewers.forEach((p) => { p.getPacketSender().sendInterface(WINDOW); show(p); }); }

function listen(player) {
  player.sendMessage(off >= 3 ? "The bell is out. Osric is casting the next." : cracked() ? `Something has given at the ${BANDS[off]}.` : "The clay is still sound.");
}
function strike(player, band) {
  if (off >= 3 || Date.now() < busyUntil) return;
  busyUntil = Date.now() + 1800;          // three ticks, the length of the blow
  player.performAnimation(new core.Animation(SMITHING));
  if (band !== BANDS[off] || !cracked()) {
    sound -= 1;
    show(player);
    player.getPacketSender().sendString("You strike sound clay. The bell feels it.", UI.parts.say);
    if (sound <= 0) {
      become(MOULD.cracked);
      say(player, ["Flat. Back in the pot she goes."], 611);
      clearTimeout(timer); timer = setTimeout(reset, 6000);
    }
    return;
  }
  player.getPacketSender().sendGraphic(core.Graphic.delayed(BURST[band], 15, 0), loc(AT.x, AT.y));          // drawn for the mould's south-west tile
  become(MOULD[AFTER[off]]);
  off += 1; next(); viewers.forEach(show);
  if (off === 3) {
    const n = (bells.get(player.getUsername()) ?? 0) + 1; bells.set(player.getUsername(), n);
    if (n === NEEDED) { player.getInventory().adds(ITEM, 1); say(player, ["Twenty true bells. Here, take the little one; I cast her from what was left over."], 568); }
    else say(player, ["Hear that? Clean as a thrush. Now that's a bell."], 568);
    clearTimeout(timer); timer = setTimeout(reset, 6000);
  }
}

module.exports = (api) => {
  core = api.core;
  api.onServerStartup(() => { reset(); api.spawnNpc(NPC, loc(AT.x - 1, AT.y)); });
  api.onNpcFirstClick(NPC, ({ player }) => say(player, [
    "Mind the shards. She has been cooling nine days, and she's ready to come out.",
    "Strike where the clay has cracked. Strike where it's sound and you'll crack her instead."]));
  for (const id of [MOULD.whole, MOULD.crown, MOULD.waist])
    api.onObjectFirstClick(id, ({ player }) => { viewers.add(player); player.getPacketSender().sendInterface(WINDOW); show(player); return true; });
  BANDS.forEach((band) => api.onButtonClick(UI.parts[`strike_${band}`], ({ player }) => strike(player, band)));
  api.onButtonClick(UI.parts.listen, ({ player }) => listen(player));
  api.onItemSecondClick(ITEM, ({ player }) => player.performAnimation(new core.Animation(RING)));          // "Ring"
};
