# How an asset is made

One process for every kind of asset; the craft of each kind is in `craft/`. **The goal:** original assets that people cannot tell were not made by Jagex. **Only the owner accepts an asset.** A clean check, a good number, your own opinion or another agent's praise means "ready to show".

*Version 2, 26 December 2026.* Written anew after a night in which a dozen things we had believed were tried properly and half of them fell. What a page here calls "found 3 of 8", "passes" or "not told from a real one" came from a question that turned out blind: it proves nothing (`craft/blind.md`). The older text: `archaeology/METHOD-until-26-december.md`.

## What stands behind it

1. **The idea and the face decide more than the surface** (442 verdicts of the owner). The liked ones can be said in five words: a crab wearing a shipwreck, a severed hand with an eye. The disliked ones are the plain animal or the plain knight with decoration added.
2. **Few things, few paints, big planes.** When Jagex draws a creature of the later game anew for Old School, half of what it wears goes, about eight tones carry it, one loud colour stays at most. What gives ours away is LOUD: stuck-on things, a second bright stuff, too many ideas.
3. **One good painting and two makers** beat every other beginning tried, in 10 to 25 minutes a body (`craft/painting.md`).
4. **A place is known by how it is laid,** and one page of words teaches that (`craft/laying.md`): with it judges took the real place over ours 17 times of 32, without it 47 of 48.
5. **In a blow the body strikes, not the arm;** in a warning it stands dead still (`craft/motion.md`).
6. **No number and no panel has ever predicted the owner.** Numbers find faults; pictures beside real ones judge. Where measure and eye disagree, the eye has been right.
7. **Restart, do not repair, what was rejected.** Every big jump was a fresh start. A finished piece gets one kind of mending only: a named PLACE that is wrong.
8. **Nothing rushed.** A first build that is shown is a wasted showing.

## The steps

Work in a folder of your own with `asset.json`, `build.py` and `notes.md` (one line a round: what changed, what the picture showed, what is worst now).

**1. One sentence.** What it is, where it stands, what it does. Decide which of the two it is, for one thing is never both:
   - *quiet*, to be believed: a plain animal, thing or person of a kind the game knows, with one small change in its OWN parts, or none (half of all creatures in the game). If it is strange, then in what it DOES (a plain troll who fights in his sleep).
   - *a scene*, to be wanted and told to a friend: one strange thing that is the body itself, not something carried by it.
   Twenty scenes in a line each, then choose one; for an area twenty places first (`craft/ideas.md`, `craft/painting.md` 1). Nothing of an earlier piece of ours.

**2. Look at the real thing.** `osrs.py find "cow,goat"`, then `osrs.py study ID,ID,ID` on 3 to 5 real assets of the same job and size, of the years since 2019; `osrs.py moves ID` for what moves. Open the pictures. Write for each: its silhouette in three words, where light and dark lie, how the head is made, what it has that you would have forgotten.

**3. One painting** in flat facets (`craft/painting.md`), looked at until nothing on it could be taken away. *No picture tool?* Three blockouts of the one sentence whose black shapes differ (150 to 500 triangles, three paints, ten minutes each: `examples/first-blockout`), chosen by eye at play size. *A place* has no painting: `craft/laying.md`.

**4. Build it,** true to the painting, from explicit numbers in `build.py`. The whole outline first, right from every side; then the planes; then the head; then the paint; small things last. **For anything that matters two makers who do not see each other,** and the better one is taken. Never decorate a form that is wrong.

**5. Look, name the worst, mend it.** `osrs.py build X`, `osrs.py board X` (beside its peers at x3 and at play size), `osrs.py close X` for the head, and once from above and below. Write the single worst thing in words a player would use; mend that; keep it only if before and after show it. Three to eight rounds. When the same complaint comes back three times in new words, the design is the fault: step 1.

**6. Make it move** (`craft/motion.md`): joints, then each clip beside a real one, then let it really walk and turn (`osrs.py walk X`). No idle stands like a doll.

**7. Check, then ask if you can.** `osrs.py check X`: mend every BAD line, or write why it may stay. A clean check says nothing about looks. Then this round against the one before: `osrs.py pair OLD NEW OUT [--clip attack]` with `osrs.py judge` (`craft/blind.md`).

**8. Say what is worse than the real ones,** by part, in the notes. Hand over: the board, the play-size board, the films, the source, the painting.

**9. When the owner has accepted it:** `osrs.py export X DEST` writes the game's own files and what a TSPS server takes; `craft/server.md`.

## Showing

In the game's own client at play scale, beside real assets of the same job, same pose and camera, every side, and film at real speed for anything that moves. The finished piece in the middle, its painting beside it: "concept not shown" was the owner's commonest complaint. Never a blockout alone, never a still of something that moves, never a piece without its references. What is met by the dozen, or walks a street, is shown so: `osrs.py group X*4,Y --at quay`.
