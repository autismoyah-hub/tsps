"use strict";
// Holdfast: an island where the wind has never once stopped. West of the long wall it blows on a beat; whoever stands in the open slides east, and a light in the hands goes out. In the lee of anything nothing happens.
// All places, numbers and lines stand in data/holdfast.json, which make_world.py writes. No code of the server is changed and nothing here depends on another plugin.
const fs = require("node:fs"), path = require("node:path");
const plan = JSON.parse(fs.readFileSync(path.join(__dirname, "data", "holdfast.json"), "utf8")), ALONE = !!process.env.HOLDFAST_ALONE, QUIET = !!process.env.HOLDFAST_NO_LINE;
let core = null, api = null, tick = 0;
const [X0, Y0] = plan.at, BEAT = plan.wind.beat, SIGN = plan.wind.sign, FAR = plan.wind.slide, N = plan.numbers;
const later = [], after = (n, f) => later.push([tick + Math.max(1, n), f]), say = (p, t) => { p.sendMessage(t); const s = STATE.get(p); if (s) s.said = [tick, t]; }, loc = (x, y, z = 0) => new core.Location(X0 + x, Y0 + y, z);
const xy = (m) => [m.getLocation().getX() - X0, m.getLocation().getY() - Y0], key = (x, y) => x * 1000 + y, far = (a, b) => Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]));
const guard = (f) => { try { return f(); } catch (e) { console.error("[holdfast]", e); } }, players = () => { const L = []; core.World.getPlayers().forEach((p) => p && L.push(p)); return L; };
const on = (p) => { const [x, y] = xy(p); return x > -24 && y > -24 && x < plan.size[0] + 24 && y < plan.size[1] + 24; };

