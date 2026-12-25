"use strict";
// node record_fight.cjs ENCOUNTER.json right|wrong [half]        A fight as the server plays it, written down for a film (osrskit/fightfilm.py): Encounter.plugin.js itself runs against a stand-in for the server's own
// classes, and everything it does is a row of JSON on the output, in cycles (30 a tick). One visitor fights him: "right" prays, steps off and goes in as each attack's own data asks, two ticks after its sign; "wrong" stands
// still and does not pray. Every attack of his order is seen once, he falls below half his health, two more follow, and he dies. half: only from there on.
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), [, , FILE, HOW, FROM] = process.argv, D = JSON.parse(fs.readFileSync(FILE, "utf8")), right = HOW !== "wrong", REACT = 2; delete D.chance;
let seed = 7; Math.random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;          // the same film every time
const any = () => new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => 0 : any(), apply: () => any(), construct: () => any() });
class Location { constructor(x, y) { this.x = x; this.y = y; } getX() { return this.x; } getY() { return this.y; } }

function run(strikes) {          // strikes: how many blows of the visitor each part of the fight had the first time, to share his health out among them
  const log = [], dir = fs.mkdtempSync(path.join(os.tmpdir(), "fight-")); let t = 0, he = null, me = null, task = null; const put = (r, delay = 0) => log.push({ c: 30 * t + delay, ...r }), hooks = {}, defs = {}, players = [], npcs = [];
  fs.mkdirSync(path.join(dir, "data/encounters"), { recursive: true }); fs.writeFileSync(path.join(dir, "data/encounters/x.json"), JSON.stringify(D)); fs.writeFileSync(path.join(dir, "p.js"), fs.readFileSync(path.join(__dirname, "Encounter.plugin.js"), "utf8") + "\nmodule.exports.its = { fights, gap, far, field, inside, before, onFloor, tileOf };\n");
  const face = (b, x, y) => { const n = b === he ? D.boss.size / 2 : .5, a = Math.round(Math.atan2(b.at[0] + n - x - .5, b.at[1] + n - y - .5) / Math.PI / 2 * 2048) & 2047; if (a !== b.angle) { b.angle = a; put({ do: "face", who: b.who, angle: a }); } };
  class Body {
    constructor(who, id, x, y, hp) { Object.assign(this, { who, id, at: [x, y], hp, form: -1, prayer: null, angle: null, looks: null }); }
    getLocation() { return new Location(...this.at); } getHitpoints() { return this.hp; } setHitpoints(n) { this.hp = n; put({ do: "health", who: this.who, left: n }); } isRegistered() { return true; } sendMessage(s) { put({ do: "say", text: s.replace(/<[^>]*>/g, ""), tell: s.includes("<col=ff3045>") }); }
    getNpcTransformationId() { return this.form; } setNpcTransformationId(n) { this.form = n; put({ do: "form", npc: n < 0 ? this.id : n }); } getRealId() { return this.id; } forceChat(s) { put({ do: "over", who: this.who, text: s }); } performAnimation(a) { put({ do: "anim", who: this.who, seq: a.id }); if (this === he) this.angle = null; } performGraphic(g) { put({ do: "on", who: this.who, spot: g.id, height: g.height }, g.delay); }
    setMobileInteraction(p) { this.looks = p; } forcePositionToFace(l) { const m = this === he ? (D.boss.size - 1) / 2 : 0; face(this, l.x + m, l.y + m); } getPacketSender() { return new Proxy({ sendGraphic: (g, l) => put({ do: "spot", spot: g.id, at: [l.x, l.y], height: g.height }, g.delay) }, { get: (o, k) => o[k] ?? any() }); }
    getDialogueManager() { return book; }
    getInventory() { return { contains: () => true }; } getEquipment() { return { contains: () => true }; }
    getMovementQueue() { return { reset: () => { if (this === me) way = []; }, walkStep: (x, y) => step(this, [this.at[0] + x, this.at[1] + y], 1) }; }
    getCombat() { return { getTarget: () => null, attack() {}, reset() {}, getHitQueue: () => ({ addPendingHit: (h) => { this.hp -= h.damage; put({ do: "hit", who: this.who, damage: h.damage, left: this.hp }); if (this === me && this.hp < 25) this.hp = 99; } }) }; }          // a film goes on: he is healed when he would soon fall
    isPlayer() { return this.who === "p"; } isNpc() { return this.who === "n"; } getAsPlayer() { return this; } getAsNpc() { return this; }
  }
  // the chat box: what it shows, and how long somebody takes to read it before they click
  class Line { constructor(i, r) { this.i = i; this.r = r; } } const book = { L: [], at: -1, own: undefined, since: 0, getOwner() { return this.L[this.at] ? this.own : undefined; }, reset() { this.L = []; this.at = -1; this.own = undefined; put({ do: "box" }); },
    startDialogues(chain, own) { this.L = chain.L; this.own = own; this.show(0); }, advance() { this.show(this.at + 1); }, show(i) { this.at = i; const q = this.L[i]; if (!q) this.reset(); else if (q.go) q.go.execute(); else { this.since = t; put({ do: "box", ...q.r }); } },
    read() { const q = this.L[this.at]; if (q && t - this.since >= Math.max(4, Math.ceil(q.r.text.length / 14))) this.advance(); } };
  const step = (b, q, speed) => { b.at = q; if (b === he) b.angle = null;          // he turns the way he steps, and the client turns nobody while a clip plays: told again to look at somebody, he turns again
    put({ do: "step", who: b.who, at: q, speed }); }; let way = [];
  const core = new Proxy({ Location, World: { getRemoveNPCQueue: () => [], getPlayers: () => players, getNpcs: () => npcs, getProcessCycle: () => 0 }, NpcDefinition: { forId: (i) => (defs[i] ??= {}) }, Animation: class { constructor(id) { this.id = id; } }, Graphic: { delayed: (id, delay = 0, height = 0) => ({ id, delay, height }) },
    GameObject: class { constructor(id, l, shape, turn) { Object.assign(this, { id, l, shape, turn }); } }, ObjectManager: { register: (o) => put({ do: "thing", id: o.id, at: [o.l.x, o.l.y], shape: o.shape, turn: o.turn }), deregister: (o) => put({ do: "gone", id: o.id, at: [o.l.x, o.l.y], shape: o.shape, turn: o.turn }) },
    Projectile: class { constructor(a, b, who, id, from, to, up, down) { this.r = { do: "throw", spot: id, at: [a.x, a.y], up: 4 * up, to_up: 4 * down, flight: to - from }; this.delay = from; } withAngle(n) { this.r.slope = n; return this; } sendProjectile() { put(this.r, this.delay); } },
    DialogueChainBuilder: class { constructor() { this.L = []; } add(...q) { this.L.push(...q); return this; } }, NpcDialogue: class extends Line { constructor(i, npc, text, name, mood) { super(i, { by: "npc", npc, text, name, mood }); } }, PlayerDialogue: class extends Line { constructor(i, text, mood) { super(i, { by: "you", text, mood }); } },
    ActionDialogue: class extends Line { constructor(i, go) { super(i); this.go = go; } }, CombatMethod: class {}, CombatType: { MELEE: 0 }, Task: class {}, PendingHit: class { constructor(a, b, c, o) { this.damage = o.damage; } }, PrayerHandler: { PROTECT_FROM_MISSILES: "missiles", PROTECT_FROM_MAGIC: "magic", PROTECT_FROM_MELEE: "melee", isActivated: (p, k) => p.prayer === k } }, { get: (o, k) => o[k] ?? any() });
  const api = new Proxy({ core, spawnNpc: ({ id, x, y, as }) => { const n = new Body(he ? as ? "o:" + as : "still" : "n", id, x, y, 1); npcs.push(n); he ??= n; return n; }, onNpcFirstClick: (ids, f) => (hooks.talk = f), onCanAttack: (f) => (hooks.may = f), onObjectFirstClick: (ids, f) => (hooks[ids[0] === D.half?.hand?.on ? "hand" : "touch"] = f), onServerStartup: (f) => (hooks.open = f), getTaskManager: () => ({ submit: (q) => (task = q) }) }, { get: (o, k) => o[k] ?? (() => {}) });
  const plug = require(path.join(dir, "p.js")); plug.register(api); hooks.open(); const { gap, far, field, inside, onFloor, tileOf } = plug.its, f = plug.its.fights[0], N = D.boss.size, key = (q) => `${q[0]},${q[1]}`;
  me = new Body("p", 1, ...D.place.arrive, 99); players.push(me); face(me, he.at[0] + N / 2, he.at[1] + N / 2);

  /** Is this tile struck by a blow of the running attack that is still to come? The plugin's own geometry, asked of one tile. */
  const struck = (q) => { const r = f.run; if (!r || r.dead || r.name === "half" || !D.attacks[r.name]) return false; const marks = r.marks; return D.attacks[r.name].timeline.some((w) => { if (w.do !== "damage" || w.where === "target" || begun + w.tick < t) return false; const o = w.where;
    if ("beside" in o) return false; if ("within" in o) return far(f, q) <= o.within && far(f, q) > (o.beyond ?? -1); if ("beyond" in o) return far(f, q) > o.beyond; const m = marks.get(o.square ?? o.of) ?? []; if (o.square) return m.some((k) => Math.max(Math.abs(k.at[0] - q[0]), Math.abs(k.at[1] - q[1])) <= o.tiles); if (o.field) return field(f, r, o).has(key(q));
    if (o.of === "boss") return inside(o.outline, r.turn, q[0] + .5 - he.at[0] - N / 2, q[1] + .5 - he.at[1] - N / 2); return m.some((k) => inside(o.outline, r.turn, q[0] - k.at[0], q[1] - k.at[1])); }); };
  /** The shortest way over the floor to a tile that is wanted; through him only when it ends under him. */
  const wayTo = (good, under = false) => { const seen = new Set([key(me.at)]); let edge = [[me.at, []]]; if (good(me.at)) return []; while (edge.length) { const next = []; for (const [[x, y], w] of edge) for (const [a, b] of [[0, 1], [1, 0], [0, -1], [-1, 0], [1, 1], [1, -1], [-1, 1], [-1, -1]]) { const q = [x + a, y + b]; if (seen.has(key(q)) || !onFloor(f, q) && !(good === inFloor) || !under && gap(f, he.at, q) < 1) continue; seen.add(key(q)); const go = [...w, q]; if (good(q)) return go; if (go.length < 30) next.push([q, go]); } edge = next; } return null; };
  const inFloor = (q) => onFloor(f, q), clear = (q) => onFloor(f, q) && gap(f, D.place.spawn, q) >= (D.asleep?.clear ?? 1) && gap(f, D.place.spawn, q) <= (D.asleep?.near ?? 99), beside = (q) => gap(f, he.at, q) === 1;
  const ripe = () => D.half?.hand && f.ripe && !f.changed;          // his second half waits for the visitor's own hand: they go and do it
  // what is done by hand is done at the back of the place: afterwards they come round to the side they arrived from, or the whole film shows his back
  const front = (q) => beside(q) && Math.hypot(q[0] - D.place.arrive[0], q[1] - D.place.arrive[1]) <= Math.min(...[...Array(N + 2)].map((_, i) => Math.hypot(he.at[0] - 1 + i - D.place.arrive[0], he.at[1] - 1 - D.place.arrive[1]))) + 1.5; let round = D.asleep?.act?.at ? 1 : 0;
  const teller = D.asleep?.talk && D.others[D.asleep.talk.with].at, near = (q) => onFloor(f, q) && teller && Math.max(Math.abs(q[0] - teller[0]), Math.abs(q[1] - teller[1])) <= 1; let told = false;
  let last = null, begun = 0, cool = 3, part = FROM === "half" ? 1 : 0, had = 0, done = new Set(), after = 0, dead = 0; const count = [0, 0], forms = D.boss.forms.length > 1, half = D.boss.forms[1]?.from ?? .5, own = (n, p) => p ? .4 <= (D.attacks[n].below ?? 1) && .4 > (D.attacks[n].above ?? -1) : (D.attacks[n].below ?? 1) >= 1, WANT = new Set(D.order.filter((n) => own(n, 0))), LATE = new Set(D.order.filter((n) => own(n, 1) && !own(n, 0)));
  const total = D.boss.hitpoints, floor = [Math.ceil(total * half) - 1, 0]; if (part) { he.hp = floor[0]; for (const r of log) if (r.do === "health" && r.who === "n") r.left = he.hp; }          // each part's health is shared out among its blows; the blow that ends a part comes when the part has shown what it has to
  const blow = (end) => { count[part]++; const top = part ? floor[0] : total, low = part ? 1 : Math.floor(total * half) + 2, n = Math.max(1, (strikes?.[part] ?? 20) - 1), left = end ? floor[part] : Math.max(low, Math.round(top - (top - low) * count[part] / n)), d = Math.max(0, he.hp - left); he.hp = left; put({ do: "anim", who: "p", seq: "strike" }); put({ do: "hit", who: "n", damage: d, left }, 18); };
  for (t = 0; t < 700 && !(dead && t > dead + (D.death.ticks ?? 6) + 2); t++) {
    if (!dead && t % 5 === 0) hooks.may({ attacker: me, target: he, allow: null }); const asleep = D.asleep && !f.awake;
    if (!asleep) task.execute(); else task.execute();
    if (he.looks && !dead) { he.angle = null; face(he, ...he.looks.at); }          // told to look at somebody he goes on looking, every cycle: a clip or a step only puts it off
    if (f.run && f.run !== last) { last = f.run; begun = t; if (f.run.name && D.attacks[f.run.name]) put({ do: "attack", name: f.run.name }); }
    if (dead) continue; const a = f.run && D.attacks[f.run.name], going = a && t < begun + a.ticks, since = t - begun;
    // what he does about it
    if (right && going && a.pray && since >= REACT - 1) { if (me.prayer !== a.pray) { me.prayer = a.pray; put({ do: "pray", name: a.pray }); } } else if (me.prayer && !going) { me.prayer = null; put({ do: "pray", name: null }); }
    if (teller && !f.awake) { if (book.own) book.read(); else if (f.roused !== undefined) way = []; else if (!told) { if (!way.length && !near(me.at)) way = wayTo(near) ?? []; if (!way.length) { told = true; face(me, ...teller); hooks.talk({ player: me }); } } }
    else if (D.asleep && !f.awake && f.roused !== undefined) way = []; else if (D.asleep && !f.awake) { const there = D.asleep.act?.at; way = there && wayTo((q) => key(q) === key(there)) || wayTo(clear) || wayTo(inFloor) || []; if (!way.length && D.asleep.act?.on !== undefined) { if (D.asleep.act.face) face(me, ...D.asleep.act.face); hooks.touch({ player: me }); } } else if (!onFloor(f, me.at)) way = wayTo(inFloor) ?? [];
    else if (!right && going && since >= REACT && !way.length && !struck(me.at) && a.timeline.some((w) => w.do === "damage" && w.where !== "target" && begun + w.tick > t)) way = wayTo((q) => onFloor(f, q) && struck(q)) ?? [];          // wrong where standing still is right ("get in under him"): he runs out
    else if (right && going && since >= REACT && struck(way.at(-1) ?? me.at)) way = wayTo((q) => onFloor(f, q) && !struck(q), true) ?? [];
    else if (round === 1 && f.awake || round === 2 && f.changed && D.half.hand.at && t >= f.busy - 3) { round = round === 1 && D.half?.hand?.at ? 2 : 0; way = wayTo(front) ?? []; }
    else if (ripe()) { if (f.opened === undefined && !way.length) { way = wayTo((q) => key(q) === key(D.half.hand.at)) ?? []; if (!way.length) { if (D.half.hand.face) face(me, ...D.half.hand.face); hooks.hand({ player: me }); } } }
    else if (!way.length && !beside(me.at) && !(going && (struck(me.at) || a.timeline.some((w) => w.do === "damage" && begun + w.tick >= t && w.where !== "target" && !("beside" in w.where))))) way = wayTo(beside) ?? [];
    if (way.length) { const fast = going && way.length > 1; step(me, way.shift(), fast ? 2 : 1); if (fast && way.length) step(me, way.shift(), 2); if (!way.length) face(me, he.at[0] + N / 2 - .5, he.at[1] + N / 2 - .5); } else if (cool <= 0 && !asleep && !ripe() && gap(f, he.at, me.at) <= 1 && !(right && going && struck(me.at))) { blow(false); cool = 5; }
    cool--;
    // how the fight goes on: every attack once, then below half, two more, and the end
    if (a && !had && !going) { done.add(f.run.name); had = 1; if (part && !(D.half?.hand && !f.changed)) after++; } if (going) had = 0;
    if (!part && !going && [...WANT].every((n) => done.has(n)) || !part && t > 420) { if (!forms) { blow(true); he.hp = 0; dead = t; } else { blow(true); part = 1; had = 1; } }
    else if (part && after >= 2 && !going && [...LATE].every((n) => done.has(n))) { blow(true); he.hp = 0; dead = t; }
  }
  put({ do: "end" }); fs.rmSync(dir, { recursive: true, force: true }); return { log: log.sort((a, b) => a.c - b.c), count };
}
const one = run(null), two = run(one.count); console.log(JSON.stringify({ how: right ? "right" : "wrong", start: { boss: D.place.spawn, player: D.place.arrive }, rows: two.log }));
