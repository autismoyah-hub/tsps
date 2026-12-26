// Run after `yarn build`: node --test tests/wanted-lines.test.cjs
// Wanted!'s lines as the public recordings send them (A is 2223ad18, B is 8f6aed1f, docs/quests/wanted/README.md): where each breaks and
// the head's animation. The rows here are copied from the recordings, not from plugins/quests/wanted/data/lines.json.
const assert = require("node:assert/strict");
const { before, after, test } = require("node:test");
const { h, setup, TALKS, ASK, begin, Scenes, scanned, finale } = require("./helpers/wanted-scenes.cjs");

const TEXT = new Set([(231 << 16) | 6, (217 << 16) | 6]), HEAD = new Set([(231 << 16) | 2, (217 << 16) | 2]);
/** Each sender's head animation last sent, and its lines with theirs. */
const heads = new WeakMap(), spoken = new WeakMap();
before(async () => {
  await setup();
  const proto = require("../dist/net/packet/PacketSender").PacketSender.prototype, animate = proto.sendInterfaceAnimation;
  proto.sendInterfaceAnimation = function (uid, animation) {
    if (HEAD.has(uid)) heads.set(this, animation?.getId?.() ?? animation);
    return animate.call(this, uid, animation);
  };
  // The line's words come right after its head: the two are noted together.
  const string = proto.sendString;
  proto.sendString = function (text, uid) {
    if (TEXT.has(uid)) (spoken.get(this) ?? spoken.set(this, []).get(this)).push([heads.get(this) ?? null, text]);
    return string.call(this, text, uid);
  };
});
after(() => h.teardown());

/** Every chathead line sent so far: [tick, head animation, words]. */
function sent(f) {
  const ticks = f.calls.filter(({ name, args }) => name === "sendString" && TEXT.has(args[1])).map(({ tick }) => tick - (f.from ?? 0));
  return spoken.get(f.player.getPacketSender()).map(([head, text], index) => [ticks[index], head, text]);
}
const hears = (f, rows) => {
  const said = sent(f).map(([, head, text]) => [head, text]);
  for (const [head, text] of rows) {
    const words = text.replace(/<br>/g, " "), got = said.filter(([, other]) => other.replace(/<br>/g, " ") === words);
    assert.ok(got.length, `never "${words}"`);
    for (const line of got) assert.deepEqual(line, [head, text]);
  }
};

const IN_TALKS = {
  "Tiffy, the offer": [["Yes."], [
    [591, "Well old boy, here's the thing;<br>Only members of the White Knights may join the<br>Temple Knights.<br>By ancient decree, dontchaknow."], // A 193
    [591, "Sadly, this is not the case anymore, and the fact that<br>you have to serve as a Squire to a White Knight for a<br>minimum period of five years before you can actually<br>become one tends to put the more short-attention"], // A 221
    [569, "I'm still up for joining the Temple Knights, I just don't<br>really feel like spending five years running around<br>shining peoples boots for them."]]], // A 248
  "Amik, deputised": [["Sure, I'll help you!"], [[597, "I cannot bear to think of the troubles he may bring<br>us..."]]], // A 630
  "Tiffy, the orb bought": [[ASK, "Buy One", "YES", "YES"], [[589, "They will be able to send you any useful data about<br>Solus directly through it for your perusal, dontchaknow."]]], // A 781
  "Savant, first": [["Current Assignment"], [
    [589, "Okaaaaay...<br>Bringing up your current assignment details..."], // A 815
    [590, "You really need to take care with this one.<br>I'm amazed you got an assignment as tough as this one<br>as a first assignment to be honest!"], // A 830
    [577, "No, that would take far too long...<br>Listen, I am going to transfer all information on Solus<br>that we currently have to your CommOrb."]]], // A 844
  "Daquarius, first": [[], [[557, "Is that a threat, whelp?<br>Do your worst.<br>I care not for my own life, I stand only for the<br>protection of the Kinshra!"]]], // A 1228
  "Daquarius, after a kill": [[], [
    [555, "So this CommOrb thing can work as a lie-detector?<br>That's pretty useful!"], // A 1337
    [589, "Yes, he would seem a likely bet.<br>Savant out."]]], // A 1350
  "the mage, paid": [["Solus Dellagar."], [
    [590, "Okay, so Daquarius told us he was probably somewhere<br>with furry animals of some kind, and this mage has told<br>us that he is East of here..."]]], // A 1618
};
for (const [name, [picks, rows]] of Object.entries(IN_TALKS)) test(`breaks and heads as recorded: ${name}`, async () => {
  const f = await begin(TALKS[name]), queue = [...picks];
  for (let i = 0; i < 90 && h.shown(f); i++) {
    if (h.shown(f).who !== "menu") await h.continueLine(f);
    else if (queue.length) await h.choose(f, queue.shift());
    else break;
  }
  hears(f, rows);
  f.leave();
});

test("breaks and heads as recorded in the scenes", async () => {
  for (const [stop, ticks, rows] of [
    [1, 25, [[569, "Well well well!<br>I was wondering when the White Knights would come<br>looking for me!"]]], // B 194
    [2, 48, [[568, "I warn you, if you interfere with my plans I will see<br>you suffer!"]]], // B 410
    [6, 25, [[615, "I am here to take you in, Solus.<br>You can forget your little tricks."], [568, "Say hello to my little friend!<br>And goodbye to me!"]]], // B 1317, 1333
  ]) {
    const f = await scanned(stop, ticks);
    hears(f, rows);
    f.leave();
  }
});

test("in the mine Solus's taunts are in the chatbox too, held, each with the first part of his overhead", async () => {
  // Ticks from the Curse (B 1456); "YOU DIE NOW!" (116) is overhead alone.
  const TAUNTS = [[27, 615, "Argh! I am so sick of your interference!"], [37, 615, "I think it is time we end this once and for all!"], [57, 614, "Oh yes?"],
    [60, 567, "You and what army?"], [73, 605, "Ha!"], [76, 614, "You'll never take me alive!"], [87, 616, "You... You meddlesome...<br>You meddlesome freak!"]];
  const f = finale(90);
  assert.equal(f.player.getPacketSender().getChatboxGroupId(), 231, "the last is still up");
  h.ticks(f, 28);
  const lines = sent(f), words = new Set(TAUNTS.map(([, , text]) => text));
  assert.deepEqual(lines.filter(([, , text]) => words.has(text)), TAUNTS);
  assert.ok(!lines.some(([, , text]) => /YOU DIE NOW/.test(text)));
  assert.deepEqual(lines.map(([tick]) => tick), [...Scenes.FINALE.lines, ...TAUNTS.map(([tick]) => tick)].sort((a, b) => a - b));
  assert.equal(f.calls.filter(({ name, args }) => name === "sendString" && args[0] === "Click here to continue").length,
    f.calls.filter(({ name, args }) => name === "sendString" && args[0] === "" && args[1] >>> 16 !== 229).length, "none can be continued");
  f.leave();
});