// ---------------------------------------------------------------- the wind
const west = new Set(plan.wind.open.map(([x, y]) => key(x, y))), fixed = new Set(plan.wind.lee.map(([x, y]) => key(x, y))); let moving = new Set(), still = 0, begun = 0;
const lee = (x, y) => fixed.has(key(x, y)) || moving.has(key(x, y)), open = (x, y) => west.has(key(x, y)) && !lee(x, y);          // open: west of the wall, and nothing stands to the west of it
const beat = () => (tick - begun) % BEAT, STATE = new WeakMap();          // beat 0: it blows
const of = (p) => { let s = STATE.get(p); if (!s) STATE.set(p, s = { at: xy(p), face: 512, light: false, shown: null, goal: null, slides: 0 }); return s; };
/** Whoever stands upright is a lee for one tile: a beast, an islander, another visitor. */
function shelters() { moving = new Set(); for (const q of folk) if (q.npc && q.wide) { const [x, y] = xy(q.npc); for (let j = 0; j < q.wide; j++) for (let i = 0; i < (q.lee ?? 1); i++) moving.add(key(x + q.wide + i, y + j)); } for (const p of here) { const [x, y] = xy(p); for (let i = 1; i <= (holds(p) ? 2 : 1); i++) moving.add(key(x + i, y)); } }
const holds = (p) => N.foothold > 0 && p.getEquipment().getSlot(core.Equipment.WEAPON_SLOT) === N.foothold && !of(p).light, hooded = (p) => N.hood > 0 && p.getEquipment().getSlot(core.Equipment.HEAD_SLOT) === N.hood;
let here = [];
const FLAT = { 0: "xm", 512: "yp", 1024: "xp", 1536: "ym" };          // the way one looks (0 north, 512 west, 1024 south, 1536 east) -> to which side of the cup the wind lays the flame
function look(p, s) {          // the light as it is seen in the hands
  const [x, y] = xy(p), n = open(x, y) && !still ? `${beat() >= BEAT - SIGN ? "flat" : "lean"}-${FLAT[s.face]}` : "up"; if (s.shown === n) return; s.shown = n;
  p.setDisplayedEquipment({ [core.Equipment.WEAPON_SLOT]: N.light[n], [core.Equipment.SHIELD_SLOT]: -1 }); shine(p, s);
}
/** A round of light on the ground under whoever carries a flame: one sees from any side whether one still has it. */
function shine(p, s) { const g = !s.light ? 0 : s.shown.startsWith("flat") ? N.fx.low : N.fx.pool; if (s.pool === g && tick - (s.poolAt ?? -99) < 9) return; s.pool = g; s.poolAt = tick; p.performGraphicInSlot(3, g ? new core.Graphic(g) : null); }
const CARRY = [2040, 823, 2041, 2041, 2041, 2041, 2042];
function give(p) { const s = of(p); s.light = true; s.shown = null; p.setWalkOnly("holdfast:light", true); p.setRenderAnimations(CARRY); look(p, s); }
function drop(p, blown) {
  const s = of(p); if (!s.light) return; s.light = false; s.shown = null; p.setWalkOnly("holdfast:light", false); p.setRenderAnimations(null); p.setDisplayedEquipment(null); shine(p, s);
  if (blown) { p.performGraphic(new core.Graphic(N.fx.snuff)); if (!QUIET && !p.getAttribute("holdfast:told")) { p.setAttribute("holdfast:told", true); after(2, () => say(p, plan.lines.out)); } else if (!QUIET) say(p, plan.lines.lost); }
}
const sound = (p, id, v = 160) => id > 0 && p.getPacketSender().sendSoundEffect(id, 1, 0, v), CELLS = [[0, 0], [-6, 1], [5, -1], [-2, 5], [-3, -4], [4, 4], [3, -6], [-7, -5], [-8, 6]];
function puff(p, id, n) { const [x, y] = xy(p); for (const [i, j] of CELLS.slice(0, n)) if (west.has(key(x + i, y + j))) p.getPacketSender().sendGraphic(new core.Graphic(id), loc(x + i, y + j)); }
function slide(p, s) {
  let [x, y] = xy(p), n = 0; while (n < FAR && core.RegionManager.canMove(X0 + x + n, Y0 + y, X0 + x + n + 1, Y0 + y, 0, 1, 1, null)) { n++; if (lee(x + n, y)) break; }
  const mq = p.getMovementQueue(), going = mq.isMovings() || mq.size() > 0 || core.TaskManager.hasWalkToTask?.(p.getIndex()); if (!going) s.goal = null;
  if (!n) return; mq.walkToReset?.(); s.slides = n > 1 ? 2 : 1;          // the walk to a thing is taken back first, or the server says "I can't reach that!", which is not so
  s.slid = tick + s.slides; s.busy = true;
  core.TaskManager.submit(new core.ForceMovementTask(p, s.slides, new core.ForceMovement(p.getLocation().clone(), new core.Location(n, 0), 0, 14 + 14 * n, 3, N.stagger)));
}
function wind() {
  here = players().filter(on); if (!here.length) return; shelters(); const b = beat();
  for (const p of here) { const s = of(p), at = xy(p), dx = at[0] - s.at[0], dy = at[1] - s.at[1]; if (!s.busy && (dx || dy)) { s.face = Math.abs(dx) >= Math.abs(dy) ? (dx < 0 ? 512 : 1536) : dy > 0 ? 0 : 1024; s.dx = Math.sign(dx); } s.at = at;
    if (s.busy && tick > s.slid) { s.busy = false; if (s.goal) { const g = s.goal; core.dispatchClientMessages(p, [g]); } } }
  if (still) { if (--still === 0) guard(ends); else for (const p of here) calm(p); }
  else if (b === BEAT - SIGN) { for (const p of here) { puff(p, N.fx.stir, 5); sound(p, plan.sounds.sign, 90); bend(p); } for (const q of folk) if (q.npc && q.leans) q.npc.performAnimation(new core.Animation(q.leans)); }
  else if (b === BEAT - SIGN + 2) for (const p of here) puff(p, N.fx.stir, 5);
  else if (b === 0) { for (const l of lamps) if (l.ninth && l.until > tick) burn(l, false); for (const p of here) { const [x, y] = xy(p), s = of(p); puff(p, N.fx.blow, 9); sound(p, plan.sounds.blow, 180);
    if (open(x, y) && !s.busy) { drop(p, true); if (!holds(p) && !talking(p)) slide(p, s); } } }
  for (const q of folk) mind(q); for (const p of here) { const s = of(p); if (s.sail && (s.sail < tick || far(xy(p), plan.landing) < 2)) { const go = s.sail >= tick; s.sail = 0; if (go) { leave(p); continue; } } if (s.light) { look(p, s); shine(p, s); } }
}
const talking = (p) => !!p.getDialogueManager?.()?.isActive?.();
/** The grass within sight lies down. */
function bend(p) { const [x, y] = xy(p); for (const g of plan.grass) if (Math.abs(g[0] - x) < 15 && Math.abs(g[1] - y) < 15) p.getPacketSender().sendObjectAnimation(new core.GameObject(g[2] ? N.sward : N.grass, loc(g[0], g[1]), 10, 0, null), new core.Animation(g[2] ? N.sway : N.bend)); }
/** Every click is kept: one made while sliding waits, and one that was still being walked when it blew is said again when one stands. */
function clicked(e) { const p = e.player; if (!on(p)) return; const s = of(p), k = e.packet; if (s.sail && k.type === "move" && k.worldX === X0 + plan.landing[0] && k.worldY === Y0 + plan.landing[1]) return; s.sail = 0; if (N.boat && k.type === "object_option" && k.id === N.boat && (k.clickType ?? 1) === 1) {          // the game's own boat goes elsewhere: here it is ours, so the click stops here
    e.handled = true; if (s.busy) return; if (far(xy(p), plan.landing) > 1) core.dispatchClientMessages(p, [{ type: "move", worldX: X0 + plan.landing[0], worldY: Y0 + plan.landing[1], modifierFlags: 0 }]); s.sail = tick + 60; s.goal = null; return; } s.goal = k; if (TRACE) CLICKS.push([tick, beat(), !!s.busy, e.packet.type, (e.packet.worldX ?? e.packet.x) - X0, (e.packet.worldY ?? e.packet.y) - Y0]); if (s.busy) e.handled = true; }

