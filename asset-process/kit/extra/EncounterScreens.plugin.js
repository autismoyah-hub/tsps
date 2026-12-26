"use strict";
// Interfaces of our own in a fight that Encounter.plugin.js plays: a bar in place of the game's boss bar, and a window for what he leaves. It knows no boss by name; two fields of his
// data/encounters/NAME.json say all (osrskit/encounter.py, "bar" and "reward"), and the parts are named in data/unified-hud/GROUP-states.json as `ui export` wrote them.
//
//  "bar":    {"group": 30980, "fill": ["hp.fill", 114], "text": "hp.text", "count": ["glass.bulb0", .., "glass.bulb6"], "burst": ["glass.burst", 2], "dead": "glass.cold"}
//            count: one part for every step of his round (so not with "chance"). The n-th is shown when the n-th blow has landed, the last one the moment his last attack begins; when that lands: burst, so many ticks, then the first.
//  "reward": {"group": 30970, "stones": ["stone0", ..], "pulls": ["pull0", ..], "loot": ["loot0", ..], "key": 3, "wall": "wall", "fallen": "fallen", "say": "say", "worth": "worth", "take": "take", "bank": "bank", "leave": "bin",
//             "table": [{"item": 995, "count": [90000, 240000], "each": 1}, ..  one for every stone but the key], "rare": {"item": 50580, "one_in": 3, "name": "The Keystone"}, "again": 64899, "after": 6}
//            Everybody who struck him gets a window and a roll of his own. "again": an object that opens it once more while something is left in it.
const fs = require("node:fs"), path = require("node:path"), HUD = path.join(__dirname, "data", "unified-hud"), DIR = path.join(__dirname, "data", "encounters"), HOST = (161 << 16) | 92, STOCK = 303 << 16;          // STOCK: the game's own boss bar, in a place of its own (161:2) from the login on
const read = (f) => JSON.parse(fs.readFileSync(f, "utf8")), all = fs.existsSync(DIR) ? fs.readdirSync(DIR).filter((f) => f.endsWith(".json")).map((f) => read(path.join(DIR, f))).filter((d) => d.bar || d.reward) : [];
const parts = new Map(); for (const d of all) for (const q of [d.bar, d.reward]) if (q) parts.set(q.group, read(path.join(HUD, `${q.group}-states.json`)).parts);
let core = null, tick = 0; const later = [], after = (n, go) => later.push([tick + n, go]), guard = (go) => { try { go(); } catch (e) { console.error("[screens]", e); } };
const here = (p) => core.World.isPlayerSessionConnected(p), out = (p) => p.getPacketSender(), hide = (p, id, h) => out(p).sendInterfaceDisplayState(id, h), num = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ",");

// ---------------------------------------------------------------- the bar
const bars = new Map(all.filter((d) => d.bar).map((d) => [d.key, { d, b: d.bar, P: parts.get(d.bar.group), show: d.bar.count?.[0], on: new Map() }]));          // on: who sees it -> { hp, show, until }
function turnTo(s, name) { s.show = name; for (const [p, w] of s.on) draw(s, p, w); }
function draw(s, p, w) { if (!here(p) || w.show === s.show) return; const looks = [...(s.b.count ?? []), s.b.burst?.[0], s.b.dead].filter(Boolean); if (w.show === undefined) for (const n of looks) hide(p, s.P[n], n !== s.show); else { hide(p, s.P[w.show], true); hide(p, s.P[s.show], false); } w.show = s.show; }
function beat({ key, npc, players, down }) {
  const s = bars.get(key); if (!s) return; const hp = Math.max(0, npc.getHitpoints()), most = s.d.boss.hitpoints;
  if (!down) for (const p of players) { if (!s.on.has(p)) { hide(p, STOCK, true); out(p).sendSubInterface(HOST, s.b.group, 1); s.on.set(p, {}); } s.on.get(p).until = tick + 12; }
  for (const [p, w] of s.on) {
    if (!here(p)) { s.on.delete(p); continue; }
    if (tick > w.until) { s.on.delete(p); out(p).closeSubInterface(HOST); hide(p, STOCK, false); continue; }
    draw(s, p, w); if (w.hp === hp) continue; w.hp = hp; const [fill, wide] = s.b.fill; out(p).sendInterfacePosition(s.P[fill], Math.round(wide * hp / most) - wide, -2); if (s.b.text) out(p).sendString(`${hp} / ${most}`, s.P[s.b.text]);
  }
}
function begins({ key, step, of }) { const s = bars.get(key); if (s?.b.count && step % of === 0) turnTo(s, s.b.count.at(-1)); }
function lands({ key, step, of }) {
  const s = bars.get(key), c = s?.b.count; if (!c) return; const n = step % of; if (n) return turnTo(s, c[Math.min(n, c.length - 1)]);
  if (!s.b.burst) return turnTo(s, c[0]); turnTo(s, s.b.burst[0]); after(s.b.burst[1] ?? 2, () => { if (s.show === s.b.burst[0]) turnTo(s, c[0]); });
}
function anew({ key }) { const s = bars.get(key); if (s?.b.count) turnTo(s, s.b.count[0]); }

