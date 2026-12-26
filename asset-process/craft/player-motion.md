# New movements for a person: stand, walk, special, emote, a townsperson's idle

Read `craft/gear.md` (the weapon in the hand) and `craft/motion.md` (keys, holds, how to look) first. **Order:** the stand, then walk and run that carry the weapon where the stand has it, then the attack that starts and ends there, then the special; the steps for each are under "The work". For a townsperson only the idle. Worked examples: `examples/weapon-gaolkey/moves.py` (a whole set for one weapon) and `examples/salt-raker/moves.py` (an idle for one townsperson). Players and townspeople share ONE skeleton (frame base 0, 245 groups). A clip made on it plays on every outfit, on both sexes, and a server needs no skeleton for it. Measured on 52 real weapon attacks, 27 specials, 24 stands and 28 walks and runs; none of the 3,904 clips on this skeleton is weighted.

## The rules

1. **A stand is ARMS.** 22 of 24 real stands (the godsword's and Dinh's bulwark are the others) have the same legs to the unit (right foot 37 ahead, feet 35 apart), hips that do not move, 12 keys of 20 or 21 cycles, a head that nods 2 units. Start from `R.keys(10169)` and change arms, weapon and lean. Other legs look foreign, and the walk then starts with a jump.
2. **One picture that only this weapon can make.** The key stands on its bit, is dragged, and turns a lock in the floor. A blow any axe could strike is not a special.
3. **Stand, walk, run and attack are one set.** Where the weapon is in the stand, there the walk carries it and there the attack starts and ends. Take a real walk's legs (819, 824) whole and change only the arm.
4. **A weapon stands still in the world and the body moves against it.** Fix the point on the floor, lead the fists from it, let the chest breathe over it. That is what makes it heavy.
5. **The blow is one or two keys,** and it is the WEAPON's head that goes far in it, 120 to 200 units; his hips hardly do. The first special here lifted and pushed (65 units): it had the right pictures and no force. A full arc over the shoulder cured it.
6. **Overhead: tall, held, then all the way down.** Fists at 190 for 9 to 28 cycles, then at 40 in two keys; hips and one knee follow, in several keys, not in the same one.
7. **Only 5 of 14 two-handed stands have both hands on the weapon.** In the blow both are on it, the left fist 5 to 8 units off the shaft's middle, and it slides along the shaft 20 to 30. Plan where the left one leaves.
8. **Weapons turn in the fist.** 56 of 131 real clips turn it more than 20 degrees there, 17 more than 120; none slides it out more than 25. `grip` bends the wrist up to 55 degrees and gives the rest to the weapon. A hand turned further comes off the forearm: it turns about its own middle.
9. **The turning points are the outfit's own vertices.** A robe's knee lies 15 units higher than bare legs', a boot's ankle 12. Every clip drifts between bodies, the game's too: judge with `player fit` beside a real clip, and leave 10 units of air round face, chest and floor.

## Numbers

The middle half of the real ones, the middle one in brackets. Units: a bare man is 197 tall. The first question is what kind of blow it is; an average over kinds is nobody's attack.

| | Cycles | Keys | Weapon's head in the fastest key | Crown travels | Hips drop | A foot travels | Chest turns, degrees |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Slash, one hand (9) | 39 to 45 (40) | 10 to 15 (11) | 88 to 137 (102) | 18 to 36 (28) | 0 to 6 (0) | 2 to 4 (2) | 60 to 70 (70) |
| Crush, one hand (7) | 38 to 66 (55) | 10 to 18 (11) | 119 to 137 (135) | 26 to 88 (59) | 0 to 7 (5) | 4 to 34 (16) | 24 to 50 (30) |
| Stab, one hand (7) | 39 to 46 (40) | 7 to 12 (8) | 50 to 63 (52) | 18 to 26 (18) | 0 to 6 (0) | 0 to 29 (0) | 27 to 57 (27) |
| Sweep, two hands (10) | 44 to 71 (56) | 9 to 17 (12) | 90 to 126 (100) | 20 to 35 (28) | 0 | 0 to 2 (0) | 27 to 61 (38) |
| Overhead, two hands (11) | 42 to 59 (47) | 11 to 19 (13) | 118 to 149 (121) | 33 to 74 (60) | 0 to 11 (0) | 1 to 34 (11) | 30 to 49 (46) |
| Thrust with a pole (8) | 39 to 57 (40) | 6 to 10 (7) | 50 to 67 (52) | 18 to 33 (21) | 0 to 10 (0) | 0 to 24 (0) | 22 to 54 (27) |
| Special, heavy (14) | 60 to 90 (74) | 16 to 28 (22) | 88 to 149 (145) | 34 to 93 (87) | 0 to 40 (7) | 28 to 67 (42) | 54 to 311 (109); four spin right round |
| Special, one hand (13) | 55 to 74 (63) | 13 to 21 (15) | 90 to 188 (139) | 49 to 94 (59) | 0 to 20 (18) | 1 to 57 (33) | 44 to 115 (70) |
| Stand (24) | 240 to 252 | 12 | 1 to 5 | 2 | 0 | 0 | 0 to 3 |
| Walk (19) | 48 | 8 (6 each); the newest 16 | 4 to 25 | 5 | 2 up and down | 81 | 22 |
| Run (9) | 34 | 8 (4 or 5 each) | 7 to 23 | 16 | 7 up and down | 124 | 23 |