// ---------------------------------------------------------------- the lamps
const lamps = plan.lamps.map((l) => ({ ...l, until: l.always ? Infinity : 0 }));
const shape = (l, id) => new core.GameObject(id, loc(...l.at), 10, l.turn ?? 3, null);
function burn(l, yes) { const now = l.until > tick; l.until = yes ? tick + plan.wind.burns : 0; if (now !== yes) { core.ObjectManager.deregister(shape(l, yes ? N.lampOut : N.lamp), true); core.ObjectManager.register(shape(l, yes ? N.lamp : N.lampOut), true); } }
function lampAt(e) { const [x, y] = [e.location?.x ?? e.object?.getLocation().getX(), e.location?.y ?? e.object?.getLocation().getY()]; return lamps.find((l) => X0 + l.at[0] === x && Y0 + l.at[1] === y); }
function lamp(e) {
  const l = lampAt(e), p = e.player; if (!l) return; e.handled = true; const s = of(p), lit = l.until > tick; p.performAnimation(new core.Animation(832));
  if (lit && !s.light) { give(p); return say(p, plan.lines.take); } if (lit) return say(p, plan.lines.burns);
  if (!s.light) return say(p, plan.lines.dark); burn(l, true); say(p, l.say ?? plan.lines.lit); guard(() => reached(p, l));
}