// ---------------------------------------------------------------- what he leaves
const kept = new Map(), rewards = all.filter((d) => d.reward), name = (p) => p.getUsername(), roll = ([a, b]) => a + Math.floor(Math.random() * (b - a + 1));          // kept: who|key -> what waits for them
const spots = (r) => r.pulls.map((_, i) => i), loose = (o) => spots(o.r).filter((i) => i !== o.r.key && !o.pulled.has(i)), lying = (o) => spots(o.r).filter((i) => o.pulled.has(i) && o.items[i]);
const COUNT = ["No stone is", "One stone is", "Two stones are", "Three stones are", "Four stones are", "Five stones are", "Six stones are", "Seven stones are", "Eight stones are"];
function over({ key, players }) {
  const d = rewards.find((q) => q.key === key); if (!d) return; const r = d.reward; let n = 0;
  for (const p of players) { const t = [...r.table], items = r.pulls.map((_, i) => i === r.key ? (r.rare && Math.random() * r.rare.one_in < 1 ? { item: r.rare.item, n: 1, each: 0 } : null) : (() => { const q = t[n++ % t.length]; return { item: q.item, n: roll(q.count), each: q.each ?? 0 }; })()); n = 0;
    const o = { r, d, P: parts.get(r.group), items, pulled: new Set(), rare: !!items[r.key], word: null, done: false }; kept.set(`${name(p)}|${key}`, o); after(r.after ?? 6, () => { if (here(p)) open(p, o); }); }
}
function open(p, o) { out(p).sendInterface(o.r.group); paint(p, o); }
function paint(p, o) {
  const { r, P } = o; for (const i of spots(r)) { const gone = o.pulled.has(i) || o.down; hide(p, P[r.stones[i]], gone); hide(p, P[r.pulls[i]], gone); const q = o.pulled.has(i) && o.items[i]; q ? out(p).sendItemOnInterface(P[r.loot[i]], q.item, 0, q.n) : out(p).clearItemOnInterface(P[r.loot[i]]); }
  if (r.wall) hide(p, P[r.wall], !!o.down); if (r.fallen) hide(p, P[r.fallen], !o.down); const left = loose(o).length;
  out(p).sendString(o.word ?? (left ? `${COUNT[left]} loose.` : o.pulled.has(r.key) ? "Nothing more is in it." : "Only the keystone holds."), P[r.say]); const worth = lying(o).reduce((a, i) => a + o.items[i].n * o.items[i].each, 0);
  out(p).sendString(o.said ?? (worth ? `Worth: ${num(worth)} coins` : ""), P[r.worth]); o.word = null;
}
function pull(o, i) {
  const { r } = o; if (o.pulled.has(i) || o.down) return; if (i !== r.key) { o.pulled.add(i); o.said = undefined; return; }
  if (loose(o).length) o.word = "The others hang on it."; else if (!o.rare) o.word = "The keystone does not budge."; else { o.pulled.add(i); o.word = "The keystone comes out!"; o.said = `${r.rare.name} is yours.`; }
}
/** Everything out of the wall and to where it goes; what finds no room stays. */
function empty(p, o, give) {
  for (const i of spots(o.r)) if (i !== o.r.key) pull(o, i); pull(o, o.r.key); let stuck = 0;
  for (const i of lying(o)) if (give(o.items[i])) { if (i === o.r.key) { o.down = true; o.word = "Nothing holds it now."; } o.items[i] = null; } else stuck++;
  if (stuck) { o.word = "You have no room for the rest."; o.said = undefined; } else { o.said = o.down ? "" : "You have it all."; o.done = true; }
}
function pack(p) { return ({ item, n }) => { const v = p.getInventory(), one = core.ItemDefinition.forId(item).isStackable(); if (v.getFreeSlots() < (one && v.contains(item) ? 0 : one ? 1 : n)) return false; v.adds(item, n); return true; }; }
function bank(p) { return ({ item, n }) => { const d = core.ItemDefinition.forId(item), id = d.isNoted?.() ? d.unNote() : item, b = p.getBank(core.Bank.getTabForItem(p, id)); if (!b.contains(id) && b.getFreeSlots() < 1) return false; b.adds(id, n); return true; }; }
function clicked(event) {
  const p = event.player, o = [...kept].find(([k, q]) => k.startsWith(`${name(p)}|`) && Object.values(q.P).includes(event.buttonId) && p.getInterfaceId?.() === q.r.group)?.[1]; if (!o) return false; const { r, P } = o, i = r.pulls.findIndex((n) => P[n] === event.buttonId);
  if (i >= 0) { if (event.action > 1) o.word = i === r.key ? "The last one in. It carries all the others." : "Loose. Something lies behind it."; else pull(o, i); }
  else if (event.buttonId === P.close) { out(p).sendInterfaceRemoval(); if (!o.done) p.sendMessage("What is left waits for you where he left it."); return; }
  else if (event.buttonId === P[r.take]) empty(p, o, pack(p)); else if (event.buttonId === P[r.bank]) empty(p, o, bank(p));
  else if (event.buttonId === P[r.leave]) { if (!o.sure && lying(o).length + loose(o).length) { o.sure = true; o.word = "Leave all of it? Click once more."; } else { o.items = o.items.map(() => null); o.done = true; out(p).sendInterfaceRemoval(); return; } }
  else return false; paint(p, o);
}
function again(p, key) { const o = kept.get(`${name(p)}|${key}`); if (o && !o.done) open(p, o); else p.sendMessage("Nothing of yours is left here."); }

