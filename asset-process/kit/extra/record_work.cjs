"use strict";
// node record_work.cjs WORK.json LOOKS.json right|wrong|idle|two|full        A piece of work as the server plays it, written down for a film and for `work check` (osrskit/work.py): Work.plugin.js itself runs against a stand-in for the
// server's own classes, and everything it does is a row of JSON on the output, in cycles (30 a tick). right: a visitor comes in, asks the person, works it through once and hears what comes of it; wrong: does the wrong thing until it is
// spoilt; idle: begins and walks away; two: another wants to work at it meanwhile; full: works on until the reward is earned, with a full pack, then makes room and asks again.
// WORK.json may hold "_shut": tiles nobody can stand on, "_walls": [x, y, side] nobody steps over (0 west, 1 north, 2 east, 3 south), and "_box": [x0, y0, x1, y1] beyond which nobody goes. LOOKS.json: GROUP-states.json of the window, or {}.
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), [, , FILE, LOOKS, HOW] = process.argv, D = JSON.parse(fs.readFileSync(FILE, "utf8")), UI = JSON.parse(fs.readFileSync(LOOKS, "utf8"));
let seed = 7; Math.random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;          // the same film every time
const strict = new Set(), missing = (o, what) => new Proxy(o, { get: (q, k) => { if (k in q || typeof k === "symbol" || k === "then") return q[k]; strict.add(`${what}.${k}`); return undefined; } });          // a call the stand-in does not know is a call nobody has seen work: it is named
class Location { constructor(x, y) { this.x = x; this.y = y; } getX() { return this.x; } getY() { return this.y; } }
const log = [], dir = fs.mkdtempSync(path.join(os.tmpdir(), "work-")); let t = 0, task = null, open = null; const put = (r, delay = 0) => log.push({ c: 30 * t + delay, ...r }), hooks = { object: [], button: [], item: {} }, players = [], npcs = [], kept = {};
D.key ??= "x"; for (const d of ["works", "unified-hud"]) fs.mkdirSync(path.join(dir, "data", d), { recursive: true }); fs.writeFileSync(path.join(dir, "data/works/x.json"), JSON.stringify(D)); fs.writeFileSync(path.join(dir, "p.js"), fs.readFileSync(path.join(__dirname, "Work.plugin.js"), "utf8") + "\nmodule.exports.its = works[0];\n");
if (D.window) { fs.writeFileSync(path.join(dir, `data/unified-hud/${D.window.group}-states.json`), JSON.stringify(UI)); fs.writeFileSync(path.join(dir, `data/unified-hud/${D.window.group}.json`), JSON.stringify({ groupId: D.window.group, widgets: [] })); }
const turn = (b, x, y) => { const a = Math.round(Math.atan2(b.at[0] - x, b.at[1] - y) / Math.PI / 2 * 2048) & 2047; if (a !== b.angle) { b.angle = a; put({ do: "face", who: b.who, angle: a }); } };
class Body {
  constructor(who, id, x, y) { Object.assign(this, { who, id, at: [x, y], angle: null, talk: null, line: 0, shows: -1, pack: 0, bag: new Map(), way: [], gone: false }); }
  me() { return this.calls ??= missing({
    getLocation: () => new Location(...this.at), sendMessage: (s) => put({ do: "say", who: this.who, text: s.replace(/<[^>]*>/g, "") }), performAnimation: (a) => put({ do: "anim", who: this.who, seq: a.id }), performGraphic: (g) => put({ do: "on", who: this.who, spot: g.id, height: g.height }, g.delay),
    forcePositionToFace: (l) => turn(this, l.x, l.y), setPositionToFace: (l) => turn(this, l.x, l.y), getInterfaceId: () => this.shows, getUsername: () => this.who, getAttribute: (k) => (kept[k] ? kept[k].get(this) ?? kept[k].none : (strict.add(`attribute ${k} is not kept`), undefined)), setAttribute: (k, v) => { kept[k]?.set(this, v); put({ do: "keeps", who: this.who, what: k, value: v }); },
    getMovementQueue: () => ({ reset: () => { this.way = []; } }), getEquipment: () => ({ contains: () => false }), getSkillManager: () => ({ addExperiences: (s, n) => put({ do: "xp", who: this.who, skill: s, n }) }), getDialogueManager: () => ({ startDialogues: (c) => { this.talk = c.rows; this.line = 0; this.told = null; } }),
    getInventory: () => ({ contains: (i) => HOW !== "without" || (this.bag.get(i) ?? 0) > 0, getFreeSlots: () => 28 - this.pack, adds: (i, n) => { this.pack++; this.bag.set(i, (this.bag.get(i) ?? 0) + n); put({ do: "gets", who: this.who, item: i, n }); }, deleteNumber: (i, n) => put({ do: "gives", who: this.who, item: i, n }) }),
    getPacketSender: () => missing({ sendGraphic: (g, l) => { if (this.who === "p") put({ do: "spot", spot: g.id, at: [l.x, l.y], height: g.height }, g.delay); }, sendInterface: (g) => { this.shows = g; put({ do: "open", who: this.who, group: g }); }, sendInterfaceRemoval: () => { if (this.shows >= 0) put({ do: "shut", who: this.who }); this.shows = -1; },
      sendString: (s, i) => put({ do: "ui", who: this.who, row: ["text", i, s] }), sendInterfaceDisplayState: (i, h) => put({ do: "ui", who: this.who, row: ["hide", i, h] }), sendInterfacePosition: (i, x, y) => put({ do: "ui", who: this.who, row: ["place", i, x, y] }), sendInterfaceColour: (i, c) => put({ do: "ui", who: this.who, row: ["colour", i, c] }),
      sendItemOnInterface: (i, item, slot, n) => put({ do: "ui", who: this.who, row: ["item", i, item, n] }), sendSoundEffect: (id, n, delay) => put({ do: "sound", id }, delay) }, "getPacketSender()") }, this.who === "n" ? "npc" : "player"); }
}
const bodies = new Map(), alive = (w, id, x, y) => { const b = new Body(w, id, x, y); bodies.set(b.me(), b); return b; };
class Row { constructor(...a) { this.a = a; } setTitle(s) { this.title = s; return this; } }
const core = missing({ Location, World: { getPlayers: () => players.map((b) => b.me()), isPlayerSessionConnected: (p) => { const b = bodies.get(p); return !!b && !b.gone; } }, Animation: class { constructor(id) { this.id = id; } }, Graphic: { delayed: (id, delay = 0, height = 0) => ({ id, delay, height }) }, Skill: new Proxy({}, { get: (_, k) => k }),
  GameObject: class { constructor(id, l, shape, r) { Object.assign(this, { id, l, shape, r }); } }, ObjectManager: { register: (o) => put({ do: "thing", id: o.id, at: [o.l.x, o.l.y], shape: o.shape, turn: o.r }) }, Task: class {},
  NpcDialogue: class extends Row { kind = "npc"; }, PlayerDialogue: class extends Row { kind = "player"; }, OptionDialogue: class extends Row { kind = "ask"; }, EndDialogue: class extends Row { kind = "end"; }, DialogueChainBuilder: class { rows = []; add(r) { this.rows.push(r); return this; } } }, "core");
