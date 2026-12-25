# Rimeglass (r601)

**Brief.** A dead king's skeleton locked in blue glacier, crowned in iron, whose wings are the fortress's own leaded ice windows. Last boss of a frozen fortress; five tiles; walks; rakes with claws; raises the windows, then brings them down.
Three sentences tried: (1) an ice king with bat wings (job + adjective: thrown away); (2) a corpse that is melting out of its armour; (3) the one above, kept: the strange thing is that the wings are WINDOWS (black lead, panes of ice).

**Peers looked at** (study/a.png, b.png)
- Yama 14176: hunched ram, wings as shoulder cloak. Dark body, head brightest, ribbed wings are the rear. Head low and forward, one foot ahead, axe across.
- Sol Heredit 12821: lunging gladiator; shield behind head; wide calm planes, clean plate edges.
- Skotizo 7286: thorned crab-man; claws hang wide; see-through wing panes; black/violet only two families.
- K'ril 3129: bull with blades; neck horizontal; wing panes see-through; ground shadow.
- Kree'arra, Muspah, Graardor, Zilyana: wings fall DOWN past the body, big clean panels; ground shadow.
Common: nobody stands straight. Knees bent, head in front of the chest, hands off the hips, one foot ahead. I would have forgotten that and the shadow.

**The sculpt judged as a drawing.** Strong: black/ice contrast, the leaded wings, skull and crown, ribs, pauldron with ice growing through it.
Wrong for the game: stands like a doll (straight legs, arms at 45 degrees); wings a flat board 20 units thick (vanish from the side); head and hands too small to read; iron underpants and bare buttocks; fingers, ribs, crown points too thin for the reducer.

| round | changed | picture showed | worst now |
|---|---|---|---|
| block | three blockouts from the sculpt: A as drawn, B hunched with raised wings, C hunched with wings wrapped down (block/B/board.png) | A is a doll with a board on its back, gone from the side. B has the best first glance; C has the best side view. Took B's stance and height with C's sweep | boots and hands do not survive a whole-sculpt reduction: armour, wings, head, hands get made by hand; only the ice body comes from the sculpt |
| core | tried the ice body as a reduction of the sculpt with armour lifted off (core.py, study/core.png) | thighs like cushions, torso lost its waist, arms full of slivers; the skin under the armour does not exist in the sculpt | dropped. The body is now one hand-drawn skin through sections MEASURED on the sculpt (measure.py), armour and wings traced from it |
| 1 | whole king drawn by hand on the sculpt's measures: ice skin, pale ribs and spine, iron, traced wings bent round, skull and crown (3,020 faces) | reads at once beside Yama and Skotizo; wings hold from every side now; skull is the first thing seen | too tall (925); ice is swimming-pool cyan, toy-like; stands square |
| 2 | 837 high; ice at saturation 3 and darker; bones warm white against it; sockets twice as big, third "eye" gem gone; ice cluster large on his left shoulder only (the one difference between sides) | face reads at play size from the front and the front three-quarter; colour no longer a toy | stands square until it has clips; bones a little buttery; you could see through the collar of the far pauldron |
| 3 | clips: idle, walk (72), rake (88), warning (120 = 4 ticks), slam (84), death (167); arms solved from the hand (`reach`), feet planted | walk and death hold; the death lies down as a broken window; the warning opens the wings wide | the rake is hidden behind his own wing; the slam ends as an umbrella over his head, nothing hits anything |
| 4 | big attack rethought from the idea: light comes into the windows during the warning (bright second sheet of panes, faded in by face label), then the two windows SHUT round the player and both fists land. Rake: less twist, own wing thrown back | the warning is readable from any side; the shutters are a move nobody else has; the rake arm shows | arms a little short for the reach; hidden sheet costs 128 faces |
| 5 | death: wings' lying angles searched (lay.py) so they lie flat to each side instead of 200 units through the floor; legs go back along the floor, hands and feet kept out of it; ends at 22% of standing height | reads as a broken window over a fallen king | thigh plates stand up like fins at the end |
| 6 | shin plates and lighter front plane on the greaves, knee plates nearer the leg; walk's wing sag halved so idle to walk cuts less; compared with K'ril's attack and Yama's walk (motion-*.png) | legs no longer plain stovepipes; gather, one-key strike, long return like K'ril's | see "worse" |
| 7 | jaw opens wider at rest; everything rendered again | teeth and dark of the mouth show from the three-quarter | see below |

## Worse than the real ones (nobody but the maker has judged this)
- **Belly, thighs, upper arms:** plain round tubes of one tone. Yama's shoulder and K'ril's back have decided muscle planes; ours have none between ribs and belt.
- **Wing bones:** even tubes from end to end. Yama's have knuckles, thorns and a change of width.
- **Hands:** four fingers of nearly one length, like a comb; no knuckles.
- **Paint:** 46 colours, 28 to cover 90% (peers 20 to 29, and 8 to 11). The many tones of the panes make him busier than they are.
- **Pieces:** many separate closed parts (largest shell 16% of the surface, peers about 90%). About 2,600 face crossings at rest against 180: bones on skin, leads on panes, and the hidden light sheet. No flicker seen in the films, but not looked for on a live client.
- **Stance:** more upright than any peer from the side; head less far forward than Yama's.
- **Side view of idle and walk:** the wings are still nearly edge-on for part of the clip.
- **Motion:** idle to walk cuts by up to about 230 units at the wing tips; panes between the first two fingers stretch when the fan opens (22% of body length); when he lies dead a wing finger is about 15 units in the floor.
- **Missing:** no floor mark, impact effect, second special, stagger or phase change. The windows' light is the only warning. No icon, sounds or server test.

## Files
`build.py` (runs `body.py`, `wing.py`, `parts.py`, `frame.py`, `pose.py`, `clips.py`). Tools of the round, not needed to build: `look_raw.py` (makes scratch/raw.pkl), `view.py`, `measure.py`, `core.py` (the dropped route), `block/make.py`, `lay.py`, `probe.py`, `cut.py`, `strip.py`.
Pictures: `board.png` (x3), `board-play.png`, `board-other.png`, `board-other-play.png`, `close.png`, `reel.png/.webp`, `walking.png/.webp`, `motion-*`, `joints.png`, `rounds/` (earlier boards).
`warn` ends in the pose `slam` starts from: play them back to back. The claw hits at cycle 35, slam at cycle 5.

**Later round, attack and death made again with `blow` and `fall`** (craft/motion.md, Two legs). The old rake leaned over two nailed feet and he turned his back into his own wing; now the far knee comes up, the claw goes over the head and foot and claw land together. The old death crouched for 40 cycles and then lay down; now his arms fly up, the knees give, he falls on his face. What was left by hand: jaw, claws, the plates, and the windows, stood in the world so that the bent back does not swing them.

**22 December, evening: the attack is new** (`strike`/`blow` after the whole of a real one, `osrskit/follow.py`; `trials/2026-12-22-blows`). The old one was found by judges; `reel-attack.png` is redrawn, other pictures of the attack in this folder still show the old one.

**22 December, evening.** A real creature laid under the wings (warn, slam) and the walk (`osrskit.onto`, last lines of the script); names, lengths and hits as they were. The pictures and reels here still show the old movement. `trials/2026-12-22-moves2`
