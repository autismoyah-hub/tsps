"use strict";
// Plays any fight that is written down: every file in data/encounters, as `osrs.py encounter adopt` makes them (the form: kit/osrskit/encounter.py). It names no boss.
// It goes into the server's plugins/world folder beside UnifiedAssets.plugin.js. The place must allow several to fight at once (tag "multi-combat" in the world's zones).
//
// The server's own combat only knows that somebody strikes him. Whom he fights, when he strikes, where he steps and whom it hurts is all decided here, a tick at a time: the server would
// chase, step aside, turn with every blow it takes and cut his clips off.
const fs = require("node:fs"), path = require("node:path");
const DIR = path.join(__dirname, "data", "encounters");
const fights = (fs.existsSync(DIR) ? fs.readdirSync(DIR).filter((f) => f.endsWith(".json")).sort() : []).map((f) => ({ d: JSON.parse(fs.readFileSync(path.join(DIR, f), "utf8")), npc: null, struck: new Map(), mate: null, last: null, step: 0, next: 0, busy: 0, idle: 0, down: false, scene: 0, now: new Map(), laid: null }));
const PRAY = { missiles: "PROTECT_FROM_MISSILES", magic: "PROTECT_FROM_MAGIC", melee: "PROTECT_FROM_MELEE" };
let core = null, tick = 0, blow = null, storey = 0; const later = [];          // storey: that of the fight that is being played; "plane" in "place", 0 when it is not said
const plane = (f) => f.d.place.plane ?? 0, on = (f) => { storey = plane(f); }, after = (n, go) => later.push([tick + Math.max(1, n), go, storey]), at = (n, go) => n > 0 ? after(n, go) : go();
const loc = (x, y) => new core.Location(x, y, storey), tileOf = (m) => [m.getLocation().getX(), m.getLocation().getY()], said = new WeakMap(), say = (p, t) => { const q = said.get(p); if (q && q[0] === tick && q[1].has(t)) return; if (!q || q[0] !== tick) said.set(p, [tick, new Set([t])]); else q[1].add(t); p.sendMessage(t); };          // the same line once a tick: a blow of many tiles is many rows
/** What the chat says of a fight. The game's own bosses say nothing of a plain blow and never what became of it; the newer ones give one line in a colour of its own to a special, the older ones shout over their own heads (craft/encounter.md, "The chat").
 * "first": the line of a sign ("tell") only the first time somebody meets it in this visit; "off": never; "on": every time, and after it what became of it. Each visitor chooses with ::tells. What has to be learned once and holds the fight up (the "hand" of "half") is always said. */
const RED = "ff3045", modes = new WeakMap(), met = new WeakMap(), mode = (p) => modes.get(p) ?? module.exports.tells;
function sign(p, text) { if (!text || mode(p) === "off") return; if (mode(p) !== "on") { let M = met.get(p); if (!M) met.set(p, M = new Set()); if (M.has(text)) return; M.add(text); } say(p, `<col=${RED}>${text}</col>`); }
const became = (p, text) => { if (mode(p) === "on") say(p, text); };
function tells(p, to) { if (["on", "off", "first"].includes(to)) modes.set(p, to); say(p, { on: "Every sign of a boss is told in the chat, and what became of it.", off: "The chat says nothing of a boss's signs: watch him.", first: "The chat tells a boss's sign the first time you meet it." }[mode(p)] + " (::tells on, off or first)"); return true; }
const alive = (p) => p && p.getHitpoints() > 0 && p.isRegistered?.() !== false;
const people = () => { const all = []; core.World.getPlayers().forEach((p) => p && all.push(p)); return all; };
const apart = (a, b) => Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]));
const key = (q) => `${q[0]},${q[1]}`, sizes = new Map();

/** Where one may fight. */
/** Beside what is done by hand one is in the fight too, floor or no floor: whoever turned the wheel from its far side was nobody, and he went back to sleep in the open fire. */
const byThing = (f, q) => [f.d.half?.hand, f.d.asleep?.act].some((h) => h?.on !== undefined && (h.face ?? h.at) && Math.max(...(h.face ?? h.at).map((v, i) => Math.abs(q[i] - v))) <= 2);
function onFloor(f, q) { if (byThing(f, q)) return true; const F = f.d.place.floor; if (!Array.isArray(F)) return Math.hypot(q[0] - F.middle[0], q[1] - F.middle[1]) < F.radius; f.tiles ??= new Set(F.map(key)); return f.tiles.has(key(q)); }
/** A visitor on it: the place, and the storey. */
const standsOn = (f, p) => (p.getLocation().getZ?.() ?? plane(f)) === plane(f) && onFloor(f, tileOf(p));
/** From his middle to the middle of a tile. */
const far = (f, q) => { const [x, y] = tileOf(f.npc), n = f.d.boss.size / 2; return Math.hypot(q[0] + .5 - x - n, q[1] + .5 - y - n); };
/** He turns to a tile. The client reckons from the middle of his SOUTH-WEST tile, not from his own: told of a tile two steps off, one of three by three looked 26 degrees past it (the pot poured beside his mug). So he is told of one forty tiles off, the way it lies from his middle. */
const LOOKS = ["south", "west", "north", "east"], looks = (f) => LOOKS.indexOf(f.d.place.looks), mind = (f, p) => f.npc.setMobileInteraction(looks(f) < 0 ? p : null);          // "looks": "south" in "place": he has his back to something and never turns, whoever stands where
function turnTo(f, q) { if (looks(f) >= 0) { const [a, b] = WAYS[looks(f)], [x, y] = tileOf(f.npc); q = [x + 40 * a + (a ? 0 : (f.d.boss.size - 1) / 2), y + 40 * b + (b ? 0 : (f.d.boss.size - 1) / 2)]; } const [x, y] = tileOf(f.npc), m = (f.d.boss.size - 1) / 2, a = q[0] - x - m, b = q[1] - y - m, k = 40 / Math.max(Math.abs(a), Math.abs(b), .5); if (a || b) f.npc.forcePositionToFace(loc(x + Math.round(a * k), y + Math.round(b * k))); }
/** Tiles between his body and one: 1 is beside him, 0 under him. */
const gap = (f, [x, y], q) => Math.max(x - q[0], q[0] - x - f.d.boss.size + 1, y - q[1], q[1] - y - f.d.boss.size + 1, 0);
/** The tile so far before his middle, the way he faces (0 south, 1 west, 2 north, 3 east). */
const WAYS = [[0, -1], [-1, 0], [0, 1], [1, 0], [-1, -1], [-1, 1], [1, 1], [1, -1]], before = (f, turn, n, [x, y] = tileOf(f.npc)) => { const h = f.d.boss.size >> 1, [a, b] = WAYS[turn], m = turn < 4 ? n : Math.round(n * Math.SQRT1_2); return [x + h + a * m, y + h + b * m]; };          // 4 to 7: the corners between, south-west first ("eighths")
const fighting = (f) => people().filter((p) => alive(p) && (p === f.mate || tick - (f.struck.get(p) ?? -99) < 20) && standsOn(f, p));

// ---------------------------------------------------------------- the room: "when"
function scene(f, moment, mark = null) {
  const rows = f.d.when?.[moment]; if (!rows) return; const mine = ++f.scene;
  for (const [cycle, base, id, x, y, shape, turn, laid] of rows) at(Math.round(cycle / 30), () => { if (laid) lay(f, id, mark, mine, shape, turn); else if (f.scene === mine || moment === "death") become(f, base, id, x, y, shape, turn); });
}
/** By place, not by number: equal pieces of a room share one number. */
function become(f, base, id, x, y, shape, turn) { first(f); const at = `${x},${y},${shape}`; const was = f.now.get(at) ?? base; if (was === id) return; f.now.set(at, id); if (was > 0) core.MapObjects?.remove(new core.GameObject(was, loc(x, y), shape, turn, null));          // what the map had there still barred the way: he stood in his own hill and could not take a straight step
  core.ObjectManager.register(new core.GameObject(id, loc(x, y), shape, turn, null), true); }
