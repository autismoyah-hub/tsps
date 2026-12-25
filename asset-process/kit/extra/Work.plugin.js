"use strict";
// Plays any piece of work that is written down: a thing one works at, stage by stage, with a window or without, somebody who speaks of it, and what one earns. Every file in data/works, as `osrs.py work adopt` makes them
// (the form: kit/osrskit/work.py). It names no place. It goes into the server's plugins/world folder beside UnifiedAssets.plugin.js.
//
// Every call here has been seen to work: in the gallery's world (22 and 23 December: the smoke stump, the arch, the talkers) or, for what lasts from one login to the next, for experience, for what is taken out of the pack and for an item's own option, in plugins the
// server itself comes with (persistAttribute, addExperiences, deleteNumber, onItemAction). None is guessed. The whole of it has run against a stand-in only (kit/extra/record_work.cjs).
const fs = require("node:fs"), path = require("node:path"), DIR = path.join(__dirname, "data", "works"), HUD = path.join(__dirname, "data", "unified-hud"), MOOD = { neutral: 589, sad: 611, happy: 568 };          // the game's own chat clips move any head that has the labels of its heads
const read = (f) => JSON.parse(fs.readFileSync(f, "utf8"));
const works = (fs.existsSync(DIR) ? fs.readdirSync(DIR).filter((f) => f.endsWith(".json")).sort() : []).map((f) => read(path.join(DIR, f))).map((d) => ({ d, ui: d.window ? read(path.join(HUD, `${d.window.group}-states.json`)) : null, stage: null, look: null, run: 0, wrong: 0, who: null, seen: 0, busy: 0, npc: null, turned: 0, talks: null }));
let core = null, tick = 0; const later = [], after = (n, go) => later.push([tick + Math.max(1, n), go]), at = (n, go) => n > 0 ? after(n, go) : go(), guard = (go) => { try { return go(); } catch (e) { console.error("[work]", e); } };
const loc = (x, y) => new core.Location(x, y, 0), tileOf = (m) => [m.getLocation().getX(), m.getLocation().getY()], here = (p) => p && core.World.isPlayerSessionConnected(p), out = (p) => p.getPacketSender(), say = (p, t) => p.sendMessage(t);
const roll = (v) => Array.isArray(v) ? v[0] + Math.floor(Math.random() * (v[1] - v[0] + 1)) : v, people = () => { const all = []; core.World.getPlayers().forEach((p) => p && all.push(p)); return all; };
const off = (w, p) => { const [x, y] = w.d.thing.at, [a, b] = w.d.thing.size ?? [1, 1], [u, v] = tileOf(p); return Math.max(x - u, u - x - a + 1, y - v, v - y - b + 1, 0); };          // tiles between a visitor and the thing
const now = (w) => w.d.stages[w.stage], put = (t, o) => String(t).replace(/\{(\w+)\}/g, (_, k) => o[k] ?? "");

// ---------------------------------------------------------------- what is kept of somebody from one login to the next
const attr = (w, k) => `work_${w.d.key}_${k}`, done = (w, p) => Number(p.getAttribute(attr(w, "done"))) || 0, had = (w, p) => p.getAttribute(attr(w, "had")) === true;

// ---------------------------------------------------------------- the window
const opened = (w, p) => !!w.ui && here(p) && p.getInterfaceId?.() === w.d.window.group;
function paint(w, p) {
  const o = out(p), W = w.d.window, P = w.ui.parts, s = now(w);
  for (const [kind, id, ...v] of w.ui.looks[s.window ?? w.ui.opens_as]) kind === "text" ? o.sendString(v[0], id) : kind === "hide" ? o.sendInterfaceDisplayState(id, v[0]) : kind === "place" ? o.sendInterfacePosition(id, v[0], v[1]) : o.sendInterfaceColour(id, v[0]);
  const c = w.d.chances; if (c?.part) o.sendInterfacePosition(P[c.part], ...c.places[Math.min(w.wrong, c.places.length - 1)]);
  const r = w.d.reward; if (r?.part) o.sendString(put(r.text ?? "{n} / {after}", { n: Math.min(done(w, p), r.after), after: r.after }), P[r.part]);
  if (w.word && W.say) o.sendString(w.word, P[W.say]); for (const [n, item] of Object.entries(W.items ?? {})) o.sendItemOnInterface(P[n], item, 0, 1);
}
/** "at" of the window: moved so many pixels from the middle of the screen, where it would lie over the visitor, the thing and every blow. */
function open(w, p) { out(p).sendInterface(w.d.window.group); if (w.d.window.at) out(p).sendInterfacePosition(w.ui.parts.window, ...w.d.window.at); paint(w, p); begun(w); }
function shut(w, p) { if (opened(w, p)) out(p).sendInterfaceRemoval(); }