const api = missing({ core, spawnNpc: ({ id, x, y }) => { const b = alive("n", id, x, y); npcs.push(b); return b.me(); }, persistAttribute: (k, none) => { kept[k] = new Map(); kept[k].none = none; }, onObjectFirstClick: (ids, f) => hooks.object.push([new Set(ids), f]), onInterfaceActionButton: (ids, f) => hooks.button.push([new Set(ids), f]), registerCustomInterface() {},
  onItemAction: (name, m) => (hooks.item[name] = m), onBeforeNpcInteraction: (f) => (hooks.npc = f), onServerStartup: (f) => (open = f), getTaskManager: () => ({ submit: (q) => (task = q) }) }, "api");
require(path.join(dir, "p.js")).register(api); const its = require(path.join(dir, "p.js")).its, real = console.error; let broke = null; console.error = (...a) => { broke ??= a.map((q) => q?.stack ?? q).join(" "); }; open();

// ---------------------------------------------------------------- the visitor
const key = (q) => `${q[0]},${q[1]}`, barred = new Set((D._shut ?? []).map(key)), T = D.thing, [W, H] = T.size ?? [1, 1], box = D._box ?? [-9999, -9999, 9999, 9999], person = D.person; for (let a = 0; a < W; a++) for (let b = 0; b < H; b++) barred.add(key([T.at[0] + a, T.at[1] + b])); if (person) barred.add(key(person.at));
const walls = new Set((D._walls ?? []).map(key3)), over = ([x, y], a, b) => { const s = a < 0 ? 0 : b > 0 ? 1 : a > 0 ? 2 : 3; return walls.has(`${x},${y},${s}`) || walls.has(`${x + a},${y + b},${(s + 2) % 4}`); }; function key3(q) { return q.join(","); }
const beside = ([x, y], w, h) => (q) => { const dx = Math.max(x - q[0], q[0] - x - w + 1, 0), dy = Math.max(y - q[1], q[1] - y - h + 1, 0); return dx + dy === 1; };
function way(from, good) { const seen = new Set([key(from)]); let edge = [[from, []]]; if (good(from)) return []; while (edge.length) { const next = []; for (const [[x, y], w] of edge) for (const [a, b] of [[0, 1], [1, 0], [0, -1], [-1, 0]]) { const q = [x + a, y + b]; if (seen.has(key(q)) || barred.has(key(q)) || over([x, y], a, b) || q[0] < box[0] || q[1] < box[1] || q[0] > box[2] || q[1] > box[3]) continue; seen.add(key(q)); const go = [...w, q]; if (good(q)) return go; next.push([q, go]); } edge = next; } return null; }
const me = alive("p", 1, ...D.place.arrive), two = HOW === "two" ? alive("q", 2, ...D.place.arrive) : null; players.push(me, ...(two ? [two] : [])); if (HOW === "full") me.pack = 28; turn(me, ...T.at);
const click = () => hooks.object.forEach(([ids, f]) => { if (Object.values(T.looks).some((i) => ids.has(i))) f({ player: me.me() }); }), press = (b, n) => { const [name, k] = n.split(":"), id = UI.parts[name]; hooks.button.forEach(([ids, f]) => { if (ids.has(id)) f({ player: b.me(), buttonId: id, action: Number(k ?? 1) }); }); put({ do: "press", who: b.who, name }); }, ask = () => { const e = { npcId: person.npc, clickType: 1, player: me.me() }; hooks.npc(e); return e.handled; };
let does = person && HOW !== "two" ? "ask" : "work", wait = 0, blind = null, end = null, wrongs = 0, stage = null, rounds = 0; const stuck = [], been = new Set();
const acts = (s) => Object.entries(D.stages[s]?.acts ?? {}).map(([n, a]) => [n, typeof a === "string" ? D.acts[a] : a]);
const LONG = (s) => Math.max(3, Math.min(9, Math.round(s.length / 11)));          // ticks to read a line
for (t = 0; t < (HOW === "full" ? 6000 : 900) && (end === null || t < end); t++) {
  for (const b of players) if (b.way.length) { b.at = b.way.shift(); put({ do: "step", who: b.who, at: b.at, speed: 1 }); b.moved = t; }
  task.execute(); if (does === "at it") been.add(stageNow()); if (two && does === "at it" && t % 4 === 3 && !two.way.length && beside(T.at, W, H)(two.at)) hooks.object.forEach(([ids, f]) => f({ player: two.me() })); if (broke) break; const q = me.talk;
  if (q) {
    const r = q[me.line]; if (!r || r.kind === "end") { me.talk = null; put({ do: "quiet", who: "p" }); wait = t + 1; } else if (me.told !== me.line) { me.told = me.line; me.until = t + (r.kind === "ask" ? 3 : LONG(r.a[r.kind === "npc" ? 2 : 1])); put(r.kind === "npc" ? { do: "talk", who: "n", npc: r.a[1], text: r.a[2], name: r.a[3], mood: r.a[4] } : r.kind === "player" ? { do: "talk", who: "p", text: r.a[1] } : { do: "asks", title: r.title, options: r.a.slice(2) }); } else if (t >= me.until) { if (r.kind === "ask") { me.talk = null; r.a[1].executeOption(1); } else me.line++; }
    continue;
  }
  if (t < wait || me.way.length || me.moved === t) continue;
  if (does === "ask") { const w = way(me.at, beside(person.at, 1, 1)); if (w === null) { stuck.push("nobody can walk up to the person (a shut door is a wall here: leave the doorway open)"); does = "work"; continue; } if (w.length) { me.way = w; continue; } ask(); does = HOW === "full" && rounds ? "end" : "work"; if (does === "end") end = t + 40; wait = t + 1; continue; }
  if (does === "work") { const w = way(me.at, (z) => beside(T.at, W, H)(z) && (z[0] < T.at[0] || z[0] >= T.at[0] + W)) ?? way(me.at, beside(T.at, W, H));          // from the side, or he hides it from the film's camera
    if (w === null) { stuck.push(`nobody can walk up to the ${T.name} (a shut door is a wall here: leave the doorway open)`); break; } if (w.length) { me.way = w; continue; } does = "at it"; if (two) { const v = way(two.at, (z) => beside(T.at, W, H)(z) && key(z) !== key(me.at)); two.way = v ?? []; } }
  if (does === "at it") {
    const s = stageNow(), L = acts(s), ok = L.find(([, a]) => a.goes && !a.wrong), no = L.find(([, a]) => a.wrong), pick = HOW === "wrong" ? no ?? ok : ok; if (s !== stage) { stage = s; wait = t + 2; if (D.window && me.shows >= 0) continue; }
    if (HOW === "idle" && rounds++ > 2) { does = "off"; me.way = way(me.at, (z) => Math.max(Math.abs(z[0] - T.at[0]), Math.abs(z[1] - T.at[1])) > 8) ?? []; continue; }
    const once = Object.values(D.stages).some((q) => q.counts) ? count() > 0 : been.size > 1 && s === D.begins;          // worked through: it has counted, or it stands again as it began
    if (HOW === "full" ? D.stages[s].counts || count() >= (D.reward?.after ?? 1) : HOW === "wrong" ? been.has(D.chances?.goes) || once : HOW !== "idle" && once) { if (HOW !== "full") { does = "off"; wait = t + 14; continue; } const r = D.reward; if (r?.item && count() >= r.after) { me.pack = 27; rounds = 1; does = person ? "ask" : "off"; } wait = t + 3; continue; }
    if (D.window && me.shows < 0 && (pick || HOW === "idle" || D.stages[s].held) && pick?.[0] !== "thing") { click(); wait = t + 2; continue; }
    if (!pick) { if (D.stages[s].lasts === undefined) { stuck.push(`${s}: nothing to do and it does not end by itself`); break; } continue; }
    if (pick[0] === "thing") click(); else press(me, pick[0]); wait = t + (pick[1].ticks ?? 3) + 1; if (HOW === "wrong" && ++wrongs > 60) break; continue;
  }
  if (does === "off") { const again = D.stages[stageNow()].look === D.stages[D.begins].look; if (HOW === "idle" ? !its.who && again && t > wait + 12 || t > wait + 200 : again && t > wait + 3 || t > wait + 60) break; }
}
function count() { return Object.entries(kept).find(([k]) => k.endsWith("_done"))?.[1].get(me) ?? 0; }
function stageNow() { return its.stage; }
put({ do: "end" }); console.error = real; fs.rmSync(dir, { recursive: true, force: true });
console.log(JSON.stringify({ how: HOW, start: { boss: person?.at ?? T.at, player: D.place.arrive }, rows: log.sort((a, b) => a.c - b.c), unknown: [...strict], stuck, broke, ticks: t }));