function lay(f, id, mark, mine, shape, turn) {
  if (!mark || (f.laid?.scene ?? 0) > mine) return; const [w, h] = sizes.get(id) ?? [1, 1]; if (f.laid) core.ObjectManager.deregister(f.laid.object, true);
  f.laid = { scene: mine, object: new core.GameObject(id, loc(mark[0] - (w >> 1), mark[1] - (h >> 1)), shape, turn, null) }; core.ObjectManager.register(f.laid.object, true);
}
/** What changes, as the map has it, written down before anything has: which way round it lies too, for a row only says how the new thing lies. What changes twice goes back to what it was first. */
function first(f) {
  if (f.first) return f.first; f.first = new Map(); for (const rows of Object.values(f.d.when ?? {})) for (const [, base, , x, y, shape, turn, laid] of rows) { const at = `${x},${y},${shape}`; if (!laid && !f.first.has(at)) f.first.set(at, [base, x, y, shape, core.MapObjects?.get?.(base, loc(x, y), null)?.getFace?.() ?? turn]); }
  return f.first;
}
function asItWas(f) { f.scene++; for (const [base, x, y, shape, turn] of first(f).values()) become(f, base, base, x, y, shape, turn); }

// ---------------------------------------------------------------- what a row of a timeline does
function animate(f, name) {
  const c = f.d.boss.clips[name], n = Math.ceil(c.cycles / 30); f.npc.performAnimation(new core.Animation(c.seq)); f.quiet = tick + n; flinch(f, false); after(n, () => { if (tick >= f.quiet) flinch(f, true); });
}
/** Struck in the middle of a clip he does not flinch: it would cut the clip off. */
function flinch(f, may) { const b = f.d.boss; for (const q of b.forms) { const n = q.block ?? b.block; core.NpcDefinition.forId(q.npc).defenceAnim = may && n ? b.clips[n].seq : -1; } }
function onGround(id, [x, y], delay, height) { const g = core.Graphic.delayed(id, delay, height); for (const p of people()) if (apart(tileOf(p), [x, y]) < 48) { p.getPacketSender().sendGraphic(g, loc(x, y)); } }
function inside(outline, turn, x, y) { if (turn > 3) [x, y] = [(x - y) * Math.SQRT1_2, (x + y) * Math.SQRT1_2]; const [a, b] = [[x, y], [-y, x], [-x, -y], [y, -x]][turn & 3]; return outline.every(([u, v], i) => { const [e, h] = outline[(i + 1) % outline.length]; return (e - u) * (b - v) - (h - v) * (a - u) >= 0; }); }
function hurt(f, p, most, least) {
  if (!alive(p) || !(f.npc.getHitpoints() > 0)) return;
  p.getCombat().getHitQueue().addPendingHit(new core.PendingHit(f.npc, p, blow, { delay: 0, damage: Math.floor(least + Math.random() * (most - least + 1)), rollAccuracy: false, bypassProtectionPrayer: true, experience: false }), core.World.getProcessCycle());
}
/** A field: single tiles, as they lie for him facing south from the tile of a mark, turned to where he faces. Those under his body are left out, unless it says "under": true. */
function field(f, run, { field: name, of, under }) {
  const L = Array.isArray(name) ? name : f.d.fields[name], o = new Set(); for (const q of run.marks.get(of) ?? []) for (const [x, y] of L) { const [a, b] = [[x, y], [y, -x], [-x, -y], [-y, x]][run.turn], t = [q.at[0] + a, q.at[1] + b]; if (under || gap(f, tileOf(f.npc), t) > 0) o.add(key(t)); } return o;
}
function hit(f, run, a, where) {
  const near = people().filter((p) => alive(p) && apart(tileOf(p), tileOf(f.npc)) < 24 && (standsOn(f, p) || run.all.includes(p))), marks = run.marks;
  const square = (p) => (marks.get(where.square) ?? []).some((q) => apart(q.at, tileOf(p)) <= where.tiles);
  const shape = (p) => { const [x, y] = tileOf(p); if (where.of === "boss") { const [bx, by] = tileOf(f.npc), n = f.d.boss.size / 2; return inside(where.outline, run.turn, x + .5 - bx - n, y + .5 - by - n); } return (marks.get(where.of) ?? []).some((q) => inside(where.outline, run.turn, x - q.at[0], y - q.at[1])); };
  const caught = where === "target" ? run.targets.filter(alive) : "beside" in where ? run.targets.filter((p) => alive(p) && gap(f, tileOf(f.npc), tileOf(p)) <= where.beside) : near.filter((p) => "between" in where ? between(f, tileOf(p), where.between) : "within" in where ? far(f, tileOf(p)) <= where.within && far(f, tileOf(p)) > (where.beyond ?? -1) : "beyond" in where ? far(f, tileOf(p)) > where.beyond : where.square ? square(p) : where.field ? field(f, run, where).has(key(tileOf(p))) : shape(p));
  for (const p of new Set([...run.all, ...caught])) {
    if (!caught.includes(p)) { if (where !== "target") run.missed.add(p); continue; } run.caught.add(p);
    const prayed = a.pray && (run.prayed.get(p) ?? praying(p, a.pray)); if (prayed) became(p, a.right ?? "Your prayer turns it aside.");
    const most = prayed ? a.answered ?? 0 : a.max; run.hit.push(p); hurt(f, p, most, prayed ? 0 : Math.floor(most * (a.least ?? .4)));
  }
}
const praying = (p, name) => core.PrayerHandler.isActivated(p, core.PrayerHandler[PRAY[name]]);
/** A graphic by its name, as the form he wears has it: "forms": [.., {"graphics": {"ice": "ice-low"}}]. A form that says nothing draws what the row names. */
const picture = (f, name) => f.d.graphics?.[f.worn?.graphics?.[name] ?? name];
function act(f, run, a, r) {
  if (r.by === "friend") { const o = friend(f); if (!o?.npc || o.down) return; if (r.do === "damage") return harm(o, f, r.share, r.least); return act(o, { ...run, targets: [] }, a, { ...r, by: undefined, to: r.to === "friend" ? "friend" : r.to }); }
  const d = f.d, g = picture(f, r.graphic)?.id, delay = r.delay ?? 0, lift = (r.height ?? 0) + (d.place.lift ?? 0);
  if (r.do === "anim") animate(f, r.clip);
  else if (r.do === "say") says(f, r.who, r.text, r.clip);
  else if (r.do === "mark") run.marks.set(r.as, "ahead" in r ? [{ at: before(f, run.turn, r.ahead) }] : run.targets.map((p) => ({ p, at: tileOf(p) })));
  else if (r.do === "pray") for (const p of run.targets) run.prayed.set(p, praying(p, a.pray));
  else if (r.do === "scene" && run.name !== "asleep" && f.awake && d.asleep?.timeline.some((q) => q.scene === r.scene)) return;          // the place woke with him: waking it again would take back what changed twice
  else if (r.do === "scene") scene(f, r.scene, [...run.marks.values()].flat()[0]?.at);
  else if (r.do === "step") pace(f, r.to);
  else if (r.do === "damage" && r.where === "friend") harm(f, friend(f), r.share, r.least);
  else if (r.do === "damage") { if (run.step && !run.landed) { run.landed = true; bus("encounter:lands", { key: d.key, name: run.name, step: run.step, of: d.order.length }); } hit(f, run, a, r.where); if (r.else && !run.caught.size) { const o = friend(f); harm(f, o, r.else.share, r.else.least); harm(o, f, r.else.share, r.else.least); } }          // nobody in the way: what was meant for the other reaches the other
  else if (r.do === "graphic") {
    if (r.at === "boss") f.npc.performGraphic(core.Graphic.delayed(g, delay, r.height ?? 0));
    else if (r.at.boss) { const [x, y] = tileOf(f.npc); onGround(g, [x + r.at.boss[0], y + r.at.boss[1]], delay, lift); }
    else if (r.at.before && f.mate) { const [x, y] = tileOf(f.npc), h = f.d.boss.size >> 1, [a, b] = toMate(f), n = r.at.before / (Math.hypot(a, b) || 1); onGround(g, [x + h + Math.round(a * n), y + h + Math.round(b * n)], delay, lift); }
    else if (r.at === "target" || r.at === "struck") for (const p of r.at === "struck" ? run.hit : run.targets) p.performGraphic(core.Graphic.delayed(g, delay, r.height ?? 0));
    else if (r.at.between !== undefined) { const L = lane(f, r.at.between); L.forEach((q, i) => onGround(picture(f, [].concat(r.graphic)[i % [].concat(r.graphic).length]).id, q, delay + (r.wave ?? 0) * Math.round(far(f, q)), lift)); }
    else if (r.at.field) { let i = 0; for (const t of field(f, run, r.at)) onGround(picture(f, [].concat(r.graphic)[i++ % [].concat(r.graphic).length]).id, t.split(",").map(Number), delay, lift); }
    else for (const q of run.marks.get(r.at) ?? []) onGround(picture(f, r.graphic).turned?.[run.turn] ?? g, q.at, delay, lift);
  } else if (r.do === "projectile") for (const p of r.to === "friend" ? [friend(f)?.npc].filter(Boolean) : run.targets) {
    const [x, y] = tileOf(f.npc), n = d.boss.size / 2 - .5, from = [x + n, y + n], to = r.to === "friend" ? tileOf(p).map((v) => v + friend(f).d.boss.size / 2 - .5) : tileOf(p), dx = to[0] - from[0], dy = to[1] - from[1], long = Math.max(1, Math.hypot(dx, dy)), k = Math.min(r.ahead / 128, long - 1);
    new core.Projectile(loc(Math.round(from[0] + dx / long * k), Math.round(from[1] + dy / long * k)), loc(...to.map(Math.round)), p, g, delay, delay + r.flight, Math.min(255, Math.round(r.up / 4)), Math.round(r.to_up / 4), null).withAngle(r.slope ?? 8).sendProjectile();
  }
}
/** "others": {"dabb": {"npc", "at", "face", "clips"}}: people of ours who are about all the while and take no part in the blows. A row {"do": "say", "who": "dabb" | "boss", "text", "clip"} is a line over his head and a movement. */
function says(f, who, text, clip) { const n = who === "boss" ? f.npc : f.cast?.[who], c = (who === "boss" ? f.d.boss : f.d.others[who]).clips?.[clip]; if (!n) return; if (text) n.forceChat(text); if (clip && who === "boss") animate(f, clip); else if (c) n.performAnimation(new core.Animation(c.seq)); }
function play(f, run, a, rows) {
  const mine = f.run = run, T = new Map(); for (const r of rows) { if (!T.has(r.tick)) T.set(r.tick, []); T.get(r.tick).push(r); }
  for (const [t, L] of T) at(t, () => { if (f.run === mine && (run.dead || !f.down)) { run.missed = new Set(); run.caught = new Set(); for (const r of L) act(f, run, a, r); for (const p of run.missed) if (!run.caught.has(p)) became(p, a.right ?? "It misses you."); } });          // a blow of many tiles is many rows: it missed one only when none of them caught one
}

