# Gulper: notes on the finished creature

Began 02:29, ended 02:59 by the clock (26 December). 1,658 faces, 330 high, 3 tiles, 28 joints. Peers: Jubbly bird 4863, Mutated Terrorbird 12464, Moonlight Cockatrice 13030.
build.py makes model.bin and, with clips.py beside it, all of clips/ (`build.py body`: the model alone).

**The body.** The design stands. Changed:
- *Scowl* (people liked the runner-up's better): a white ledge over each lid, low at the bill, high behind.
- *Corner of the bill* ("muddled", "loose strip"): the two bows of the lower jaw end inside the upper bill and run out in the pouch's rim; before, they stuck out behind with a hook.
- *Black wing ends* ("overlong spikes"): the longest three drawn in by 10 to 16 units.
- *Paint*: 29 colours down to 21; legs share the bill's, claws the feathers'.
- *For the bends*: the legs go up into the belly with a hidden thigh, a second neck joint, a knee in each swallowed leg. All faces can fade.

**The clips**
- *idle*, 120 cycles: breathes, turns its head sulkily, gulps once; whoever is inside kicks back.
- *walk*, 48: a waddle on `gait`, a real walker's trunk under it (`strut`, demon) with its head jerk smoothed out. The soles do not slip. Boots nod.
- *attack*, 60, blow at 30: ducks away, throws the head back with a foot up and wings out, hurls itself 100 units forward and slams the bill; both soles meet the floor first. Down for 3 to 5 cycles, then the boots kick, one after the other, while it shakes its head and steps back.
- *block*, 48: head snaps back and aside, boots kick, it shakes itself.
- *death*, 180: rears, staggers right, then left, falls on its left side at 58; the boots struggle on to about 120, twitch once and go limp; fades from 148.

**Worse than the real ones**
- 25 separate pieces, where most real creatures are one skin. Welding the tufts tore the crown, so I left it.
- The body is thrown further in the attack than real ones go (0.64 body heights, half of the real ones 0.14 to 0.42). Meant: it is the joke.
- In the walk tail and wing tip pass through each other (black in black; `check` 1.4, the only line it gives).
- A few single dark pixels along edges of the wing in close view. Not found out why.
- Lying dead it is still tall (78% of its height at the last measure, peers 60 to 65): a ball on its side with a wing up.

**Second round** (03:02 to 03:15, after two critics; `critics.txt`)
- *Attack, 23 to 30*: a real hop. The body rises about 60 units, both feet hang whole below it, toes down, and land behind the blow. The throw is now within what real ones do (0.98 body heights in one key).
- *Attack, 18 to 22*: the head tips to about 45 degrees instead of past upright, the neck stretches up by 37 units and stands white between breast and pouch, the head turns 20 to 35 degrees aside, so eye and bill show; the boots are the highest point, the pouch lies against the throat. The bird also ducks less at 6, where the toes were in the belly.
- *Walk*: the feet are laid anew over the old trunk: lifted 14 instead of 28, 33 units outward as they pass, forward early; body higher and rolled 6 degrees more over the standing leg. The soles still do not slip.
- Counted key by key: no point of a foot lies inside the trunk in walk, attack or in the death from the fall on.
- *Death, from 68*: the upper wing sinks and the upper leg sags until 118, while the boots kick.
- Not touched, seen while counting: in the death's fall (45 to 51) the foot on the side it falls to is almost wholly inside the belly.
- Still so: from the front quarter the far foot is behind the belly for the first third of the walk (hidden, not inside); from the side the dead bird's upper leg shows little more than its foot.

**After this was written** (03:43): blind judges held the second version against the first, two clips, two judges each: 4 of 4 for the second. None compared it with real ones.