// ---------------------------------------------------------------- people and beasts
const facing = (q, a) => { const t = a * Math.PI / 1024; return new core.Location(Math.round(X0 + q[0] - 20 * Math.sin(t)), Math.round(Y0 + q[1] - 20 * Math.cos(t)), 0); };          // 0 south, 512 west, 1024 north, 1536 east
const folk = (plan.people ?? []).map((q) => ({ ...q, npc: null, until: 0 })), who = (n) => folk.find((q) => q.name === n);
function put(q) { q.npc = api.spawnNpc({ id: q.id, x: X0 + q.at[0], y: Y0 + q.at[1], z: 0, wanderRadius: q.roams ?? 0 }); if (!q.roams) { q.npc.setFlag?.("interaction:keep", true); q.npc.forcePositionToFace(facing(q.at, q.angle ?? 0)); } }
const turn = (q, a) => q.npc && q.npc.forcePositionToFace(facing(xy(q.npc), a)), play = (q, id) => q.npc && id > 0 && q.npc.performAnimation(new core.Animation(id)), calls = (q, t) => q?.npc && q.npc.forceChat(t);
function mind(q) {          // one who spoke with somebody turns back to the wind
  if (!q.npc || q.roams) return; if (q.until) { if (tick > q.until || !core.World.isPlayerSessionConnected(q.with) || far(xy(q.with), xy(q.npc)) > 4) { q.until = 0; turn(q, still ? 1536 : q.angle ?? 0); } return; }
  if ((tick + q.at[0]) % 6 === 0 && here.length && !still) turn(q, q.angle ?? 0);
}
const MOOD = { neutral: 589, sad: 611, happy: 568 }, done = (p) => p.getAttribute("holdfast:done") ?? {}, mark = (p, k) => p.setAttribute("holdfast:done", { ...done(p), [k]: true });
const owns = (p, id) => p.getInventory().contains(id) || p.getEquipment().getItems().some((i) => i?.getId?.() === id) || !!p.getBanks?.()?.some?.((b) => b?.contains?.(id));
function part(p, q) {          // which words one gets
  const d = done(p), T = plan.talks[q.talk]; if (still && T.still) return "still";
  if (q.talk === "ragna") return d.mill && !d.hood ? "hood" : d.hood && !owns(p, N.hood) ? "again" : d.still ? "after" : "start";
  if (q.talk === "orm") return d.still && !d.foothold ? "gift" : d.foothold && !owns(p, N.foothold) ? "again" : d.still ? "after" : "start";
  return d.still && T.after ? "after" : "start";
}
function deed(p, what) {
  if (what === "light") { if (of(p).light) return; give(p); return; } const id = what === "hood" ? N.hood : N.foothold; mark(p, what);
  if (p.getInventory().getFreeSlots() > 0) p.getInventory().adds(id, 1); else { core.ItemOnGroundManager.registerLocation(p, new core.Item(id, 1), p.getLocation().clone()); say(p, plan.lines.full); }
}
function speak(p, q, at, said) {
  const { DialogueChainBuilder, NpcDialogue, PlayerDialogue, OptionDialogue, ActionDialogue, EndDialogue } = core, chain = new DialogueChainBuilder(); let i = 0, opened = false; if (said) chain.add(new PlayerDialogue(i++, said)); if (at === "light" && of(p).light) at = "has";
  const rows = plan.talks[q.talk][at]; rows.forEach((row) => {
    if (Array.isArray(row)) chain.add(new NpcDialogue(i++, q.id, row[1], q.name, MOOD[row[0]]));
    else if (row.do) chain.add(new ActionDialogue(i++, { execute() { guard(() => deed(p, row.do)); p.getDialogueManager().advance(); } }));
    else { opened = true; chain.add(new OptionDialogue(i++, { executeOption(o) { const pick = row.options[Number(o) - 1]; if (pick) after(1, () => guard(() => pick[1] ? speak(p, q, pick[1], pick[0]) : p.getPacketSender().sendInterfaceRemoval())); } }, ...row.options.map((x) => x[0]))); } });
  if (!opened) chain.add(new EndDialogue(i)); const l = p.getLocation(); q.until = tick + 70; q.with = p; if (q.npc) q.npc.forcePositionToFace(new core.Location(l.getX(), l.getY(), 0)); if (q.npc) p.setPositionToFace?.(q.npc.getLocation()); p.getDialogueManager().startDialogues(chain);
}
function talkTo(e) { const q = folk.find((f) => f.npc && (f.talk || f.says || f.look) && (e.npc ? f.npc === e.npc : f.id === e.npcId || f.upright === e.npcId)); if (!q) return; e.handled = true; if (q.look) return say(e.player, q.look); if (q.says) return calls(q, still && q.quiet ? q.quiet : q.says[q.n = ((q.n ?? -1) + 1) % q.says.length]); guard(() => speak(e.player, q, part(e.player, q))); }