// ---------------------------------------------------------------- the fight
/** From his middle to the middle of the tile of whom he fights; which of the four ways that is (0 south, 1 west, 2 north, 3 east; 4 to 7 the corners after each); does an attack lie along one of them? */
const toMate = (f) => { const [x, y] = tileOf(f.mate), [bx, by] = tileOf(f.npc), n = f.d.boss.size / 2; return [x + .5 - bx - n, y + .5 - by - n]; }, quarter = (dx, dy) => Math.abs(dx) > Math.abs(dy) ? (dx < 0 ? 1 : 3) : dy < 0 ? 0 : 2;
/** An attack with "eighths": true may lie along the corners too: whoever stands far off on a diagonal is not spared. Its picture is then one he wears ("at": "boss", which turns with him), or has eight in "turned". */
const wayTo = (f, a) => { if (looks(f) >= 0) return looks(f); const [dx, dy] = toMate(f), x = Math.abs(dx), y = Math.abs(dy); return a.eighths && Math.min(x, y) > .4142 * Math.max(x, y) ? 4 + (dx < 0 ? (dy < 0 ? 0 : 1) : dy < 0 ? 3 : 2) : quarter(dx, dy); }, askew = (f, turn) => { if (looks(f) >= 0) return false; const [dx, dy] = toMate(f), [a, b] = WAYS[turn]; return Math.abs(dx * b - dy * a) > .3 * (dx * a + dy * b); };
const points = (a) => a.timeline.some((r) => r.do === "mark" && "ahead" in r || r.where?.outline || r.where?.field);
const share = (f) => f.npc.getHitpoints() / f.d.boss.hitpoints;
function wear(f) { const q = f.d.boss.forms.filter((q) => share(f) <= q.from).at(-1) ?? f.d.boss.forms[0], id = q.npc === f.d.boss.forms[0].npc ? -1 : q.npc; f.worn = q; if (f.npc.getNpcTransformationId() !== id) f.npc.setNpcTransformationId(id); }
/** What other plugins may want to know (EncounterScreens: our own bars and rewards): "encounter:begins" and "encounter:lands" {key, step, of}, "encounter:beat" {key, npc, players, down}, "encounter:anew", "encounter:over" {key, players}. */
let bus = () => {};
/** "above" / "below" (a share of his health): an attack of one form only. Whatever does not belong to him now is left out of the round. */
const ord = (f) => f.alone && f.d.pair?.alone?.order || f.d.order;          // left alone he fights with the other's moves too
const fits = (f, n) => { const a = f.d.attacks[n], s = share(f); if (a.joint && (!(up(friend(f)) && up(f)) || tick - Math.max(f.jointed ?? -99, friend(f).jointed ?? -99) < (f.d.pair.again ?? 25))) return false; return s <= (a.below ?? 1) && s > (a.above ?? -1); };
/** "chance": true: "order" is no round but a bag: each attack comes as often as it is named in it, by lot, as the game's own bosses choose. Never the same special twice running (whatever no prayer answers, or "special": true). */
const special = (f, n) => f.d.attacks[n].special ?? !f.d.attacks[n].pray;
function draw(f, last, off = 0) { const L = ord(f).filter((n) => fits(f, n) && off <= (f.d.attacks[n].reach ?? 99)), Q = L.filter((n) => n !== last || !special(f, n)), R = Q.length ? Q : L; return R[Math.floor(Math.random() * R.length)]; }
const due = (f) => f.d.chance ? (f.line ??= [])[f.step] ??= draw(f, f.line[f.step - 1]) ?? ord(f)[0] : ord(f)[f.step % ord(f).length];
function pass(f) { if (f.d.chance) { if (!fits(f, due(f))) f.line[f.step] = undefined; return; } const O = ord(f); for (let k = 0; k < O.length && !fits(f, O[f.step % O.length]); k++) f.step++; }
function begin(f, all) {
  if (!mayBegin(f)) return; const d = f.d, off = gap(f, tileOf(f.npc), tileOf(f.mate)); if (d.chance && (!fits(f, due(f)) || off > (d.attacks[due(f)].reach ?? 99)) && !(f.line[f.step] = draw(f, f.line[f.step - 1], off))) return;
  let k = 0; const O = ord(f); if (!d.chance) while (k < O.length && (off > (d.attacks[O[(f.step + k) % O.length]].reach ?? 99) || !fits(f, O[(f.step + k) % O.length]))) k++; if (k === O.length) return;
  f.step += k; const name = due(f), a = d.attacks[name]; if (a.joint && joins(f)) f.jointed = tick; if (a.joint && !joins(f)) { if ((f.waits = (f.waits ?? 0) + 1) > 7) { f.waits = 0; f.step++; } return; } f.waits = 0; f.step++;          // the other must stand so that there is something between them: he waits a little, else he leaves it out
  wear(f); bus("encounter:begins", { key: d.key, name, step: f.step, of: d.order.length });                                            // a blow that does not reach that far is left out
  if (a.who === "turn") f.mate = all[(all.indexOf(f.last) + 1) % all.length]; f.last = f.mate;
  const targets = a.who === "each" ? all : [f.mate], turn = f.aim?.turn ?? wayTo(f, a), square = points(a); if (a.joint) return together(f, name, a, all);
  f.npc.setMobileInteraction(null); turnTo(f, square ? before(f, turn, 40) : tileOf(f.mate)); for (const p of all) sign(p, a.tell);
  f.inside = Math.max(-1, ...a.timeline.filter((r) => r.do === "damage" && r.where !== "target" && r.where !== "friend" && !("beside" in r.where)).map((r) => tick + r.tick));
  f.busy = f.quiet = tick + a.ticks; f.next = f.busy + (d.late && share(f) <= d.late.from ? d.late.rest : d.rest); clock(f); play(f, { name, step: f.step, all, targets, turn, marks: new Map(), prayed: new Map(), hit: [], dead: false }, a, a.timeline);
}
/** He stays with one for a round, then takes whoever else has struck him; at once when his own is gone. */
function choose(f, all) { if (!all.includes(f.mate)) f.mate = all[0] ?? null; else if (f.step % ord(f).length === 0 && all.length > 1 && f.round !== f.step) f.mate = all[(all.indexOf(f.mate) + 1) % all.length]; f.round = f.step; }
/** How far whoever he fights stands from the tile that lies so many before him, whichever way he faces: 0 is square before him. */
const short = (f, { to, before: n }, q) => Math.min(...[0, 1, 2, 3].map((w) => { const t = before(f, w, n, q); return apart(t, to) + Math.hypot(t[0] - to[0], t[1] - to[1]) / 100; }));
/** The first step of the shortest way, on the places he may stand on and never over whom he fights, to one from which they stand square before him; null when there is none within six. */
function roundTo(f, goal) {
  const from = tileOf(f.npc), seen = new Set([key(from)]); let edge = [[from, null]]; f.stands ??= new Set(f.d.place.stands.map(key));
  for (let n = 0; n < 6 && edge.length; n++) {
    const next = []; for (const [[x, y], first] of edge) for (const [a, b] of [[0, 1], [0, -1], [1, 0], [-1, 0], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      const q = [x + a, y + b]; if (seen.has(key(q)) || !f.stands.has(key(q)) || !roomBy(f, q) || gap(f, q, goal.to) < 1) continue; seen.add(key(q)); const way = first ?? [a, b]; if (short(f, goal, q) < 1) return way; next.push([q, way]);
    } edge = next;
  } return null;
}
/** The step that brings him nearest, on the places he may stand on; only when he "walks". */
function walk(f, goal) {
  const [x, y] = tileOf(f.npc); f.stands ??= new Set(f.d.place.stands.map(key)); const gain = (q) => goal.home ? apart(q, goal.home) : Math.abs(gap(f, q, goal.to) - 1) + Math.hypot(q[0] - goal.to[0], q[1] - goal.to[1]) / 100; let best = [gain([x, y]), 0, 0];
  for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) if (f.stands.has(key([x + a, y + b])) && roomBy(f, [x + a, y + b]) && gain([x + a, y + b]) < best[0] - 1e-6) best = [gain([x + a, y + b]), a, b];
  if (best[1] || best[2]) { f.npc.getMovementQueue().walkStep(best[1], best[2]); return true; } return false;
}
/** "hand" in "half": {"on": an object of the room, "verb", "seq", "ticks", "tell", "again", "early", "then", "sound"}: the second half of him is the visitors' own doing. His health stops just above the half ("tell" says why, "again" is said
 * every fifteen ticks) until somebody does that to it; it takes him in the middle of whatever he is at. "early": what is read by whoever tries it before he is so far. "scene": a moment of "when" as he closes (the thing glows, shakes: here!);
 * "opens": a moment of "when" as it is done, "ticks" before he changes: the client needs up to a second to show it. "arrow": n: the game's own yellow arrow hangs over it meanwhile, n * 2 units up (64 is a tile). As it is done he leaves what he is at and turns round to whoever does it. */
