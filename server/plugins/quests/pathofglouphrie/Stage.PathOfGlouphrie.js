/**
 * What The Path of Glouphrie's cutscenes share. They play on The Eyes of Glouphrie's stage: a scene is a generator that yields
 * ticks to wait or a line to continue, and a player who leaves it (a teleport, a death, a logout) is let go.
 */
const { stageFor } = require("../eyesofglouphrie/Stage.EyesOfGlouphrie");
const { gone } = require("./Talk.PathOfGlouphrie");

const THOUGHT = "<col=000080>";
const ATMOSPHERE = (161 << 16) | 1;
const OVERLAY_FADE_SCRIPT = 7057;
const NORTH = [0, 10], SOUTH = [0, -10], WEST = [-10, 0], EAST = [10, 0];

function createPathStage(api) {
  const { Animation, Graphic, NpcDialogue, ObjectManager, PlayerDialogue, PlayerSession } = api.core;
  const stage = stageFor(api);
  const { Scenes } = stage;
  /** Whose the scenes' lines are, and who is in a scene. */
  const SCENE_LINES = Object.freeze({});
  const playing = new WeakSet();
  const LINES = [NpcDialogue, PlayerDialogue];

  const sound = (player, id, delay = 0) => player.getPacketSender().sendSound(id, 1, delay);
  const song = (player, id) => player.getPacketSender().sendSong(id);
  const animate = (mobile, id, delay = 0) => mobile.performAnimation(new Animation(id, delay));

  /** While a scene has the player its own songs play, not those of the area its copy of the map comes from. */
  const holdMusic = (player, held) => player.setAttribute(PlayerSession.MUSIC_HOLD_ATTRIBUTE, held);

  /**
   * Starts a scene; however it ends, the area's music is the player's again. A player who is already being taken away (dead,
   * teleporting, in a forced move) has it cut short before it starts.
   */
  function play(player, script, { done, cut } = {}) {
    if (stage.isPlaying(player)) return;
    if (gone(player)) return void cut?.(player);
    const over = (then) => (who) => {
      playing.delete(who);
      holdMusic(who, null);
      then?.(who);
    };
    playing.add(player);
    stage.play(player, script, { done: over(done), cut: over(cut) });
  }

  /** A line of the scene's, told from any other box that comes up over it. */
  function own(line) {
    const send = line.send;
    line.send = (player) => player.getPacketSender().withChatboxOwner(SCENE_LINES, () => send.call(line, player));
    return line;
  }
  const me = (...line) => own(stage.me(...line));
  const say = (...line) => own(stage.say(...line));

  /** A Continue on another feature's box is that box's: the scene's line under it stays, and shows again once it is gone. */
  api.onInterfaceActionClick(({ player, groupId }) => {
    const sender = player.getPacketSender(), dialogues = player.getDialogueManager();
    if (!playing.has(player) || groupId !== sender.getChatboxGroupId() || dialogues.getOwner()) return;
    if (sender.getChatboxOwner() !== SCENE_LINES && LINES.some((type) => dialogues.getCurrent() instanceof type)) dialogues.reset();
  });

  /** A picture over the whole screen; null takes it away. */
  function overlay(player, id) {
    if (id === null) player.getPacketSender().closeSubInterface(ATMOSPHERE);
    else player.getPacketSender().sendSubInterface(ATMOSPHERE, id, 1);
  }

  /** Script 7057 fades the black layer of such a picture: `out` to black. */
  function fadeOverlay(player, [group, child], out) {
    player.getPacketSender().sendClientScript(OVERLAY_FADE_SCRIPT, 0, out ? 255 : 0, 0, out ? 0 : 255, 50, (group << 16) | child);
  }

  /** The dark side of a scene's start: the player in the copy of the map two ticks after the screen starts to fade. */
  function* arrive(run, { name, zone, bounds, at, music, seen = false }) {
    stage.holdBox(run);
    Scenes.fade(run.player, true);
    yield 2;
    stage.curtain(run);
    holdMusic(run.player, true);
    stage.open(run, name, zone, bounds, at);
    if (!seen) stage.unseen(run.player, true);
    song(run.player, music);
  }

  /** The way back, two ticks after the screen went dark, and the screen again two ticks later. */
  function* depart(run, music) {
    yield 2;
    stage.leave(run);
    yield 1;
    song(run.player, music);
    yield 1;
    stage.closeChat(run.player);
    overlay(run.player, null);
    stage.lift(run);
  }

  /** Turns a mobile to face along [dx, dy] from its own tile. */
  function turn(mobile, [dx, dy]) {
    const at = mobile.getLocation();
    mobile.setPositionToFace(at.clone().add(dx, dy));
  }

  function actor(run, id, at, direction) {
    return Scenes.actor(run.scene, id, at, [at[0] + direction[0], at[1] + direction[1]]);
  }

  /** Puts a loc of the scene's own on its tile, animated if asked. */
  function setLoc(run, [x, y, z = 0], id, { face = 0, type = 10, animation } = {}) {
    const loc = Scenes.loc(run.scene, { id, x, y, z, type, face });
    if (animation !== undefined) animateLoc(run, loc, animation);
    return loc;
  }

  const animateLoc = (run, loc, id) => run.player.getPacketSender().sendObjectAnimation(loc, new Animation(id));
  const clearLoc = (loc) => ObjectManager.deregister(loc, true);

  function graphic(run, id, tile) {
    run.player.getPacketSender().sendGraphic(new Graphic(id), Scenes.tileFor(run.scene, tile));
  }

  return {
    ...stage, me, say, play, sound, song, animate, overlay, fadeOverlay, arrive, depart, turn, actor, setLoc, animateLoc, clearLoc, graphic,
    thinks: (npcId, name, text, head) => say(npcId, name, THOUGHT + text, head),
    iThink: (text, head) => me(THOUGHT + text, head),
  };
}

module.exports = { createPathStage, NORTH, SOUTH, WEST, EAST };