// ---------------------------------------------------------------- the thing
function become(w, look) { if (w.look === look) return; w.look = look; const t = w.d.thing; core.ObjectManager.register(new core.GameObject(t.looks[look], loc(...t.at), t.shape ?? 10, t.rot ?? 0, null), true); }
function enter(w, name) {
  const s = w.d.stages[name], p = w.who, mine = ++w.run; w.stage = name; if (name === w.d.begins) { w.wrong = 0; } become(w, s.look);
  if (s.counts && here(p)) count(w, p, s); else if (here(p)) { if (s.says) say(p, s.says); if (s.speaks) remark(w, p, s.speaks); }
  if (!s.speaks && !s.counts && opened(w, p)) paint(w, p); w.word = null;
  w.held = s.held === true; if (w.held && attended(w)) w.held = false; if (!w.held) passes(w, mine);
}
/** A stage that is over by itself. "held": only from when somebody looks at it: a crack does not run in a yard where nobody is. */
function passes(w, mine = w.run) { const s = now(w); if (s.lasts !== undefined) after(roll(s.lasts), () => { if (w.run === mine) enter(w, s.then); }); }
const attended = (w) => w.who && (w.ui ? opened(w, w.who) : here(w.who)), begun = (w) => { if (w.held && attended(w)) { w.held = false; passes(w); } };
/** One at a time. Who has gone away, or does nothing for a minute (three with the window open), gives it up, and it goes back to where it began. */
function mine(w, p) { if (w.who && w.who !== p) { say(p, w.d.taken ?? `Somebody else is busy at the ${w.d.thing.name.toLowerCase()}.`); return false; } w.who = p; w.seen = tick; if (!w.ui) begun(w); return true; }
function leave(w) { w.who = null; w.busy = 0; if (w.stage !== w.d.begins) enter(w, w.d.begins); w.wrong = 0; }

// ---------------------------------------------------------------- what the hand does
function act(w, p, how) {
  const a = typeof how === "string" ? w.d.acts[how] : how, t = w.d.thing, v = p.getInventory(), [sx, sy] = t.size ?? [1, 1]; if (!a || tick < w.busy || !mine(w, p)) return;
  if (a.needs && !v.contains(a.needs.item) && !p.getEquipment().contains(a.needs.item)) return say(p, a.needs.say);
  if (a.takes && !v.contains(a.takes.item)) return say(p, a.takes.say);
  if (a.gives && v.getFreeSlots() < 1) return say(p, "Your pack is full.");
  const c = a.clip ? w.d.clips[a.clip] : null, run = w.run; w.busy = tick + (a.ticks ?? (c ? Math.ceil(c.cycles / 30) : 1));
  p.getMovementQueue().reset(); p.setPositionToFace?.(loc(t.at[0] + (sx >> 1), t.at[1] + (sy >> 1))); if (c) p.performAnimation(new core.Animation(c.seq)); if (a.sound) out(p).sendSoundEffect(a.sound[0], 1, a.sound[1] ?? 0, 0);
  at(a.at ?? 0, () => {
    if (w.who !== p || w.run !== run && a.goes === undefined) return; const g = a.graphic ? w.d.graphics[a.graphic] : null;
    if (g) { const q = core.Graphic.delayed(g.id, a.delay ?? 0, a.height ?? 0); if (a.on === "visitor") p.performGraphic(q); else for (const o of people()) if (off(w, o) < 32) out(o).sendGraphic(q, loc(...t.at)); }          // it is drawn for the south-west tile of the thing
    if (a.takes) v.deleteNumber(a.takes.item, a.takes.count ?? 1); if (a.gives) v.adds(a.gives.item, a.gives.count ?? 1); if (a.says) say(p, a.says); w.word = a.word ?? a.says ?? null;
    if (a.wrong) { w.wrong++; if (w.wrong >= (w.d.chances?.n ?? Infinity)) return enter(w, w.d.chances.goes); }
    if (a.goes) enter(w, a.goes); else { if (opened(w, p)) paint(w, p); w.word = null; if (a.speaks) speak(w, p, a.speaks); }
  });
}
function touched(w, p) { const s = now(w); if (!s.acts?.thing && !w.ui) return say(p, s.wait ?? "There is nothing to do here yet."); if (s.acts?.thing) return act(w, p, s.acts.thing); if (tick >= w.busy && mine(w, p)) open(w, p); }
function pressed(w, e) {
  const p = e.player, name = Object.keys(w.ui.parts).find((n) => w.ui.parts[n] === e.buttonId); if (!opened(w, p)) return false; if (name === "close") { out(p).sendInterfaceRemoval(); return true; }
  const how = now(w).acts?.[e.action > 1 ? `${name}:${e.action}` : name]; if (how !== undefined) act(w, p, how); return true;
}

// ---------------------------------------------------------------- what one earns
function count(w, p, s) {
  const r = w.d.reward, n = done(w, p) + Number(s.counts); p.setAttribute(attr(w, "done"), n); if (r?.xp) p.getSkillManager().addExperiences(core.Skill[r.xp.skill], r.xp.n);
  if (r?.item && n >= r.after && !had(w, p)) { if (give(w, p)) return remark(w, p, r.speaks ?? s.speaks); say(p, `Your pack is full. ${w.d.person ? `${w.d.person.name} keeps` : "There waits"} something for you.`); }
  if (s.says) say(p, put(s.says, { n })); if (s.speaks) remark(w, p, s.speaks); else if (opened(w, p)) paint(w, p);
}
function give(w, p) { const r = w.d.reward; if (p.getInventory().getFreeSlots() < 1) return false; p.getInventory().adds(r.item, 1); p.setAttribute(attr(w, "had"), true); return true; }