const lowest = (f) => Math.floor(f.d.boss.hitpoints * (f.d.half.from ?? f.d.boss.forms[1]?.from ?? .5)) + 1;
/** Until then nothing brings him lower, not the blows of many visitors in one tick: he would die in his first form, and the server takes no death back. */
function firm(f, npc) { if (!f.d.half?.hand || !npc.setHitpoints) return; const set = npc.setHitpoints; npc.setHitpoints = function (n) { return set.call(this, f.npc === npc && !f.changed && !f.free ? Math.max(n, lowest(f)) : n); }; }
function arrow(f, all) {
  const h = f.d.half?.hand; if (h?.arrow === undefined) return; const now = f.ripe && !f.changed && f.opened === undefined; f.shown ??= new Set();
  for (const p of all) if (now && !f.shown.has(p)) { f.shown.add(p); p.getPacketSender().sendPositionalHint(loc(...(h.face ?? h.at)), 2, h.arrow); }
  for (const p of [...f.shown]) if (!now || !all.includes(p)) { f.shown.delete(p); if (p.isRegistered?.() !== false) p.getPacketSender().clearHintArrow(); }
}
function holds(f, all) {
  const h = f.d.half?.hand; if (!h || f.changed) return false; const low = lowest(f);
  if (f.npc.getHitpoints() < low) f.npc.setHitpoints(low);
  if (f.npc.getHitpoints() <= low && !f.ripe) { f.ripe = true; f.told = tick + 15; if (h.scene) scene(f, h.scene); if (h.tell) for (const p of all) say(p, `<col=${RED}>${h.tell}</col>`); arrow(f, all); }
  if (f.ripe && f.opened === undefined && h.again && tick >= f.told) { f.told = tick + 15; for (const p of all) say(p, `<col=${RED}>${h.again}</col>`); }
  if (!f.ripe || !all.length || !(tick >= f.opened)) return false; f.opened = undefined; f.run = null; f.busy = 0; f.aim = null; f.free = true; f.npc.setHitpoints(low - 1); choose(f, all); if (all.includes(f.turner)) f.mate = f.turner; return change(f, all);
}
/** The thing itself and what it looks like once he has closed. */
const inHand = (f) => { const h = f.d.half.hand; return [...new Set([h.on, ...(f.d.when?.[h.scene] ?? []).filter((r) => r[1] === h.on).map((r) => r[2])])]; };
function opens(f, p) {
  const h = f.d.half.hand; if (!alive(p)) return true; if (!f.npc || f.down || f.d.asleep && !f.awake || !f.changed && !f.ripe) { say(p, h.early ?? "Not yet."); return true; } if (f.changed || f.opened !== undefined) return true;
  f.opened = tick + (h.ticks ?? 2); f.turner = p; f.run = f.aim = null; f.busy = f.quiet = f.opened; f.npc.performAnimation(new core.Animation(-1)); mind(f, f.mate = p); f.struck.set(p, tick);          // his clip is stopped, or this client would not turn him
  p.getMovementQueue().reset(); if (h.face) p.setPositionToFace?.(loc(...h.face)); p.performAnimation(new core.Animation(h.seq)); if (h.opens) scene(f, h.opens); if (h.sound) p.getPacketSender().sendSoundEffect(h.sound[0], 1, h.sound[1] ?? 0); if (h.then) say(p, h.then); return true;
}
/** The change to his second form, once: "half": {"clip", "ticks", "timeline"}. Between two attacks he wears it and plays the clip, and strikes nobody meanwhile; "wears": so many ticks later he is seen in it. A file without it changes him in silence, as ever. */
function change(f, all) {
  const h = f.d.half; if (!h || f.changed || share(f) > (h.from ?? f.d.boss.forms[1]?.from ?? .5)) return false; f.changed = true; const lead = h.turns ? 1 : 0; if (lead) f.npc.performAnimation(new core.Animation(-1)); if (h.wears) after(h.wears + lead, () => { if (f.changed && !f.down) { wear(f); if (f.mate) turnTo(f, tileOf(f.mate)); } }); else wear(f); f.npc.setMobileInteraction(null); turnTo(f, tileOf(f.mate));          // else the server turns him the way he stood at first, his back to them
 
  f.busy = f.quiet = tick + h.ticks + lead; f.next = f.busy + 1; f.aim = null; for (const p of all) sign(p, h.tell);
  play(f, { name: "half", all, targets: [f.mate], turn: quarter(...toMate(f)), marks: new Map(), prayed: new Map(), hit: [], dead: false }, {}, [...(h.clip ? [{ tick: 0, do: "anim", clip: h.clip }] : []), ...(h.timeline ?? [])].map((r) => ({ ...r, tick: r.tick + lead })));          // "turns": this client turns nobody while a clip plays: he looks round for one tick first
  return true;
}
function die(f) {
  if (f.down) return; const d = f.d; if (d.pair) falls(f); const D = d.boss.clips[d.boss.death].seq; bus("encounter:over", { key: d.key, players: [...f.struck].filter(([p, t]) => tick - t < 100 && p.isRegistered?.() !== false).map((q) => q[0]) }); f.down = true; f.mate = null; f.scene++; const worn = f.npc.getCurrentDefinition?.() ?? f.npc.getDefinition?.(); if (worn) worn.deathAnim = D; f.npc.performAnimation(new core.Animation(-1));          // the form he wears dies with the SAME clip, or the client sees two and begins again a tick later
  after(1, () => { f.npc.performAnimation(new core.Animation(D)); play(f, { all: [], targets: [], marks: new Map(), prayed: new Map(), hit: [], turn: 0, dead: true }, {}, d.death.timeline ?? []); }); after(d.respawn - 1, () => asItWas(f));
}
/** He sleeps as part of the place until somebody stands on the floor of the fight. "asleep": {"npc": what stands there meanwhile (nothing to be seen), "ticks", "timeline"}: he takes his own form and
 * plays it once; "when" says what the place does. When all have left, or he stands again after his death, he sleeps again. */
