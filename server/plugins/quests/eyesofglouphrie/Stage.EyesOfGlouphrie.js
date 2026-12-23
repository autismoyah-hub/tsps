/**
 * Plays The Eyes of Glouphrie's cutscenes. A scene is a generator: it yields a number to wait that many ticks, or a line to show
 * until the player continues it. The player is held throughout; a chatbox they close comes back. If they log out, die or
 * are moved, the scene stops where it is and they are let go.
 */
const { createQuestScenes } = require("../QuestScenes");

const SCENE_EXIT_ATTRIBUTE = "the-eyes-of-glouphrie:scene-exit";
const INSTANCE_CHUNKS = 13;
/** One stage for each plugin api, shared by the scene files. */
const stages = new WeakMap();

function stageFor(api) {
  if (!stages.has(api)) stages.set(api, createStage(api));
  return stages.get(api);
}

function createStage(api) {
  const { ActionDialogue, CountdownTask, DialogueChainBuilder, Location, NpcDialogue, PlayerDialogue, StatementDialogue, TaskManager } = api.core;
  /** By player: { script, cut, done, line, scene, leaving, hold }. */
  const runs = new Map();
  const Scenes = createQuestScenes(api, { onEnd: sceneEnded, recoveryAttribute: SCENE_EXIT_ATTRIBUTE });

  function closeChat(player) {
    const sender = player.getPacketSender();
    const open = sender.getChatboxGroupId();
    if (open >= 0) sender.closeInterface(open);
    player.getDialogueManager().reset();
  }

  /** The end of a run: its waits go and the player can move again. */
  function release(player, run) {
    runs.delete(player);
    TaskManager.cancelTasks(run);
    const movement = player.getMovementQueue();
    movement.clearHeldStep();
    if (movement.getBlockMovementGeneration() === run.hold) movement.setBlockMovement(false);
  }

  function cutShort(player, run) {
    release(player, run);
    run.cut?.(player);
  }

  /** The copy is gone. Unless the script itself left it, the player was taken out of it. */
  function sceneEnded(player, _scene, logout) {
    const run = runs.get(player);
    if (!run || run.leaving) return;
    if (!logout) {
      closeChat(player);
      Scenes.restoreTabs(player);
      Scenes.closeFade(player);
    }
    cutShort(player, run);
  }

  function later(run, ticks, callback) {
    TaskManager.submit(new CountdownTask(run, ticks, () => { if (runs.get(run.player) === run) callback(); }));
  }

  /** Shows a line and carries on when it is continued. */
  function ask(run, line) {
    const show = () => run.player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(line)
      .add(new ActionDialogue(1, { execute: () => { if (run.line === line) advance(run); } })));
    const watch = () => {
      if (run.line !== line) return;
      if (!run.player.getDialogueManager().isActive()) show();
      later(run, 1, watch);
    };
    run.line = line;
    show();
    later(run, 1, watch);
  }

  function advance(run) {
    const { player } = run;
    if (runs.get(player) !== run) return;
    run.line = null;
    if (player.isRegistered() === false || player.getHitpoints() <= 0) {
      cutShort(player, run);
      return;
    }
    const { value, done } = run.script.next();
    if (done) {
      release(player, run);
      run.done?.(player);
    } else if (typeof value === "number") later(run, value, () => advance(run));
    else ask(run, value);
  }

  /** `script` is a generator function of the run. `done(player)` runs after its end, `cut(player)` when it stops before that. */
  function play(player, script, { done, cut } = {}) {
    if (runs.has(player)) return;
    player.getCombat().reset();
    const movement = player.getMovementQueue().reset().setBlockMovement(true);
    const run = { player, script: null, done, cut, line: null, scene: null, leaving: false, hold: movement.getBlockMovementGeneration() };
    run.script = script(run);
    runs.set(player, run);
    advance(run);
  }

  function hold(run, send) {
    run.player.getDialogueManager().startDialogues(new DialogueChainBuilder().add(new ActionDialogue(0, { execute: send }, true)));
  }

  return {
    Scenes, play, later, closeChat,
    isPlaying: (player) => runs.has(player),
    me: (text, head) => new PlayerDialogue(0, text, head),
    say: (npcId, name, text, head) => new NpcDialogue(0, npcId, text, name, head),
    box: (text) => new StatementDialogue(0, text),
    /** A line or a box without "Click here to continue": it stays until the next one. */
    holdMe: (run, text, head) => hold(run, () => new PlayerDialogue(0, text, head).sendHeld(run.player)),
    holdBox: (run, text = "") => hold(run, () => StatementDialogue.send(run.player, text, false)),

    /** The cutscene's side of the client: the minimap, the menus and the side tabs. */
    curtain(run) {
      Scenes.controls(run.player, true, true);
      run.hold = run.player.getMovementQueue().getBlockMovementGeneration();
      Scenes.hideTabs(run.player);
    },
    /** A copy of the map around the player's side of it: `zone` is its middle chunk. */
    open(run, name, zone, bounds, at) {
      const here = run.player.getLocation();
      run.exit = [here.getX(), here.getY(), here.getZ()];
      const half = Math.floor(INSTANCE_CHUNKS / 2);
      run.scene = Scenes.open(run.player, name, bounds, {},
        { instance: { sourceChunk: [zone[0] - half, zone[1] - half], size: INSTANCE_CHUNKS }, at, exit: run.exit });
      return run.scene;
    },
    /** Back to where the player stood, the screen still dark. */
    leave(run) {
      run.leaving = true;
      Scenes.end(run.player, false, { release: false });
      run.player.moveTo(new Location(...run.exit));
      run.leaving = false;
      run.scene = null;
    },
    /** The camera, the controls and the tabs come back as the screen does. */
    lift(run) {
      Scenes.controls(run.player, false);
      run.player.getPacketSender().sendCameraReset();
      Scenes.restoreTabs(run.player);
      Scenes.fade(run.player, false);
    },
    /** One tile a tick, from this tick on, for an actor; for the player each step is a held one. */
    walk(run, mobile, tiles) {
      tiles.forEach((tile, tick) => {
        const step = () => {
          if (mobile !== run.player) return Scenes.walk(mobile, tile);
          const at = Scenes.toSource(mobile);
          return mobile.getMovementQueue().stepWhileHeld(Math.sign(tile[0] - at.getX()), Math.sign(tile[1] - at.getY()));
        };
        if (tick === 0) step();
        else later(run, tick, step);
      });
    },
  };
}

module.exports = { stageFor };