// ---------------------------------------------------------------- the minute in which it stops
let last = -1e9, blew = 0; const swap = (rows, away) => { for (const [id, x, y, shape, turn] of away) core.ObjectManager.deregister(new core.GameObject(id, loc(x, y), shape, turn, null), true); for (const [id, x, y, shape, turn] of rows) core.ObjectManager.register(new core.GameObject(id, loc(x, y), shape, turn, null), true); };
const there = new Map(), come = ([id, x, y]) => { if (!there.has(id)) there.set(id, api.spawnNpc({ id, x: X0 + x, y: Y0 + y, z: 0, wanderRadius: 0 })); }, go = ([id]) => { if (there.has(id)) { api.removeNpc(there.get(id)); there.delete(id); } };          // a hat, a stone: they lie there for a while
/** Everything within sight of somebody stands still: said to each when they come near it, for the client forgets what is farther off. */
const NEAR = 22, CALM = [...plan.moved.map((g) => [g[0], g[1], g[2], g[3], g[4], g[5], g[6]]), ...plan.grass.map((g) => [g[2] ? N.sward : N.grass, g[0], g[1], 10, 0, g[2] ? N.stand : N.rise, g[2] ? N.sway : N.bend])];
function calm(p) { const s = of(p), [x, y] = xy(p); s.told ??= new Set(); CALM.forEach((g, i) => { const d = Math.max(Math.abs(g[1] - x), Math.abs(g[2] - y)); if (d > NEAR || s.told.has(i)) return; s.told.add(i); p.getPacketSender().sendObjectAnimation(new core.GameObject(g[0], loc(g[1], g[2]), g[3], g[4], null), new core.Animation(g[5])); }); }
/** And when it blows again: each is told of all that stands still for them. */
function uncalm(p) { const s = of(p); for (const i of s.told ?? []) { const g = CALM[i]; p.getPacketSender().sendObjectAnimation(new core.GameObject(g[0], loc(g[1], g[2]), g[3], g[4], null), new core.Animation(g[6])); } s.told = new Set(); }
function reached(p, l) {
  if (l.mill && !done(p).mill) { mark(p, "mill"); after(2, () => say(p, plan.lines.mill)); }
  if (!l.ninth) return; l.until = tick + BEAT * 2; if (lamps.every((q) => q.until > tick) && tick - last > plan.wind.rest) stops(p); else say(p, plan.lines.ninth);
}
function stops() {
  last = tick; still = plan.wind.still; const t0 = tick; for (const l of lamps) l.until = Math.max(l.until, tick + still + 5); swap(plan.quiet, plan.windy); for (const p of here) of(p).told = new Set();
  for (const p of here) { if (of(p).light) p.setWalkOnly("holdfast:light", false); say(p, plan.lines.stops); mark(p, "still"); p.getPacketSender().sendSoundEffect(-1, 0, 0, 0); }
  for (const q of folk) if (q.npc && q.upright) { q.until = 0; turn(q, 1536); after(1, () => { q.npc.setNpcTransformationId(q.upright); play(q, N.fall); }); }          // whoever has leaned on the wind all their life
  for (const q of folk) if (q.npc && q.still) after(1, () => q.npc.setNpcTransformationId(q.still));
  for (const [t, n, text, act] of plan.minute) after(t, () => { if (still) { if (text && n) calls(who(n), text); else if (text) for (const p of here) say(p, text); if (act === "down") { who("Orm").npc?.setNpcTransformationId(N.ormBare); come(plan.stone); } if (act === "hat") come(plan.hat); if (act?.turn !== undefined) turn(who(n), act.turn); } });
}
function ends() {          // and then it blows again
  begun = tick; blew = tick; for (const p of here) { if (of(p).light) p.setWalkOnly("holdfast:light", true); say(p, plan.lines.again); puff(p, N.fx.blow, 9); sound(p, plan.sounds.blow, 200); uncalm(p); } swap(plan.windy, plan.quiet); go(plan.stone);
  for (const q of folk) if (q.npc && (q.upright || q.still)) { q.npc.setNpcTransformationId(-1); after(1, () => turn(q, q.angle ?? 0)); } for (const l of lamps) { l.until = tick + 1; burn(l, false); if (l.always) after(12, () => { burn(l, true); l.until = Infinity; }); }
  for (const p of here) { const s = of(p), [x, y] = xy(p); if (open(x, y)) { drop(p, true); if (!holds(p) && !talking(p)) slide(p, s); } } after(200, () => go(plan.hat));
}