/** "flock": [[npc, x, y], ..]: creatures of the game that are about while he sleeps (the sheep, which the server lets one shear) and gone when he stands up. */
let host = null;
function flock(f, there) {
  const L = f.d.asleep?.flock; if (!L || !host) return; f.flock ??= [];
  if (there && !f.flock.length) f.flock = L.map(([id, x, y]) => host.spawnNpc({ id, x, y, z: storey, wanderRadius: 0 })); else if (!there && f.flock.length) for (const n of f.flock.splice(0)) core.World.getRemoveNPCQueue().push(n);
}
/** "act" with "on" (an object of the room, "verb": what one does with it): he sleeps on, whoever stands beside him, until somebody does that to it. "needs": {"item", "say"}: with this in the pack or in the hand. */
function touched(f, p) {
  const z = f.d.asleep, a = z.act; if (f.awake || f.down || f.roused !== undefined || !alive(p)) return true;
  if (a.needs && !p.getInventory().contains(a.needs.item) && !p.getEquipment().contains(a.needs.item)) { say(p, a.needs.say); return true; }
  const n = d_size(f), [x, y] = d0(f); f.roused = tick + a.ticks; f.shearer = p; if (a.opens) after(a.wait ?? 0, () => scene(f, a.opens)); p.getMovementQueue().reset(); p.setPositionToFace?.(loc(...(a.face ?? [x + n, y + n]))); p.performAnimation(new core.Animation(a.seq)); if (a.sound) p.getPacketSender().sendSoundEffect(a.sound[0], 1, a.sound[1] ?? 0); if (a.tell) say(p, a.tell); return true;
}
/** "talk" in "asleep": {"with": one of the "others", "lines": [{"by": "dabb" | "you", "text", "mood", "scene", "clip"}, ..]}: he is not there until somebody has heard it to the end; each line waits for their "Click here to continue", and may change the
 * room as it is said ("scene", a moment of "when") and move the teller ("clip"). Whoever walks away in the middle has heard nothing: the room goes back to what it was. */
