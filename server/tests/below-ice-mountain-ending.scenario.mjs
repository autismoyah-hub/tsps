// The ending of Below Ice Mountain, for --pairs: resumed by a real login, and played straight through from the Guardian's fall.
const PAGE = "Below Ice Mountain", KEY = "quest.below_ice_mountain.";
const runtime = (t) => t.require("plugins/quests/QuestRuntime");
const Q = (t) => runtime(t).getRegisteredQuests().find((q) => q.key === "below_ice_mountain");
const stage = (t) => Q(t).getStage(t.a.player);
const end = (t) => ({ stage: stage(t), coins: t.a.has("COINS") });
const ENDING = [2950, 5769, 0], OUTSIDE = [2996, 3494, 0];
const pairs = { may: {}, tiles: [[...ENDING, 2], [...OUTSIDE, 2]] };
const room = (t) => t.a.player.getPrivateArea();
const bag = async (t) => { const at = room(t).sourceTile(2950, 5769); await t.a.click(t.hex.object(t.core.ObjectIdentifiers.WILLOWS_BAG, at.getX(), at.getY(), 1)); await t.until(() => t.a.chatbox >= 0, 8, "the talk"); };
const resume = async (t) => { Q(t).setStage(t.a.player, 4); t.a.player.moveTo(new t.core.Location(...ENDING)); await t.relog(t.a); if (!room(t)) throw new Error("no room after the login"); };
const last = (t, line) => runtime(t).startTranscript(t.PM.createApi("same-clicks"), t.a.player, 10685, PAGE, "finishing-up", (steps) => steps.slice(steps.findIndex((s) => s.text === line)));
const done = (t) => t.talk([], () => stage(t) === 5, 90);
const enter = async (t) => { Q(t).setStage(t.a.player, 4); await t.a.click(t.hex.object(t.core.ObjectIdentifiers.RUINS_ENTRANCE, 2999, 3493, 1)); await t.until(() => room(t), 8, "the room"); };
export const scenarios = [
  { name: "back by the entrance, the last words", at: OUTSIDE, start: async (t) => { await enter(t); last(t, "What was that noise? Please don't be another rock monster..."); }, end, clicks: done, after: 12 },
  { name: "resumed by a login, from the bag", at: ENDING, start: resume, end, clicks: async (t) => { await bag(t); await done(t); } , after: 8 },
  { name: "resumed by a login, the last words", at: ENDING, start: async (t) => { await resume(t); last(t, "What was that noise? Please don't be another rock monster..."); }, end, clicks: done, after: 12 },
  { name: "straight through, the Guardian's fall", at: OUTSIDE, end, after: 4,
    start: async (t) => { Q(t).setStage(t.a.player, 3); await t.a.click(t.hex.object(t.core.ObjectIdentifiers.RUINS_ENTRANCE, 2999, 3493, 1)); await t.until(() => room(t), 8, "the room"); await t.tick(1);
      let g; room(t).entities.forEach((e) => { if (e.isNpc?.() && e.getId() === 10654) g = e; }); if (!g) throw new Error("no Guardian"); t.g = g; t.PM.emitNpcDeath({ npc: g, npcId: 10654, killer: t.a.player }); t.PM.createApi("same-clicks").removeNpc(g); },
    clicks: async (t) => { await done(t); } },
  { name: "a stop called off: in the last black, resumed", at: ENDING, start: async (t) => { await resume(t); last(t, "Bless my beard..."); }, end, after: 12,
    clicks: async (t) => { await t.tick(1); await t.a.proceed(); await t.tick(3); await t.stop(true); await done(t); } },
  { name: "a stop called off: at the words, resumed", at: ENDING, start: async (t) => { await resume(t); last(t, "What the!"); }, end, after: 12,
    clicks: async (t) => { await t.tick(1); await t.stop(true); await t.tick(2); await done(t); } },
].map((s) => ({ ...s, pairs }));
