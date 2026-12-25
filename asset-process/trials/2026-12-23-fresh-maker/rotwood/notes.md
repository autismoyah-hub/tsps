# Rotwood lizard: notes

Brief: a swamp lizard that is a fallen, rotting log. It lives at a swamp's edge, is 2 tiles, and bites with the sawn end of the log.
One strange thing: the whole form. Own skin (1,276 triangles with teeth) on the Grimy Lizard's skeleton (13029).
Clips are Jagex's own: idle 11044, walk 11043, attack 11045, death 11046. No defend clip: the real Grimy Lizard has none either.

## Rounds
- r1: lizard-shaped log skin. Read as a brown-green lizard, not a log.
- r2: thick trunk, sawn end with grain rings for a face. Reads as a log. Moss in bands, rings like a target.
- r3: labels put on the real joints (rings at the pivot places): skin openings mostly gone.
- r4 (after 4 judges): see-through ground disc removed, moss made one cape, shelf fungus cut to one.
- r5 (after 12 judges): last fungus removed.
- r6: sawn face made a whorl with a split in it (it read as a pig's snout from the front); shoot shortened.

## Judges (judges.csv, fresh Opus and Fable agents, one sheet each)
Final build, standing: picked in 0 of 16 sheets (12 with one company, 4 with another).
Attack: picked in 1 of 3; the real Grimy Lizard with the same clip in its place 2 of 3.
Read the 0 with care: most picks went to a plain one-colour real animal on the sheet (crystal-blue Cave crawler, grey Impaler
deer, the hippo), which shields ours (blind.md, "Shields"). In the same place a real Grimy Lizard was picked 1 of 6,
with the earlier company and an earlier build of ours as the reference. The earlier build r4 was picked 1 of 6.

## Worse than the real ones
- The face: from straight ahead the sawn end is still the brightest thing and can read as a snout or a painted disc.
- Branch stubs and the leaf are straight, plain posts; judges who listed ours second named "stubs added on" and "abrupt moss".
- Paint: lightness jumps 3.1 steps inside a paint (new real ones 0.4 to 2.0), from the bark strokes. `.even()` not tried.
- `check` BAD left: 45 to 85 faces fold in idle, walk and death (peers at most 18), mostly in the head (label 56);
  parts pass through each other (247 faces at rest, peers at most 30: teeth, eyes, stubs); 53 open edges at roots of
  twigs, stubs, leaf.
- In the death the lizard rolls on its back and the stubs and leaf go up to 46 units under the floor before it fades.
- The attack is the lizard's own curl and tumble. A rigid log bending into a ring is a fair thing to dislike.
- 95 units high and 287 long against the Grimy Lizard's 48 and 269: it is the bulkier animal of its family.

## Not done
Nobody watched the films at real speed (they were judged from strips). Not tried on a server. No independent second maker.
Only the owner accepts; a judge's pass means "ready to be shown".