function talk(f, p) {
  const z = f.d.asleep, T = z?.talk; if (!T || f.awake || f.down || f.roused !== undefined || !alive(p)) return false; const who = f.d.others[T.with], n = f.cast?.[T.with]; if (f.hears && f.hears.p !== p) { say(p, T.busy ?? "He is telling it to somebody else."); return true; }
  const mine = {}, chain = new core.DialogueChainBuilder(); let i = 0; asItWas(f); f.hears = { p, mine }; p.getMovementQueue().reset(); n.setMobileInteraction?.(null); p.setPositionToFace?.(loc(...who.at));
  const go = (what) => chain.add(new core.ActionDialogue(i++, { execute() { guard(what); p.getDialogueManager().advance(); } }));
  for (const L of T.lines) { if (L.scene || L.clip) go(() => { if (L.scene) scene(f, L.scene); if (L.clip) says(f, T.with, null, L.clip); }); chain.add(L.by === "you" ? new core.PlayerDialogue(i++, L.text, L.mood) : new core.NpcDialogue(i++, who.npc, L.text, who.name, L.mood)); }
  chain.add(new core.ActionDialogue(i++, { execute() { if (f.hears?.mine === mine) { f.hears = null; f.shearer = p; f.roused = tick; } p.getDialogueManager().reset(); p.getPacketSender().sendInterfaceRemoval(); } })); p.getDialogueManager().startDialogues(chain, mine); return true;
}
/** Walked off, struck dead or gone: the story was not heard. */
function listens(f) { const h = f.hears; if (h && (!alive(h.p) || h.p.getDialogueManager().getOwner() !== h.mine)) { f.hears = null; asItWas(f); } }
const byHand = (z) => z.talk !== undefined || z.act?.on !== undefined;
const d0 = (f) => f.d.place.spawn, d_size = (f) => f.d.boss.size >> 1;
function sleeps(f) {
  const z = f.d.asleep; if (!z || f.awake || f.down) return false; flock(f, true); listens(f); if (tick % 5 === 0) turnTo(f, z.face ?? f.d.place.arrive);          // whoever comes in later is shown him the way the server first stood him, and the pot would pour past his mug
  if (byHand(z) && !(tick >= f.roused)) { if (f.npc.getNpcTransformationId() !== z.npc) f.npc.setNpcTransformationId(z.npc); return true; }
  const p = byHand(z) ? f.shearer : people().find((q) => alive(q) && standsOn(f, q) && gap(f, d0(f), tileOf(q)) >= (z.clear ?? 1) && gap(f, d0(f), tileOf(q)) <= (z.near ?? 99));          // "near": he sleeps on while they keep farther off than that
           // "clear": so many tiles from where he will stand, or he gets up through them
  if (!p) { f.roused = undefined; if (f.npc.getNpcTransformationId() !== z.npc) f.npc.setNpcTransformationId(z.npc); return true; }
  // "act": what the visitor does to him before he knows it: they turn to him and play it, once, and he sleeps on for so many ticks. It makes his getting up THEIR doing (they set the shears to the hill)
  if (z.act && z.act.on === undefined && f.roused === undefined) { const n = d_size(f), [x, y] = d0(f); f.roused = tick + z.act.ticks; p.getMovementQueue().reset(); p.forcePositionToFace?.(loc(x + n, y + n)); p.performAnimation(new core.Animation(z.act.seq)); if (z.act.tell) say(p, z.act.tell); }
  if (z.act && !z.talk && tick < f.roused) { if (f.npc.getNpcTransformationId() !== z.npc) f.npc.setNpcTransformationId(z.npc); return true; }
  f.roused = undefined; if (z.act?.then) sign(p, z.act.then);
  flock(f, false); f.awake = true; f.worn = null; if (z.wears) after(z.wears, () => { if (f.awake && !f.down) { f.npc.setNpcTransformationId(-1); if (f.mate) turnTo(f, tileOf(f.mate)); } }); else f.npc.setNpcTransformationId(-1); if (z.face) turnTo(f, z.face); f.mate = p; f.struck.set(p, tick); f.idle = tick;          // a new form stands the way he stood at first unless he is told again in the same tick
  f.busy = tick + z.ticks; f.next = f.busy + 1; f.peace = tick + (z.peace?.ticks ?? 0); play(f, { name: "asleep", all: [p], targets: [p], turn: 0, marks: new Map(), prayed: new Map(), hit: [], dead: false }, {}, z.timeline); return true;          // struck: whoever woke him is in the fight; one step on a tile that is no floor (the teller's own) lost him his only visitor, and he went back to sleep
}
function beat(f) {
  if (!f.npc) return; const d = f.d; if (d.heard?.length) for (const p of people()) if (!(f.warm ??= new WeakSet()).has(p) && apart(tileOf(p), d.place.spawn) < 40) {                // a sound asked for the first time comes a third of a second late: once each, where nobody hears it
    f.warm.add(p); const [x, y] = tileOf(p); for (const id of d.heard) p.getPacketSender().sendAreaSound(id, x + 2, y + 2, 0, 1, 0, 1, 0); }
  if (f.d.half?.hand) arrow(f, f.down ? [] : fighting(f));
  if (!f.down && !(f.npc.getHitpoints() > 0)) { die(f); return; }
  if (f.down) {                                                             // the server puts another body in his place when he stands again
    let next = null; core.World.getNpcs().forEach((n) => { if (n && n !== f.npc && n.getHitpoints() > 0 && n.getRealId() === d.boss.forms[0].npc) next = n; }); if (!next) return; keep(f.npc = next, d); firm(f, next); f.down = false; turnTo(f, d.asleep?.face ?? d.place.arrive);
    f.awake = f.changed = f.ripe = f.free = f.alone = f.enough = false; f.opened = undefined; f.run = null; f.struck.clear(); f.out = !!(d.pair && at_war(friend(f))); f.jointed = undefined; f.line = null; f.step = f.next = f.busy = 0; bus("encounter:anew", { key: d.key }); asItWas(f); f.worn = null; f.npc.setNpcTransformationId(-1); f.npc.setHitpoints(d.boss.hitpoints); }
  if (sleeps(f)) return; under(f); const all = fighting(f); if (holds(f, all)) return; if (d.pair && beside(f, all)) return;
  if (all.length) f.idle = tick;
  if (!all.length) {
    f.mate = null; if (tick < f.busy || tick - f.idle < 10) return; f.npc.setMobileInteraction(null); if (d.place.walks && walk(f, { home: d.place.spawn })) return;
    if (f.step || f.changed || f.d.asleep && f.awake) { f.step = 0; f.line = null; f.awake = f.changed = f.ripe = f.free = f.alone = f.enough = false; f.opened = undefined; f.run = null; bus("encounter:anew", { key: d.key }); asItWas(f); f.npc.setHitpoints(d.boss.hitpoints); wear(f); turnTo(f, d.asleep?.face ?? d.place.arrive); } return;
  }
  // his clip is over before his attack is: he looks at whom he fights again
  if (tick < f.busy) { if (tick >= f.quiet && f.mate) mind(f, f.mate); return; } choose(f, all); if (change(f, all)) return; pass(f); mind(f, f.mate); const next = d.attacks[due(f)];
  if (next.before && d.place.walks) {                                       // he must stand so that it falls on them: up to eight steps, else he leaves it out
    if (tick < f.next) return; const goal = { to: tileOf(f.mate), before: next.before };
    const hold = () => { f.mate.getCombat().reset(); f.mate.getMovementQueue().reset(); }, off = short(f, goal, tileOf(f.npc)) >= 1, way = off && (f.steps ?? 0) < 8 && roundTo(f, goal);          // held: their own attack would follow him at once, out of his hands
    if (way) { f.npc.getMovementQueue().walkStep(...way); f.steps = (f.steps ?? 0) + 1; f.turned = 0; hold(); return; }
    if (!off && f.steps && !f.turned) { f.turned = tick + 2; hold(); const [x, y] = goal.to; f.npc.setMobileInteraction(null); turnTo(f, [x, y]); return; }                      // this client turns nobody who walks or plays a clip: after a step he turns first
    if (!off && tick < f.turned) { f.npc.setMobileInteraction(null); return; }
    f.steps = f.turned = 0; if (!off) begin(f, all); else f.step++; return;
  }
  // a place he may stand on can still be closed to a step (a rock's edge): refused three times he fights from where he is, or he would try it for ever and never strike again
  const here = key(tileOf(f.npc)); if (here !== f.from) f.refused = 0;
  if (d.place.walks && !next.stays && gap(f, tileOf(f.npc), tileOf(f.mate)) !== 1 && (f.refused ?? 0) < 3 && walk(f, { to: tileOf(f.mate) })) { f.refused = here === f.from ? f.refused + 1 : 0; f.from = here; f.trod = tick; if (!next.afar) return; }
  if (tick < f.next) return;
  if (d.place.turns && tick - (f.trod ?? -9) < 3 && (f.held = (f.held ?? 0) + 1) < 5) return; f.held = 0;          // "turns": after a step he looks at them for two ticks before he begins, or he strikes the way he walked; whoever keeps him running is not spared for it
  if (f.aim) { if (tick < f.aim.until) { f.npc.setMobileInteraction(null); return; } begin(f, all); f.aim = null; return; }
  if (points(next) && !(gap(f, tileOf(f.npc), tileOf(f.mate)) > (next.reach ?? 99))) {      // this client turns nobody while a clip plays: when they do not stand straight before him he turns first, and begins two ticks later the way he turned
    const turn = wayTo(f, next); if (askew(f, turn)) { f.aim = { turn, until: tick + 2 }; f.npc.setMobileInteraction(null); turnTo(f, before(f, turn, 40)); return; }
  }
  begin(f, all);
}
// ---------------------------------------------------------------- "pair": two encounters that know of each other
/** "pair" stands in both files: {"with": the other's key, "first", "help", "enough", "alone", "duel", "says"} (the form: osrskit/encounter.py). Nobody about: they fight each other for ever ("duel"). Whoever strikes ONE is struck at once ("first") and then has
 * the other's help, till the one they fight has so little left as "enough" says. Whoever strikes BOTH has both against them, by turns and never at once: one clock for the two ("rest" of whoever strikes counts for both). An attack with "joint": true is done by both
 * at the same time, at each other: {"between": w} is every tile whose middle lies so near the line from the one to the other. */