// ---------------------------------------------------------------- somebody who speaks of it
/** What he says of something that has just been done: the window shuts at once, and he speaks two ticks later. This client needs about a second to show the thing's new look, and he praised a bell that still stood in its clay. */
function remark(w, p, part) { const run = w.run; shut(w, p); after(2, () => { if (here(p) && w.run === run) speak(w, p, part); }); }
function speak(w, p, part, said) {
  const q = w.d.person, { DialogueChainBuilder, NpcDialogue, PlayerDialogue, OptionDialogue, EndDialogue } = core; if (!q) return; const rows = part !== w.d.reward?.speaks && had(w, p) && q.says[`${part}_had`] || q.says[part], chain = new DialogueChainBuilder(), fill = { n: done(w, p), after: w.d.reward?.after }; let i = 0; shut(w, p);          // the talking box and a window do not go together, and what has been done is seen on the thing itself
  if (said) chain.add(new PlayerDialogue(i++, said));
  for (const row of rows) if (Array.isArray(row)) chain.add(new NpcDialogue(i++, q.npc, put(row[1], fill), q.name, MOOD[row[0]] ?? MOOD.neutral)); else chain.add(new OptionDialogue(i++, { executeOption(o) { const pick = row.options[Number(o) - 1]; if (pick) speak(w, p, pick[1], pick[0]); } }, ...row.options.map((o) => o[0])).setTitle(row.ask));
  if (Array.isArray(rows.at(-1))) chain.add(new EndDialogue(i)); w.talks = p; w.turned = tick + 60; w.npc.forcePositionToFace(loc(...tileOf(p))); p.getDialogueManager().startDialogues(chain);
}
function spoken(w, p) { const r = w.d.reward; p.setPositionToFace?.(w.npc.getLocation()); if (r?.item && done(w, p) >= r.after && !had(w, p) && give(w, p)) return speak(w, p, r.speaks ?? "start"); speak(w, p, "start"); }

function beat(w) {
  const p = w.who; if (p && (!here(p) || off(w, p) > (w.d.leash ?? 6) || tick - w.seen > (opened(w, p) ? 300 : 100) && tick >= w.busy)) { shut(w, p); leave(w); }
  if (w.turned && (tick > w.turned || !here(w.talks) || Math.max(...tileOf(w.talks).map((v, i) => Math.abs(v - w.d.person.at[i]))) > 3)) { w.turned = 0; w.npc.forcePositionToFace(loc(...w.d.person.face)); }
}
function start(api) {
  for (const w of works) { const q = w.d.person; if (q) { w.npc = api.spawnNpc({ id: q.npc, x: q.at[0], y: q.at[1], wanderRadius: 0 }); w.npc.forcePositionToFace(loc(...q.face)); } for (const [id, x, y] of w.d.stills ?? []) api.spawnNpc({ id, x, y, wanderRadius: 0 }); w.look = now0(w); enter(w, w.d.begins); }
  api.getTaskManager().submit(new (class extends core.Task { constructor() { super(1, false); } execute() { tick++; for (const q of later.splice(0)) if (q[0] <= tick) guard(q[1]); else later.push(q); for (const w of works) guard(() => beat(w)); } })());
}
const now0 = (w) => w.d.stages[w.d.begins].look;          // the map has it standing there already

module.exports = {
  name: "Work", description: "Things one works at, their windows, people and rewards, from data/works.",
  register(api) {
    core = api.core; if (!works.length) return;
    for (const w of works) {
      const d = w.d, r = d.reward; if (r) { api.persistAttribute(attr(w, "done"), 0); api.persistAttribute(attr(w, "had"), false); }
      api.onObjectFirstClick([...new Set(Object.values(d.thing.looks))], ({ player }) => { guard(() => touched(w, player)); return true; });
      if (w.ui) { api.registerCustomInterface(read(path.join(HUD, `${d.window.group}.json`))); const names = new Set(["close", ...Object.values(d.stages).flatMap((s) => Object.keys(s.acts ?? {}))].map((n) => n.split(":")[0])); api.onInterfaceActionButton([...names].map((n) => w.ui.parts[n]).filter(Number.isInteger), (e) => guard(() => pressed(w, e))); }
      if (r?.verb) api.onItemAction(r.name, { [r.verb]: ({ player }) => { player.performAnimation(new core.Animation(d.clips[r.clip].seq)); return true; } });
    }
    api.onBeforeNpcInteraction((e) => { const w = works.find((q) => q.d.person?.npc === e.npcId); if (!w || e.clickType !== 1) return; e.handled = true; guard(() => spoken(w, e.player)); });
    api.onServerStartup(() => start(api));
  },
};