module.exports = {
  name: "EncounterScreens", description: "Our own boss bars and rewards, from the data of the encounters.",
  register(api) {
    core = api.core; if (!all.length) return; for (const g of parts.keys()) api.registerCustomInterface(read(path.join(HUD, `${g}.json`)));
    api.onCustomEvent("encounter:beat", (e) => { guard(() => beat(e)); }); api.onCustomEvent("encounter:begins", (e) => { guard(() => begins(e)); }); api.onCustomEvent("encounter:lands", (e) => { guard(() => lands(e)); });
    api.onCustomEvent("encounter:anew", (e) => { guard(() => anew(e)); }); api.onCustomEvent("encounter:over", (e) => { guard(() => { const s = bars.get(e.key); if (s?.b.dead) turnTo(s, s.b.dead); over(e); }); });
    for (const d of rewards) { const P = parts.get(d.reward.group), r = d.reward; api.onInterfaceActionButton([...r.pulls, r.take, r.bank, r.leave, "close"].filter(Boolean).map((n) => P[n]).filter(Number.isInteger), (e) => { let y; guard(() => { y = clicked(e); }); return y; }); if (r.again) api.onObjectFirstClick([r.again], ({ player }) => again(player, d.key)); }
    api.onServerStartup(() => api.getTaskManager().submit(new (class extends core.Task { constructor() { super(1, false); } execute() { tick++; for (const q of later.splice(0)) if (q[0] <= tick) guard(q[1]); else later.push(q); } })()));
  },
};