Holds: 3 or 4 cycles, 1 to 2 in the blow, 4 to 20 after it. The blow falls at 35 to 65% of an attack. Priority 6 for attacks, 5 for stands.

## What real specials do, and ours do not

29 of them looked at whole beside three of ours (`trials/2026-12-25-specials`: pictures, numbers, answers).

1. **The weapon does the work and he stays under it.** The hips move in 47 of 100 parts of the clip (the middle one), in ten of the 29 not at all, and by 13 units in the fastest key, 39 at most. Ours: in 69 to 91 parts, by 31, 34 and 62. Said of ours: "hips, legs and back all go to big clean extremes together".
2. **It goes back before it goes forward:** in 20 of 29 its head swings 20 to 120 units behind him, or drops first. In two of our three it never leaves his front.
3. **It turns** 340 to 550 degrees in all, in the fist and with the arm. Ours 137, 326, and 523 the key.
4. **Shoulders turn against hips,** 46 degrees (15 to 75). A lunge in one plane is "a textbook exercise".
5. **A hand lets go:** the free arm of a one-hand blow is thrown the other way; of eleven two-handed ones four have the left hand off the shaft for half the clip.
6. **The wind-up is not finished at once.** Arms up in the first eighth and then nothing until the blow was named four times. The longest stillness is 12 cycles (6 to 20), after the hit or at the top, never both.
7. **Home in a sixth of the clip,** straight from the last held pose.
8. The oldest (dragon longsword, battleaxe, mace) are one arm and nothing else. Do not copy those: judges pick them too.

**Judged until 26 December, by a question that is blind for movement (`craft/blind.md`):** `osrs.py lineup FOLDER OUT --special [--swap turn]` puts ours among three real ones of the same hold (one hand, two hands, a pole), all in the same clothes; `--attack` a plain blow. Found: the key 3 of 6, the sting 2 of 4, the stranger's Haul 2 of 4; a real one in their places 1 of 6. *Against:* 20 answers, none surer than 55, and the Soulreaper axe's own special was picked 3 times of 6.

## The joints

`python kit/osrs.py player joints` prints them. `root` (the whole body), `torso`, `head`; `shoulder elbow hand` and `held` (what is in the hand) + `R` or `L`; `hip knee ankle` + `R` or `L`; `cape` to `cape4`. Only `root`, `shoulderR/L` and `heldR/L` can also shift (`.move`). Angles are those of `Rig` (`craft/motion.md`), the wearer's right is minus x, the front is minus back. The vertex labels: hands 27 and 28, held right 50, held left 161 to 165, head 1, chest 8, shins 32 and 38, feet 45 to 48, cape 9 to 16. The skeleton holds every joint twice: older clips turn parents first with angles in the body's axes (groups 0 to 60), newer ones children first (155 to 211). We write the second and `R.pose` reads both.

## The work