// for tests only: what stands where, written every tick
const TRACE = process.env.HOLDFAST_TRACE, CLICKS = [];
function trace() { fs.writeFileSync(TRACE, JSON.stringify({ tick, beat: beat(), still, folk: Object.fromEntries(folk.map((q) => [q.name, q.npc && xy(q.npc)])), who: Object.fromEntries(here.map((p) => { const s = of(p); return [p.getUsername(), { at: xy(p), open: open(...xy(p)), light: s.light, shown: s.shown, busy: !!s.busy, energy: p.getRunEnergyUnits(), said: s.said ?? null, done: done(p), talking: talking(p) }]; })), clicks: CLICKS.slice(-6), lamps: lamps.map((l) => l.until > tick) })); }

// ---------------------------------------------------------------- a world with nothing else in it
function alone({ player, isNewAccount }) {
  after(1, () => api.emitCustomEvent("account:skip-onboarding", { player })); if (process.env.GALLERY_TOOLS) after(2, () => player.setRights(core.PlayerRights.NONE)); after(3, () => player.getPacketSender().sendConfig(1306, 2));
  after(1, () => player.moveTo(loc(...plan.arrive)));
}
const home = (() => { const f = path.join(__dirname, "data", "gallery.json"); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf8")).spawn : null; })();
function leave(p) { drop(p); say(p, plan.lines.leaves); if (home) { p.getMovementQueue().reset(); p.moveTo(new core.Location(home[0], home[1], 0)); } }
function command({ player, parts }) {
  const [, w, a, b] = parts ?? []; if (!ALONE || !w) { player.moveTo(loc(...plan.arrive)); return true; }
  if (w === "at") player.moveTo(loc(Number(a), Number(b))); if (w === "light") give(player); if (w === "dark") for (const l of lamps) if (!l.always) burn(l, false); if (w === "all") for (const l of lamps) if (!l.ninth) burn(l, true); if (w === "stop") { stops(player); } if (w === "blank") { player.setAttribute("holdfast:done", {}); player.setAttribute("holdfast:told", false); last = -1e9; } if (w === "beasts") folk.forEach((q) => q.roams && say(player, `${q.name} ${xy(q.npc)}`));
  if (w === "beat") say(player, `beat ${beat()} at ${xy(player)} ${open(...xy(player)) ? "open" : "lee"}`); return true;
}
module.exports = {
  name: "Holdfast", description: "The island where the wind has never once stopped.",
  register(a) {
    api = a; core = a.core; api.persistAttribute("holdfast:told"); api.persistAttribute("holdfast:done");
    api.onServerStartup(() => { for (const q of folk) guard(() => put(q)); for (const q of plan.stand) guard(() => api.spawnNpc({ id: q.id, x: X0 + q.at[0], y: Y0 + q.at[1], z: 0, wanderRadius: 0 })); const { Task } = core; api.getTaskManager().submit(new (class extends Task { constructor() { super(1, false); } execute() { tick++; for (const q of later.splice(0)) if (q[0] <= tick) guard(q[1]); else later.push(q); for (const l of lamps) if (l.until && l.until !== Infinity && l.until <= tick) { l.until = tick + 1; burn(l, false); } guard(wind); if (TRACE) guard(trace); } })()); });
    api.onCustomEvent("player:world-input", (e) => guard(() => clicked(e))); api.onObjectFirstClick([N.lamp, N.lampOut], (e) => guard(() => lamp(e))); api.onObjectRoute((e) => { if (e.objectId !== N.lamp && e.objectId !== N.lampOut) return; const l = lampAt(e); if (l) e.destination = { x: X0 + l.at[0] + (l.ninth ? -1 : 1), y: Y0 + l.at[1], z: 0 }; });          // one goes to a lamp where it burns: into its lee
    api.onObjectFirstClick([N.house], (e) => { e.handled = true; e.player.performAnimation(new core.Animation(832)); say(e.player, still ? plan.lines.open : plan.lines.knock); }); api.onBeforeNpcInteraction(talkTo);
    api.registerRunEnergyDrainModifier((p, n) => { const s = STATE.get(p); return !s || !here.includes(p) || !s.dx ? n : s.dx > 0 ? 0 : hooded(p) ? n : n * 2; });
    api.onPlayerLogout(({ player }) => { if (STATE.get(player)?.light) drop(player); });
    if (ALONE) api.onPlayerLogin(alone); api.registerCommand("holdfast", command, core.PlayerRights.NONE, "To the landing of Holdfast");
  },
};