const friend = (f) => f.d.pair ? (f.mateOf ??= fights.find((q) => (q.d.key ?? q.d.name) === f.d.pair.with)) : null, middle = (f) => tileOf(f.npc).map((v) => v + f.d.boss.size / 2);
const up = (f) => !!f?.npc && !f.down && !f.out && f.npc.getHitpoints() > 0, at_war = (f) => up(f) && f.against === true && fighting(f).length > 0;
/** How far a point lies from the line between their two middles; behind either of them it is far away. */
function offLine(f, q) { const [ax, ay] = middle(f), [bx, by] = middle(friend(f)), dx = bx - ax, dy = by - ay, t = ((q[0] - ax) * dx + (q[1] - ay) * dy) / (dx * dx + dy * dy || 1); return t < 0 || t > 1 ? 99 : Math.hypot(q[0] - ax - dx * t, q[1] - ay - dy * t); }          // behind either of them nobody is between
const between = (f, [x, y], w) => offLine(f, [x + .5, y + .5]) <= w;
function lane(f, w) { const o = friend(f), A = tileOf(f.npc), B = tileOf(o.npc), L = []; for (let x = Math.min(A[0], B[0]) - 3; x <= Math.max(A[0], B[0]) + 4; x++) for (let y = Math.min(A[1], B[1]) - 3; y <= Math.max(A[1], B[1]) + 4; y++) if (between(f, [x, y], w) && gap(f, A, [x, y]) > 0 && gap(o, B, [x, y]) > 0 && onFloor(f, [x, y])) L.push([x, y]); return L.sort((p, q) => far(f, p) - far(f, q)); }
const wide = (f) => { const [a, b] = middle(f), [c, d] = middle(friend(f)); return Math.hypot(a - c, b - d); };
const joins = (f) => { const o = friend(f); return up(o) && up(f) && wide(f) >= (f.d.pair.apart?.[0] ?? 3.9) && wide(f) <= (f.d.pair.apart?.[1] ?? 12) && tick >= o.busy; };
const roomBy = (f, q) => { const o = friend(f); if (!o?.npc || o.down) return true; const b = tileOf(o.npc), n = o.d.boss.size; return Math.max(b[0] - q[0] - f.d.boss.size + 1, q[0] - b[0] - n + 1, b[1] - q[1] - f.d.boss.size + 1, q[1] - b[1] - n + 1) > 1; };          // a tile stays free between the two
/** Whose turn it is. */
const acting = (o) => up(o) && (fighting(o).length > 0 || !o.enough && !!friend(o) && fighting(friend(o)).length > 0);
function mayBegin(f) { const o = friend(f); if (!o) return true; const c = f.clock ?? o.clock ?? { until: 0 }; f.clock = o.clock = c; return tick >= c.until && (c.last !== f || !acting(o) || tick >= c.until + 2); }
function clock(f) { if (f.clock) { f.clock.until = f.next; f.clock.last = f; } }
/** What reaches him from the other: never his last. */
function harm(f, o, part, least = .1) { if (!up(o) || !f?.npc) return; const most = o.d.boss.hitpoints, n = Math.min(Math.round(most * part), Math.floor(o.npc.getHitpoints() - most * least)); if (n > 0) o.npc.getCombat().getHitQueue().addPendingHit(new core.PendingHit(f.npc, o.npc, blow, { delay: 0, damage: n, rollAccuracy: false, bypassProtectionPrayer: true, experience: false }), core.World.getProcessCycle()); }
function faces(f, o) { f.npc.setMobileInteraction(null); turnTo(f, middle(o).map((v) => v - .5)); }
/** Both look away from whoever stands there, at each other. The clips begin a tick later: this client turns nobody while one plays. */
function together(f, name, a, all) {
  const o = friend(f); faces(f, o); faces(o, f); for (const p of all) sign(p, a.tell); f.inside = o.inside = Math.max(-1, ...a.timeline.filter((r) => r.do === "damage").map((r) => tick + r.tick)); f.aim = o.aim = o.run = null;
  f.busy = f.quiet = o.busy = o.quiet = tick + a.ticks; f.next = o.next = f.busy + f.d.rest; clock(f); play(f, { name, step: f.step, all: [...new Set([...all, ...fighting(o)])], targets: [], turn: 0, marks: new Map(), prayed: new Map(), hit: [], dead: false, missed: new Set(), caught: new Set() }, a, a.timeline);
}
function pace(f, to) { const [x, y] = tileOf(f.npc), a = Math.sign(to[0] - x), b = Math.sign(to[1] - y); if (a || b) f.npc.getMovementQueue().walkStep(a, b); }
/** The one who is not beside the visitor goes round until the visitor is between the two. */
function flank(f, p) {
  const o = friend(f), [x, y] = tileOf(f.npc), q = tileOf(p).map((v) => v + .5), n = f.d.boss.size / 2, [bx, by] = middle(o); f.stands ??= new Set(f.d.place.stands.map(key));
  const cost = ([a, b]) => { const cx = a + n, cy = b + n, dx = bx - cx, dy = by - cy, D = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((q[0] - cx) * dx + (q[1] - cy) * dy) / D)), off = Math.hypot(q[0] - cx - dx * t, q[1] - cy - dy * t), d = Math.sqrt(D); return 1.2 * off + Math.max(0, 5 - d) + .5 * Math.max(0, d - 8) + 2 * Math.max(0, 2.5 - Math.hypot(q[0] - cx, q[1] - cy)); };
  let best = [cost([x, y]) - .35, 0, 0]; for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) { const w = [x + a, y + b]; if (f.stands.has(key(w)) && roomBy(f, w) && cost(w) < best[0]) best = [cost(w), a, b]; }
  if (!best[1] && !best[2]) return false; f.npc.getMovementQueue().walkStep(best[1], best[2]); f.trod = tick; return true;
}
const calls = (f, text, clip) => { if (text) f.npc.forceChat(text); if (clip) animate(f, clip); };
/** What he does this tick when it is not simply his own fight. True: nothing more. */
function beside(f, all) {
  const P = f.d.pair, o = friend(f); if (!o?.npc) return false; const theirs = up(o) ? fighting(o) : [];
  if (f.out) { f.mate = null; if (!at_war(o) && tick > (f.rises ??= tick + 3)) { f.out = false; f.rises = undefined; f.npc.performAnimation(new core.Animation(-1)); } else if (tick % 8 === 1 && P.kneels) animate(f, P.kneels); return true; }
  if (all.length) {
    if (theirs.length && !f.against) { f.against = o.against = true; if (!f.alone) for (const [a, w] of [[o, "both"], [f, null]]) calls(a, w && a.d.pair.says?.[w]); }
    if (f.duelling || o.duelling) { f.duelling = o.duelling = false; f.run = o.run = null; for (const q of [f, o]) { q.npc.performAnimation(new core.Animation(-1)); q.busy = q.quiet = tick; }          // struck in the middle of their own fight
      f.mate = all[0]; calls(f, P.says?.first); calls(o, o.d.pair.says?.other); if (P.first) { f.firstly = P.first; f.step = Math.max(0, ord(f).indexOf(P.first)); f.line = null; f.next = tick + 1; } }
    if (o.down && f.against && !f.alone && o.fellWith && tick >= f.busy) { f.alone = true; f.step = 0; f.line = null; const A = P.alone ?? {}; f.npc.setMobileInteraction(null); faces(f, o); f.busy = f.quiet = tick + (A.ticks ?? 4); f.next = f.busy + 1; f.run = null; calls(f, A.say, A.clip); if (A.npc) after(A.wears ?? 1, () => { if (up(f)) f.npc.setNpcTransformationId(A.npc); }); return true; }
    if (theirs.length && tick >= f.busy && f.mate && !f.aim) { const next = f.d.attacks[due(f)], beat_ = f.clock?.last === f || tick < (f.clock?.until ?? 0); if (beat_ && next.reach === undefined && f.d.place.walks) { mind(f, f.mate); flank(f, f.mate); return true; } }          // the other's turn: he goes round
    return false;
  }
  if (theirs.length && !f.against) {                                          // the other one is fought: he helps against him
    f.idle = tick; f.mate = null; const p = theirs[0]; if (f.duelling) return true; if (tick < f.busy) return true;
    if (!f.enough && share(o) <= (P.enough?.from ?? 0)) { f.enough = true; f.run = null; f.busy = tick + (P.enough.ticks ?? 3); faces(f, o); calls(f, P.enough.say, P.enough.clip); return true; }
    if (f.enough) { mind(f, null); if (tick % 6 === 0) faces(f, o); return true; }
    if (flank(f, p)) return true; f.npc.setMobileInteraction(o.npc); const a = f.d.attacks[P.help]; if (!a || tick < f.next || share(o) >= .999 || !mayBegin(f)) return true;
    faces(f, o); f.busy = f.quiet = tick + a.ticks; f.next = f.busy + f.d.rest; clock(f); play(f, { name: P.help, all: [], targets: [], turn: 0, marks: new Map(), prayed: new Map(), hit: [], dead: false }, a, a.timeline); return true;
  }
  if (theirs.length) { f.idle = tick; if (tick < f.busy) return true; return !!f.mate && false; }
  if (tick < f.busy || tick < o.busy || tick - Math.max(f.idle, o.idle) < 10 || !up(o)) return false;
  // nobody is about: they are at it, as ever
  if (f.step || o.step || f.against || f.alone || o.alone) return f.against = o.against = false, f.enough = o.enough = false, false;
  f.enough = o.enough = false; const home = (q) => apart(tileOf(q.npc), q.d.place.spawn) < 1; if (!f.duelling && !home(f)) { f.npc.setMobileInteraction(null); walk(f, { home: f.d.place.spawn }); return true; } if (!home(o) && !f.duelling) return true;
  if (!P.duel) { return true; } if (tick < (f.round2 ?? 0)) return true;
  f.duelling = o.duelling = true; f.round2 = tick + P.duel.ticks; faces(f, o); faces(o, f); play(f, { name: "duel", all: [], targets: [], turn: 0, marks: new Map(), prayed: new Map(), hit: [], dead: false }, {}, P.duel.timeline); return true;
}
/** One of them is beaten. Whoever had fought both has the other alone from now on; whoever had help hears what the helper says. */
function falls(f) { const o = friend(f); f.fellWith = f.against === true; f.out = false; f.alone = false; if (o && up(o) && !f.against) after(3, () => { if (up(o)) { faces(o, f); calls(o, o.d.pair.says?.fallen); } }); if (o?.run?.name && f.d.attacks[o.run.name]?.joint) o.run = null;
  bus("encounter:pair", { key: f.d.key, both: f.against === true, last: !up(o), players: [...f.struck.keys()] }); if (!up(o)) { f.against = false; if (o) o.against = o.alone = false; } }