```python
R = Player('weapon-m.bin', ref=28338)            # a bare man holding it; ref: the real weapon that bind_like used. figure='.' for a townsperson
feet = R.soles(R.pose(10169))                    # where a real stand has its feet
p = R.pose(10169, 0); more(p, {'torso': (-11, -6, -4), 'root.move': (-3, -4, -5)})
R.stand(p, feet)                                 # legs again under the moved hips; change a point to step, tip={'L': 34} for a heel off the floor
R.grip(p, fist, along, edge, left=-17, pole=(-1, -.5, .3), poleL=(.7, -1, 0))         # both hands
R.drape(p, lift)                                 # the cape, last
```

1. `player study SEQ,SEQ` on three real clips of the same kind of blow, and look at them: `gear motion FOLDER special`, with `"peer_anims": {"Elder maul": {"special": 11124}}` in asset.json.
2. Write what happens as five or six moments with their cycles (gather, up, hang, hit, after, home). For each: the point the weapon touches, where its shaft points, root, torso, head, feet. Everything between is `key(t, (0, a), (10, b))`.
3. Lead the hands from the weapon, not the weapon from the hands: say where its end is on the floor and count back along the shaft to the fist.
4. `grip` returns how far each arm must reach. Over 1 the fist stays short and leaves the shaft: bring the shaft to the chest or the shoulder to the shaft. `write` prints it too.
5. `gear motion FOLDER special --at 0,10,20,28,36 --still --zoom 3 --peers none` while you work; with the peers and the films every second round, from front34, side and rear34.
6. `gear motion FOLDER special --on outfits --with GEARFOLDER` and `player fit FOLDER special --with GEARFOLDER`: bare, plate, robe, cape, both sexes.
7. The script is named in asset.json, `"build": ["build.py", "moves.py"]`, and run by `osrs.py build FOLDER` (alone: `osrs.py run moves.py`). `"anims": {"stand": "clips/stand", "walk": .., "run": .., "attack": .., "special": "clips/special"}`. A number is still a clip of the game.

- **Torso:** pitch minus leans him forward, yaw plus brings the right shoulder FORWARD (minus: back, the wind-up of a right-handed blow), roll plus tips him to his left.
- **Held point down** (`trials/2026-12-22-weapon-af-queens-sting`, a queen bee's sting carried high like a raised tail): `along` runs toward the REAL weapon's head, so here toward the pommel end, not the point. A stance nobody else has costs no faces and is the first thing seen.
- After a lunge print fist against shoulder (`R.world`): an elbow left bent because the body went forward is not reported.
- A clip cannot hide or leave behind the held thing; "it stays in him" is told by the effect on the target.
- **From a real clip:** `R.keys(SEQ)` gives (cycle, hold, pose) of every key; change the arms and keep the rest. `between(p, q, w)` goes from your stand into a real clip's key and back (the key's `attack` is the middle of 10171).
- **A hand on the body:** `R.touch(p, 'L', 'head', (6, 189, -25))`: brow, hip, wound. For a townsperson's stoop: `torso` pitch minus 15 to 30, `head` back up by half of it, hips 8 to 10 lower, `stand`.
- **A new thing in the hand:** draw it where you see it in the posed fist, then `R.unhold(p, points)` carries it back to the still model; label 50.
- **The effect** is a folder of its own (`craft/effect.md`), begun on the cycle of the blow. `"shot": {"seq": "special", "flight": 0, "distance": 1, ..}` films both together with a target: `examples/weapon-gaolkey/cell`.

## Into a server

`export` writes each clip (skeleton 0, the game's), and the stance into the item's row (`itemDef`: standAnim, walkAnim, runAnim, attackAnim, the turns take the walk). It also writes `tsps/SpecialAttack.example.js`: a plugin registers the special with `api.registerCombatSpecial` and in `start` calls `character.performAnimation(new Animation(id))` and `target.performGraphic(Graphic.delayed(spot, cycle))`. Seen in a running TSPS client on 22 December 2026: stance, walk, run, attack and special of the key play as in our own pictures (`craft/server.md`: what the row needs, and when the damage shows).

## Traps

- The ring of the key went through the face three times: print the distance from the weapon's butt to `R.world(p, 'head', (0, 182, -10))`, under 24 it is in the helm.
- The weapon is seen edge on from one quarter whatever you do. Turn it so that the broad side shows at the top and at the hit.
- What is dragged behind is hidden from the front.
- The female holds it about 5 units lower and her left fist sits 8 to 10 off the shaft. So does the game's.
