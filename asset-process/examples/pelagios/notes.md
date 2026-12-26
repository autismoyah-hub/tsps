# Pelagios

A drowned beast that wears its own reef and hunts with two lamps. Five tiles, melee: fist slam, bite, and a call of the lamps that warns of the special.

| round | changed | picture showed | worst now |
|---|---|---|---|
| 1 | sculpt reduced whole to 4,000 faces, five materials | reads as a boss beside Cerberus at once | red rags for coral, teeth gone, no eyes, sky-blue hide |
| 2 | coral, teeth, lamps lifted out and made by hand; eyes, jaw spikes, barnacles; hide darker and greyer | the face is now the first thing seen; holds beside Cerberus | fin flat, no claws |
| 3 | fin ribs, claws, attack, bite, call, death | slam tells itself early; death lies down | tail stuck up at the end; 4,000 crossings from buried layers |
| 4 | faces nothing can see culled (41%), the count spent on the visible skin; tail laid on the floor | 3,836 faces, real bosses 3,000 to 3,900 | see below |
| 5 | weighted skin instead of one joint a vertex, same clips | elbows and hips bend like flesh; edges opened past double: slam 32 to 0, death 73 to 11 | see below |
| 6 | `planes(28)`: near-parallel facets drawn into common planes | back plates and thighs are decided planes now, the face unchanged | shoulder and forearm plates still busy |

## Worse than the real ones

- Shoulder and forearm plates are still more triangles than Jagex would draw.
- From behind the hide is close to one colour.
- No effects yet: floor marks for the slam and the lamps belong with it. Never shown to the owner.

`raw.glb` and `concept.jpg`: December, TRELLIS.2 from an own concept (the earlier model from this sculpt had a real animal's skeleton; none of it is used here).

## Attacks (`effects/`, craft/effect.md)

Special, with the `call` clip: **lamps** (120 cycles, four ticks) then **jaws** (48). Its two lamps lay two lights on the floor; they slide together on your tile, a pit opens, tooth points show, and a mouth shuts through the ground. Slam, at cycle 45 of `attack`: **wave**, a ring of sea water that runs two tiles out. The first wave was a bathtub: its wall thickened as the ring grew. A running crest must keep its thickness, so its inner side gets a larger scale than its outer one.
`osrs.py effect film examples/pelagios/effects` shows it with Pelagios as the caster. Worse than real ones: the jaws have fewer torn pieces than Yama's fire; the wave is larger on screen than any peer measured (it is an area attack).

## Walk and attack made again (22 December, the study behind `craft/motion.md`)
Walk: real footfalls and `carriage`, 64 cycles in place of 56; the limbs close under the body and open again as Callisto's. Attack: `strike(..., 'rear', paws=(.8, -.1, 45))`: it sinks first, stands higher, lands deeper and further ahead, the hind feet follow; still at cycle 45, so the wave fits. Left as it was: `attack2` (the bite) moves only head and neck, and `check` says so.

**26 December 2026: the attack was made again after the build** (`archaeology/W11-construction/strike`): `osrs.py struck examples/pelagios attack2 --after 34 --blow 6 --out examples/pelagios`, once. Whoever builds this piece anew brings the old attack back and must run it again, once.
