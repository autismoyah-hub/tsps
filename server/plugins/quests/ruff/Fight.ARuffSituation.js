"use strict";

/**
 * The outlaws' fight, as both recordings play it (docs/quests/a-ruff-situation/README.md): the stray dog growls and takes on the
 * second outlaw, who stays where he is until the player turns on him, and the first comes for the player. She barks every six
 * ticks; two ticks after each bark the outlaw she has at bay is hit for at most 2, says something and is soon as well as before.
 */
const DOG = 16530, PUPPY = 16533;
const FIRST = 16527, SECOND = 16528;
const TILES = { [FIRST]: { x: 3136, y: 3475 }, [SECOND]: { x: 3135, y: 3475 } };
const DOG_START = { x: 3135, y: 3471 }, PUPPY_TILE = { x: 3137, y: 3476 };
const BARK_TICKS = 6, FIRST_BARK = 6, BITE_DELAY = 2, MOST_BITTEN = 2;
const GROWL = { text: "Grrr", animation: 4776, sound: 12127 };
const BARK = { text: "Bark bark", animation: 14502, delay: 30 };
const OUTLAW_HIT_ANIMATION = 388;
/** The Wiki's six; the recordings have three of them, one worded as here where the Wiki has "apprencticeship". */
const PLEAS = [
  "Stop it!", "Come on, I don't want to attack a dog.", "Why did I give up my firemaking apprenticeship for this!", "Get off me!",
  "Can I get a hand over here?", "Leave me alone!",
];

/** `spawn(player, key, definition)`, `remove(player, key)` and `find(player, key)` are the quest's own-player NPCs. */
module.exports = function createFight(api, { spawn, remove, find }) {
  const { Animation, HitDamage, HitMask, Location, Task, TaskManager } = api.core;
  const KEYS = { [FIRST]: "outlaw-first", [SECOND]: "outlaw-second" };
  /** Player -> the fight's clock. */
  const fights = new WeakMap();

  const pick = (list) => list[Math.floor(Math.random() * list.length)];

  /** Beside the outlaw: north of him when he has gone for the player, south of him while he stands at the wall. */
  function standBy(dog, outlaw) {
    const at = outlaw.getLocation(), y = at.getY() === TILES[SECOND].y ? at.getY() - 1 : at.getY() + 1;
    const tile = new Location(at.getX(), y, 0);
    if (dog.getLocation().equals(tile) || dog.getMovementQueue().isMovings()) return;
    dog.getMovementQueue().addSteps(tile);
  }

  const atBay = (player, outlaw) => outlaw && outlaw.getHitpoints() > 0 && !outlaw.isDyingFunction?.() && outlaw.getCombat().getTarget() !== player
    && player.getCombat().getTarget() !== outlaw;

  function bite(outlaw) {
    const most = Math.min(MOST_BITTEN, outlaw.getHitpoints() - 1), damage = Math.floor(Math.random() * (most + 1));
    outlaw.getCombat().getHitQueue().addPendingDamage([new HitDamage(damage, damage > 0 ? HitMask.RED : HitMask.BLUE)]);
    outlaw.performAnimation(new Animation(OUTLAW_HIT_ANIMATION));
    outlaw.forceChat(pick(PLEAS));
  }

  function tick(player, fight) {
    const dog = find(player, "fight-dog"), second = find(player, KEYS[SECOND]), at = fight.ticks++;
    if (!dog) return;
    if (at === 0) {
      dog.forceChat(GROWL.text);
      dog.performAnimation(new Animation(GROWL.animation));
      player.getPacketSender().sendSoundEffect(GROWL.sound, 1, 0);
      const first = find(player, KEYS[FIRST]);
      if (first && player.getLocation().isWithinDistance(first.getLocation(), 8)) first.getCombat().attack(player);
    }
    if (second) {
      dog.setPositionToFace(second.getLocation());
      standBy(dog, second);
    }
    const sinceBark = at + 1 - FIRST_BARK;
    if (sinceBark < 0) return;
    if (sinceBark % BARK_TICKS === 0) {
      if (atBay(player, second)) second.setHitpoints(second.getMaxHitpoints());
      dog.forceChat(BARK.text);
      dog.performAnimation(new Animation(BARK.animation, BARK.delay));
    } else if (sinceBark % BARK_TICKS === BITE_DELAY && atBay(player, second)) bite(second);
  }

  /** `killed(id)`: whether that outlaw is already dead. */
  function start(player, killed) {
    for (const id of [FIRST, SECOND]) {
      if (killed(id)) remove(player, KEYS[id]);
      else spawn(player, KEYS[id], { id, ...TILES[id], z: 0, wanderRadius: 0 });
    }
    spawn(player, "fight-puppy", { id: PUPPY, ...PUPPY_TILE, z: 0, wanderRadius: 0 });
    spawn(player, "fight-dog", { id: DOG, ...DOG_START, z: 0, wanderRadius: 0 });
    if (fights.has(player)) return;
    const fight = { ticks: 0 };
    fights.set(player, fight);
    TaskManager.submit(new (class extends Task {
      constructor() { super(1, fight, false); }
      execute() {
        if (fights.get(player) === fight) tick(player, fight);
        else this.stop();
      }
    })());
  }

  function stop(player) {
    fights.delete(player);
    for (const key of [...Object.values(KEYS), "fight-puppy", "fight-dog"]) remove(player, key);
  }

  return { start, stop, keyOf: (id) => KEYS[id] };
};
