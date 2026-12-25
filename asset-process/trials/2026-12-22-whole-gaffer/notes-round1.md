# Glass-village boss: notes (one line per round)
Start 2026-12-22 09:50. Hand over by 17:00. Folder E:/unified-scratch/night/whole. Scratch: ./scratch (delete at end).

## Real bosses looked at (look/study1,2.png)
Eldric (cyan crystal man, one staff far out), Amoxliatl (pale spirit), Yama (red/black, great wings), Sol (gold gladiator, shield halo), Muspah (teal hood-head on pale grub), Gemstone crab (carried crystals).
Taken: Kephri=beetle on ball (so a beast carrying a ball in front is out), Leviathan=lure.

## Blockouts (look/blocks*.png)
r1 A bellows-beast on arms, A2 upright bellows, B beast blowing a bulb at its snout, C cheek-bags, D furnace-belly giant.
r2 A3/A4/A5 bellows variants: spider-like, faceless. r3 J brute with a blown-glass head and a bellows on its back: strongest.
r4 J3 low hunched, J4 head hung from a swan pipe, J5 squat. J3 chosen. r5-6 face cut into the head read as a jack-o-lantern.
H1..H4 heads: a flame with a face INSIDE an aqua glass bulb reads as glass and as nobody else's. H4 chosen.
Glass needed: alpha by facing (clear in front, strong at rim) or orange reads green.

IDEA: The last glass-blower never stopped blowing: now his breath is a living flame inside a bulb of glass, blown out of a headless brute that pumps it with the bellows on its back.
Name: the Gaffer.
## Build rounds (boss/)
r7 first real build (one skin, bellows, pipe, glass, flame, man): reads; glass faint, shine blade, brass olive.
r8 brass warmer, bellows bigger with plain board; r9 paler glass, thick neck; flame tones smoothed.
r10 clips (idle, walk, gather, slam, breath/reblow, block, death): special reveals the old man. Man floated after burst.
r11 glass faces were not in their fade group (alpha passed to tri); man seated on the pipe lip.
r12 flame rooted in the pipe, walk bigger, hands follow forearm when raised; r13 shoulder/hip helper joints.
## Effects (effects/gather, slam, breath)
e1 gather (molten drop + splash), slam (3x3 square cracks, then glass shards), breath (ring round him, cracks out, ring coming in; burst of glass onto the floor, safe inside 600).
e2 breath widened (first ring hid under his fists; player ran into the shards). e3 gather sized to real pixel ranges.
## Lair (lair/)  "The Mother Furnace": he is its breath; it is built in his shape.
l1 first: ring of glass, face in the mouth, coloured ware; floor purple like him, outside bright snow "icicles".
l2 grey floor, figure lost its left half (mirrored outline not scaled; also separate overlay pieces fought the slabs).
l3 floor = one welded sheet with the figure and joints in it (Delaunay), cut by cells.
l4 arms recarved as two limbs with cuff and four-fingered fists (hewn blocks had read as rubble).
l5 darker outward, rubble, carvings, village with warm windows; arms and dome lowered after --stand.
Fairness: own BFS (lair/fair.py); 16 central places for him; special needs 5 warning ticks.
## Fight films (films/) r1: right answer renders. Camera brought in.
## Blind, middle round (boss, stills, blind/mid, 6 opus judges, company = big newer bosses)
ours picked 1 of 6 (m4, 55: "large regular faces, gold rings/bracers/back shield look like primitives, tidy and symmetric").
Others picked: Elder aquanite x3, Gemstone crab x1, Araxxor x1.
## Blind, final (model as handed over). All judges opus, fresh, 40 of 40 used.
final stills, kit framing: ours 1/8; real Yama in our place 1/6.
final stills, refitted framing (blind/framed.py): ours 2/4.
final walk, refitted framing: ours 0/5; Yama in our place 0/4.
r14 gob larger and lower (a gold drop before his chest; it was lost against the head), throw moves the whole body, attack alias for the server.
l6 stands of the game's snowy pines and dead trees outside, fewer crags, village closer with lit windows, bluer snow.
Exports re-made and checked: 343 files, 0 faults (export/exportcheck.py).

l7 wall darker and arms paler, the beyond darker (rings light 4-9 tiles out 57/36 -> 47/24, real 27/20).

## The hand-over
Idea: the last glass-blower never stopped blowing; his breath is now a living flame in a glass bulb, blown out of a headless slag brute that pumps it with the bellows on
its back, and it is his breath that keeps the village's furnaces burning.
Boss: The Gaffer, size 4, about five players high, 2,932 faces in the exported model (some 2,300 of them seen at rest), own skeleton of 35 joints (classic), 12 clips.

| Attack | How it is told in half a second | Answer | Special? |
| --- | --- | --- | --- |
| Gather | a gold gob swells before his chest and flies | Protect from Missiles | |
| Cullet | both fists up; a SQUARE cracks under your feet | step out | |
| Full breath | the bulb swells, an old man shows in it; a ring round HIM, cracks running out | run in under him | yes |

Place: The Mother Furnace: built in his shape (mouth with his face, two stone arms round the floor, two bellows); his bulb drawn on the floor. States: fire and bellows
roar at the full breath; at his death the fire sinks and goes out, bellows stop, the molten channel goes black.
He may stand on 16 central places (lair/fair.py; the kit's lair.fair agrees for the square: 2 steps). Special warning 5 ticks, square 3.

## Worse than the real ones (maker's view)
Boss, body: slate in few close tones and hard flat facets; arms are blocky, no muscle ledges as creature.md asks; legs small and lost behind the arms; feet weak;
the shoulder seam opens 11-12% when both fists are up (real peers 6%).
Boss, trim: collar and cuffs are plain yellow bands (judges named them twice); the outer bellows board reads as a shield from some sides.
Boss, head: from side and rear the glass is faint and the flame reads olive through it; the pane of light is a white patch from the front; the face is simple and near a
jack-o'-lantern when the glass is not seen.
Motion: walk is modest and seldom seen (he is held to a 4 x 4 area); no weight in the footfalls; the thrown gob is a plain lozenge; the old man is thin and dim at play
size; in the death the bulb simply swells and goes, no pieces fall in the model.
Effects: glass shards are one cyan and read as crystals; the splash on the player is small; the ring is a compass circle, flat; nothing is left on the floor after any blow.
Lair: the arms still read as jointed pipes with a fist more than as arms (paler than the wall since l7); mountains are dark pyramids; houses are boxes; floor and outer rings too
bright beside the real rooms (middle 74 against 61, the first tile beyond the floor 75 against 42); 46,500 faces against a real middle of 92,000; bellows half hidden behind the dome;
from the north the dome and arms fill the foreground.
Fight and server: no sounds; films say the player's answer in captions (no prayer icon, no hit splats); no two-player film; nothing has run in a server.
