# Notes (reward weapon of the beekeeper / orchard boss)

Three briefs:
1. Queen's Sting: a queen bee's barbed sting, venom sac still on it, held point-down beside the head like a raised tail; a bee stings once, so the special leaves a sting in the target.
2. The Dipper: an orchard keeper's honey dipper as big as a mace, carried level; the special lashes honey.
3. Sting held forward like a rapier, the sac as its pommel.
Real peers looked at (study/peers.png): fang = long dark zigzag blade, yellow hilt, upright forward; Inquisitor's mace = spiked flower head, all one dull grey-red, head up in front;
abyssal dagger = black with red edge, low at the hip, barely seen; whip = hangs, one colour.

| round | changed | picture showed | worst now |
|---|---|---|---|
| r1 | three blockouts in the hand with their own stand (blocks.py, blocks.png) | raised sting: only one that nobody else holds, sac reads by the head, black shape unique; dipper reads as a hive club; forward sting is one more jagged sword | CHOSEN 1. Sting is a flat saw blade (reads as the fang or abyssal), a yellow line from the front |
| r2 | sting authored: round tapering needle, pear sac, stand/walk/run/attack/special written (moves.py) | held well both sexes first time; sac read as a gold pot | dull, one band hard to see |
| r3 | two dark bands, brighter amber, longer sac (r3.png beside fang, mace, dagger) | a bee's tail, named at play size, unlike any peer | needle dark; sac close to the cheek from front34 -> fist out 4, sac narrower, needle lighter |
| r4 | special keys viewed: strike went down into the floor, raised to chest height; lunge eased | cocked-over-head hold is the best picture of the set | attack looked like the stand lowered |
| r5 | attack: cocked further back and up, driven further forward with a step | reads as a stab | - |
| r6 | barb effect: splash, sac stuck in the target pumping three times with a drop each; puddle and 12 cycles cut | on the target it reads as a piece of the weapon left behind | longer (62) than real hits |
| r6 | own icon model (shorter, 1.5x thick, sac 1.25x), turned onto the diagonal in the model itself (camera turns foreshortened it) | 32x29 beside 33x32 fang; stripes read at x1 | - |
| r7 | gear check: body/weapon 99-163 in special (sac into chest at the strike); strikes moved out and forward | first try left the elbow bent and the sac hidden behind the head | no thrust |
| r8 | strikes come DOWN from a high cock, fist at chest height, sac above the fist | arm out, sac clear, sting goes in from above: the scorpion picture | - |
| r9 | run: fist out and lower (sac cut the upper arm) | arm cut gone in the run | left hand still crosses the sting in the run |
| r10 | needle highlight: coloured the six faces apart, pale edge on the seen one; barbs darker | a glossy sting instead of a brown stick | barbs are plain |
| r11 | blow in one key (tip 133 units in it, real one-hand specials 139); deeper crouch | the lunge has force | - |
| r12 | barb left in the target only as his own is torn away, so the two never lie on each other | stab and splash, then the sac stays and pumps three times | on a big target it will sit inside the body |
| r13 | fist 3 further out; the point sways in the walk | clears every outfit's helm; hat brim of Ancestral touched at the top of the raise | - |

## The idea
A queen bee's torn-out sting, her venom sac still on it, held point-down beside the head like a raised tail. A bee stings once: the special drives it in and leaves one behind, pumping.
Three colour areas: amber sac with two dark bands, red-brown needle, one pale edge. 380 faces, 1 label.
Stand (it breathes, and twice twitches the point), walk and run carry it raised, attack = cocked high and driven down (42 cycles), special = up over the head, lunge, screw, tear out (72 cycles), with barb/ on the target.
Peers: Osmumten's fang (75+), Inquisitor's mace, Abyssal dagger. Block and turn-on-the-spot are the game's own (424 etc.).

## Worse than the real ones
- Surface: the sac is a plain faceted pear and the needle a smooth cone; real high pieces cut more planes and edges, and the barbs are two flat tabs.
- Straight from the front the needle is a thin upright line; straight from behind only the sac shows.
- From the wearer's left the sac hides behind the head.
- The reverse grip rests the sac on the forearm: gear check reads 73-80 units of cut line between arm and weapon in the special (real 0), and in the run the left hand crosses the sting (119, real 44 at most). BAD lines left standing for those two reasons.
- The special's arm does not turn the chest as far as the fang's special does; the walk is a stiff carry, the arm hardly works.
- The hit effect is longer (70 cycles) and louder than real one-hand hits (35 to 57).
- Not done: blind line-up, mesh cut beside a peer, anything in a running server. No one but me has judged it.

## Files
queensting/: build.py, moves.py, asset.json, weapon-m/f/i.bin, clips/; barb/ (effect). blocks.py + blocks.png + sting/ dipper/ thrust/: the blockouts.
board.png, board-play.png (3x and play size, both sexes, three real ones), board-large*.png, icons.png, <clip>-<view>.png/.webp beside real ones (-f woman, -outfits), barb/shot-*.png/.webp (target; real Abyssal dagger special below), barb/look-impact.png.
Made with: the frozen kit v19 and its own client renderer; Python from D:/work/adapter-step0/venv, NumPy 2.5.5, Pillow 13.0.0. Blender not used.

Export tried once (into scratch, then deleted): 380 faces, 3.1 KB a sex, five clips on skeleton 0, nothing reported over a limit. The tsps special example was not edited for the barb effect.