function round() { tick++; for (const q of later.splice(0)) if (q[0] <= tick) { storey = q[2]; guard(q[1]); } else later.push(q); for (const f of fights) { on(f); guard(() => beat(f)); if (f.npc && (f.d.bar || f.d.reward)) bus("encounter:beat", { key: f.d.key, npc: f.npc, down: f.down, players: f.down ? [] : fighting(f) }); } }
function guard(go) { try { go(); } catch (e) { console.error("[encounter]", e); } }

/** The visitor walks to the nearest ground from which he can be struck, and strikes. */
function comeOut(f, p) {
  if (tick < ((f.called ??= new WeakMap()).get(p) ?? 0)) return; f.called.set(p, tick + 3); const [x, y] = tileOf(p); let best = null;
  for (let a = -12; a <= 12; a++) for (let b = -12; b <= 12; b++) { const q = [x + a, y + b], n = Math.hypot(a, b); if ((!best || n < best[0]) && onFloor(f, q) && gap(f, tileOf(f.npc), q) > 0) best = [n, q]; }
  if (!best) return; core.PathFinder.calculateWalkRoute(p, ...best[1]); let left = 14;
  const there = () => { if (key(tileOf(p)) === key(best[1])) { if (f.npc.getHitpoints() > 0) p.getCombat().attack(f.npc); } else if (--left && alive(p)) { f.called.set(p, tick + 2); after(1, there); } }; after(1, there);
}
/** Who strikes him is in the fight. From outside the floor nobody strikes; from under him the server lets nobody (it would send HIM aside): both walk first. */
/** "peace" in "asleep": {"ticks": 12, "say": "Let him finish his tea."}: so long after he was woken nobody strikes him, and whoever tries reads that. */
function atPeace(f, p) {
  if (!(tick < f.peace)) return false; if (!(tick < (f.hushed ??= new WeakMap()).get(p))) { f.hushed.set(p, tick + 5); say(p, f.d.asleep.peace.say ?? "Not yet."); } p.getCombat?.().reset?.(); return true;
}
function mayStrike(event) {
  const f = event.attacker?.isPlayer?.() && event.target?.isNpc?.() && fights.find((q) => q.npc && q.npc === (event.target.getAsNpc?.() ?? event.target)); if (!f) return; const p = event.attacker.getAsPlayer();
  if (atPeace(f, p)) { event.allow = false; return; } if (f.out) { event.allow = false; p.getCombat?.().reset?.(); if (f.d.pair.out) say(p, f.d.pair.out); return; }
  on(f); if (standsOn(f, p)) { f.struck.set(p, tick); event.allow = true; } else { event.allow = false; after(1, () => comeOut(f, p)); }
}
const under = (f) => { for (const p of people()) if (alive(p) && p.getCombat().getTarget?.() === f.npc && gap(f, tileOf(f.npc), tileOf(p)) < 1) { if (tick <= (f.inside ?? -1)) p.getCombat().reset(); else comeOut(f, p); } };          // while a blow on the ground is still to come nobody is brought out from under him: it may be the one dry place, or the way out leads into it
/** Without this the server lets go of whom he faces when they are a few tiles from his SOUTH-WEST corner, and turns him back as he stood at first: a large one then looks away between two blows. */
function keep(npc, d) { npc.setFlag?.("interaction:keep", true); if (d?.place.walks) npc.setFlag?.("movement:ignore-clipping", true); }          // his own places say where he can stand: a tuft of grass, the bank he lay in, his own hill refused him every step (99 attacks of the Toothwalker and 54 of the Old Crossing were all from one spot)
function open(api) {
  host = api;
  for (const f of fights) {
    on(f); const { boss: b, place } = f.d; for (const q of b.forms) Object.assign(core.NpcDefinition.forId(q.npc), { hitpoints: b.hitpoints, combatLevel: b.level ?? 100, fightsBack: false, attackAnim: -1, deathAnim: b.clips[b.death].seq, deathTicks: f.d.death.ticks + 2, respawn: Math.max(1, f.d.respawn - f.d.death.ticks - 2) });
    flinch(f, true); f.npc = api.spawnNpc({ id: b.forms[0].npc, x: place.spawn[0], y: place.spawn[1], z: storey, wanderRadius: 0 }); keep(f.npc, f.d); firm(f, f.npc); f.npc.setHitpoints(b.hitpoints); turnTo(f, f.d.asleep?.face ?? place.arrive);
    for (const [id, x, y] of f.d.stills ?? []) api.spawnNpc({ id, x, y, z: storey, wanderRadius: 0 });
    f.cast = {}; for (const [name, q] of Object.entries(f.d.others ?? {})) { const n = f.cast[name] = api.spawnNpc({ id: q.npc, x: q.at[0], y: q.at[1], z: storey, wanderRadius: 0, as: name }); keep(n); if (q.face) n.forcePositionToFace(loc(...q.face)); }
  }
  api.getTaskManager().submit(new (class extends core.Task { constructor() { super(1, false); } execute() { round(); } })());
}
module.exports = {
  tells: process.env.ENCOUNTER_TELLS || "first",          // what a visitor who has chosen nothing hears; "off" for a world in which a fight is judged
  name: "Encounter", description: "Boss fights from data/encounters: attacks, answers, phases and what the room does.",
  register(api) {
    core = api.core; if (!fights.length) return; bus = (name, what) => api.emitCustomEvent?.(name, what); const M = class extends core.CombatMethod { type() { return core.CombatType.MELEE; } hits() { return []; } start() {} attackDistance() { return 1; } attackSpeed() { return 6; } }; blow = new M();
    for (const f of fights) for (const rows of Object.values(f.d.when ?? {})) for (const r of rows) sizes.set(r[2], r[8] ?? [1, 1]);
    api.onCanAttack(mayStrike); api.registerCommand?.("tells", ({ player, parts }) => tells(player, parts?.[1]), core.PlayerRights?.NONE, "What the chat says of a boss: on, off or first"); api.onServerStartup(() => open(api)); for (const f of fights) if (f.d.asleep?.act?.on !== undefined) api.onObjectFirstClick([f.d.asleep.act.on], ({ player }) => { guard(() => touched(f, player)); return true; });
    for (const f of fights) if (f.d.half?.hand) api.onObjectFirstClick(inHand(f), ({ player }) => { guard(() => opens(f, player)); return true; });
    for (const f of fights) if (f.d.asleep?.talk) api.onNpcFirstClick([f.d.others[f.d.asleep.talk.with].npc], ({ player }) => { guard(() => talk(f, player)); return true; });
    if (fights.some((f) => f.d.half?.hand)) api.onNpcHitModify(({ npc, hit }) => { const f = fights.find((q) => q.npc === npc && q.d.half?.hand && !q.changed && !q.down); if (f) hit.setTotalDamage(f.ripe ? 0 : Math.min(hit.getTotalDamage(), npc.getHitpoints() - lowest(f))); });          // a red number that takes nothing says: go on striking. He shows a nought
    api.onNpcDeath(({ npc, killer, player }) => { const f = fights.find((q) => q.npc === npc); if (!f) return; const p = killer ?? player; for (const q of new Set([p, ...f.struck.keys()])) if (q && q.isRegistered?.() !== false) f.d.death.tell ? say(q, f.d.death.tell) : became(q, `${f.d.name} falls.`); });
  },
};
