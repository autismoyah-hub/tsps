/**
 * Behind the heavy door: the two terrorbird guards, the trap they spring and Hazelmere's rescue. The ticks below are rsprox.net 1694's
 * (4255 to 4372); rsprox.com 2325d95e (6285 to 6487) has the same steps the same ticks apart.
 */
const GUARDHOUSE = { name: "guardhouse", zone: [174, 547], bounds: [[1365, 1415, 4360, 4410, 1]], at: [1392, 4383, 1], music: 770, seen: true };
const HAZELMERE_HOUSE = [2677, 3086, 1], HOUSE_MUSIC = 161;

const GUARD_21 = { id: 12482, at: [1398, 4383, 1], panics: 12484, name: "Terrorbird Guard 21" };
const GUARD_72 = { id: 12483, at: [1396, 4384, 1], panics: 12485, name: "Terrorbird Guard 72" };
const GUARD_HEAD = 12482; // live shows this one's head for both
const HAZELMERE = 1422;
const RESCUER = { id: 12473, holdsSeedPod: 13803, at: [1385, 4383, 1] };

const DOORS = [[49890, [1375, 4383, 1], 0], [49890, [1378, 4383, 1], 2], [49601, [1393, 4383, 1], 0]];
const BEHIND_PLAYER = [1399, 4383, 1];
const BUTTON = { walk: [[1399, 4382]], face: [1407, 4383], animation: 10449, sound: 2400, delay: 20 };
const JETS = [[1392, 4388, 1], [1392, 4390, 1]], GAS = [[1391, 4388, 1], [1391, 4390, 1]];
const JET = { loc: 49762, face: 1, animation: 10431 }, CLOUD = { loc: 49680, face: 0, animation: 10493 };
const SOUND = { NOISE: 7523, PANIC: 7522, JET: 7492, GAS: 7507, SEED_POD: 9752, WILTS: 9133, TELEPORT: 201 };
const ANIMATION = { STUCK: 10440, DIZZY: 10441, NONE: -1, TAKES_POD: 11318, CASTS: 10492, TELEPORT: 4544 };
const GRAPHIC = { ARRIVES: 2566, LEAVES: 2564, PLAYER_LEAVES: 767 };
const AURA = { loc: 49679, at: [1384, 4381, 1] };
const OVERLAY = { SEED_POD: 858, WILTED_POD: 851 };
const CAMERAS = {
  guards: [[1392, 4381, 420], [1402, 4386, 220]],
  player: [[1390, 4383, 700], [1392, 4383, 30]],
  tar: [[1395, 4383, 500], [1378, 4383, 300]],
  jets: [[1389, 4389, 300], [1395, 4389, 275]],
  gassed: [[1387, 4389, 400], [1385, 4381, 300]],
};

