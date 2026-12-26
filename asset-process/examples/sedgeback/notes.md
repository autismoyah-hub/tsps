# Sedgeback: notes

Brief: a marsh boar so old that sedge grows in its mane. Two tiles, own 17-joint skeleton, idle, walk, tusk toss.
Peers: sabre-toothed kyatt 2907, yak 5816, bear 1060.

- r1 (Mire boar): read as a boar at once. Barrel trunk with no shoulder, eye lost in the hide, stance too long for the legs (reach 1.20).
- r2: valley behind the shoulder and tucked flank, haunch wider than flank, brow over a bright wedge eye, pale cheek and socks, sedge blades, ambient 15 / contrast 15, shorter stride.

Worse than the real ones: legs are plain tubes without a decided knee or elbow; the join of cheek and neck is one straight line; the trunk bends in one place only. Nobody but the maker has judged it.

- r3: ground shadow like the bear's; first ring of each leg moved out and down so its skin no longer cuts through the flank (86 crossing faces at rest to 60; what remains is tusks and sedge sunk into the skin on purpose).

Known and left: in the toss the neck folds into the chest (about 50 more crossing faces at the strike than at rest, against 32 in the peers); a second neck ring would cure it.

## Walk and attack made again (22 December, the study behind `craft/motion.md`)
Walk: real footfalls and `carriage`. Attack: `strike(..., 'leap')`: the whole boar leaves the floor and lands ahead, tusks up; half of the body gets 0.34 body heights from its stand, 0.08 before. Left: its legs are so short that the belly nearly touches when it lands, and the forelegs fold into the chest in the gather.

## Death (22 December, `fall`)
It had none. Head up, a stagger, over on its flank like the game's boar, in three lines of `build.py`. No fade: the model has no face labels, and it was not to be touched.

**22 December, evening: the attack is new** (`strike`/`blow` after the whole of a real one, `osrskit/follow.py`; `trials/2026-12-22-blows`). The old one was found by judges; `reel-attack.png` is redrawn, other pictures of the attack in this folder still show the old one.
The skeleton has a loin joint now, so that the back can bend; the shape of the model is untouched.

**22 December, evening.** A real creature laid under the walk (`osrskit.onto`, last lines of the script); names, lengths and hits as they were. The pictures and reels here still show the old movement. `trials/2026-12-22-moves2`
