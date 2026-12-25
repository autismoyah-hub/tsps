"use strict";
// A special attack that plays a clip of our own. Copy to server/plugins/combat/specials/ under a name of its own, add its line to plugins/combat/SpecialAttacks.plugin.js, set SPOT to the
// number the effect got (`osrs.py export EFFECTFOLDER DEST --spot N --model N --seq N`; -1: none), HIT to the cycle of the clip at which it starts, and the rolls and the cost to the design.
module.exports = function register(api) {
  const { Animation, CombatSpecial, Graphic, MeleeCombatMethod, PendingHit } = api.core;
  const CLIP = 50210, SPOT = -1, HIT = 36, DRAIN = 50;                 // the clip lasts 132 cycles of 20 ms; 30 cycles are a tick, so the weapon should not strike again before it ends

  class Method extends MeleeCombatMethod {
    start(character, target) {
      CombatSpecial.drain(character, DRAIN);
      character.performAnimation(new Animation(CLIP));
      if (SPOT >= 0) target.performGraphic(Graphic.delayed(SPOT, HIT));
    }
    hits(character, target) { return [new PendingHit(character, target, this, Math.round(HIT / 30))]; }          // the damage with the blow
  }

  api.registerCombatSpecial({ id: "founder_s_handbell", itemIds: [50200], drainAmount: DRAIN, strengthMultiplier: 1.25, accuracyMultiplier: 1.25, combatMethod: new Method() });
};