/** `rescued(player)` as they teleport out, `home(player)` once the player stands in Hazelmere's house. */
function createRescue(api, stage, { rescued, home }) {
  const { Graphic, Location } = api.core;
  const { Scenes, me, say } = stage;
  const guard = ({ name }) => (text, head) => say(GUARD_HEAD, name, text, head);
  const guard21 = guard(GUARD_21), guard72 = guard(GUARD_72);
  const hazelmere = (text, head) => say(HAZELMERE, "Hazelmere", text, head);
  const hazelmereThinks = (text, head) => stage.thinks(HAZELMERE, "Hazelmere", text, head);

  function panic(run, npc, { panics }) {
    Scenes.face(npc, GUARDHOUSE.at);
    npc.setNpcTransformationId(panics);
    stage.sound(run.player, SOUND.PANIC);
  }

  function* guards(run) {
    const { player } = run;
    yield* stage.arrive(run, GUARDHOUSE); // 4255, 4257
    Scenes.face(player, BEHIND_PLAYER);
    const first = stage.actor(run, GUARD_21.id, GUARD_21.at, [-1, -1]);
    const second = stage.actor(run, GUARD_72.id, GUARD_72.at, [-1, -1]);
    for (const [id, tile, face] of DOORS) stage.setLoc(run, tile, id, { type: 0, face });
    yield 1;
    Scenes.camera(player, ...CAMERAS.guards); // 4258
    yield 1;
    Scenes.fade(player, false); // 4259
    yield 2;
    yield guard21("So, how did you get this ropey old job then, Seventy Two?", 8); // 4261
    yield guard72("I think it's a punishment, Twenty One.", 6824);
    yield guard21("What for?", 8);
    yield guard72("I fell asleep while guarding upstairs.", 6824);
    yield guard21("You fell asleep? I thought the masters made it impossible for us to fall asleep.", 9);
    yield guard72("I dunno, maybe I'm defective. I blame the masters myself. Anyway, I got the choice, either take this job or go outside.", 6824);
    yield guard21("Outside?! I don't even want to think about it!", 9);
    yield guard21("Still, at least you got to guard upstairs! Things are always happening up there. I've been down here since I was de-podded and nothing happens down here.", 7);
    yield guard72("You'd have thought the masters would make it impossible for us to get bored as well.", 6824);
    yield guard21("You'd think so, but they always seem to be making a mess of the pods. After all, you've seen how many failures get dumped outside.", 8);
    yield guard72("True.", 8);
    stage.sound(player, SOUND.NOISE); // 4274
    yield guard72("Wait! Did you hear something?", 9);
    yield guard21("Calm down, nothing ever-", 8);
    panic(run, second, GUARD_72); // 4276
    yield guard72("There's someone outside! What do we do?", 9);
    panic(run, first, GUARD_21); // 4277
    yield guard21("Press the red button! Quickly!", 9);
    yield guard72("They told us to never press the red button!", 9);
    yield guard21("Unless it's an emergency! Press the red button. Now!", 9);
    yield guard72("Don't panic!", 9);
    yield guard21("I'm not panicking, you're panicking! Press the red button!", 9);
    yield 1;
    stage.holdBox(run); // 4282
    stage.walk(run, first, BUTTON.walk);
    yield 1;
    Scenes.face(first, BUTTON.face); // 4283
    yield 1;
    stage.animate(first, BUTTON.animation); // 4284
    stage.sound(player, BUTTON.sound, BUTTON.delay);
    yield 3;
  }

  /** Both locs of a pair of jets, with the pair of sounds that goes with them. */
  function release(run, tiles, { loc, face, animation }) {
    for (const tile of tiles) stage.setLoc(run, tile, loc, { face, animation });
    stage.sound(run.player, SOUND.JET, 1);
    stage.sound(run.player, SOUND.GAS, 1);
  }

  function* trapped(run) {
    const { player } = run;
    Scenes.camera(player, ...CAMERAS.player); // 4287
    yield me("This might be a problem...", 575);
    yield 1;
    stage.holdBox(run); // 4289
    stage.walk(run, player, [[1391, 4383], [1390, 4383]]);
    yield 2;
    Scenes.camera(player, ...CAMERAS.tar); // 4291
    yield 1;
    yield me("Yup, that's a problem!", 571); // 4292
    stage.holdBox(run); // 4293
    stage.walk(run, player, [[1389, 4383], [1388, 4383], [1387, 4383], [1386, 4383]]);
    yield 4;
    stage.animate(player, ANIMATION.STUCK); // 4297
    yield 2;
    yield me("Oh good. Now I'm stuck!", 571); // 4299
    stage.holdBox(run); // 4303
    Scenes.camera(player, ...CAMERAS.jets);
    yield 1;
    release(run, JETS, JET); // 4304
    yield 1;
    release(run, GAS, CLOUD); // 4305
    yield 5;
    Scenes.camera(player, ...CAMERAS.gassed); // 4310
    yield me("Gas as well? Wonderful!", 571);
    stage.animate(player, ANIMATION.DIZZY); // 4312
    yield me("Feeling dizzy... I can't think straight...", 575);
    stage.holdBox(run); // 4314
    Scenes.fade(player, true);
    yield 3;
    yield stage.iThink("This is it. This is the end.", 13967); // 4317
    yield stage.iThink("Help! Someone, help me! I'm dying...", 13967);
    yield hazelmereThinks("What are you doing, stupid human?", 13982);
    yield stage.iThink("Are you Death? You remind me a lot of a gnome I knew when I was alive.", 13967);
    yield hazelmereThinks("You're not dead yet, fool! Snap out of it!", 13982);
    stage.animate(player, ANIMATION.NONE); // 4327
    yield stage.iThink("Hazelmere?", 13967);
  }

  function* saved(run) {
    const { player } = run;
    stage.holdBox(run); // 4328
    Scenes.fade(player, false);
    yield 2;
    stage.graphic(run, GRAPHIC.ARRIVES, RESCUER.at); // 4330
    yield 2;
    const rescuer = stage.actor(run, RESCUER.id, RESCUER.at, [1, 0]); // 4332
    yield 3;
    yield hazelmere("Pull yourself together! We haven't got much time.", 588); // 4335
    stage.holdBox(run); // 4337
    yield 1;
    stage.animate(rescuer, ANIMATION.TAKES_POD); // 4338
    yield 1;
    rescuer.setNpcTransformationId(RESCUER.holdsSeedPod); // 4339
    yield 1;
    stage.overlay(player, OVERLAY.SEED_POD); // 4340
    yield hazelmere("Argento's last gift to me. I was saving it for a special occasion. I suppose saving your hide counts.", 589);
    stage.holdBox(run); // 4343
    stage.overlay(player, null);
    stage.animate(rescuer, ANIMATION.CASTS, 40);
    yield 2;
    stage.setLoc(run, AURA.at, AURA.loc); // 4345
    stage.sound(player, SOUND.SEED_POD);
    yield 2;
    yield me("Wow, that's some trick!", 571); // 4347
    stage.holdBox(run); // 4349
    stage.overlay(player, OVERLAY.WILTED_POD);
    stage.sound(player, SOUND.WILTS);
    yield 5;
    rescuer.setNpcTransformationId(RESCUER.id); // 4354
    yield hazelmere("Megal!", 571);
    yield hazelmere("It seems I have made my choice. So be it.", 588);
    stage.overlay(player, null); // 4357
    yield me("What did you say?", 571);
    stage.holdBox(run);
    yield 3;
    yield hazelmere("Nothing you need to worry about now. We need to get out of here.", 589); // 4360
    stage.holdBox(run); // 4361
    stage.animate(rescuer, ANIMATION.CASTS);
    stage.sound(player, SOUND.TELEPORT);
    yield 2;
    player.performGraphic(new Graphic(GRAPHIC.PLAYER_LEAVES, 5)); // 4363
    stage.animate(player, ANIMATION.TELEPORT, 5);
    stage.graphic(run, GRAPHIC.LEAVES, RESCUER.at);
    yield 3;
    rescued(player); // 4366
    Scenes.removeActor(run.scene, rescuer);
    Scenes.fade(player, true);
    yield 2;
    run.at = new Location(...HAZELMERE_HOUSE);
    yield* stage.depart(run, HOUSE_MUSIC); // 4370, 4372
    yield 2; // 4374
  }

  function* rescue(run) {
    yield* guards(run);
    yield* trapped(run);
    yield* saved(run);
  }

  const cut = (player) => stage.overlay(player, null);
  return { play: (player) => stage.play(player, rescue, { done: home, cut }) };
}

module.exports = { createRescue };
