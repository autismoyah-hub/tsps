# How an asset is made

One process for every kind of asset; the craft of each kind is in `craft/`. Nothing else is needed: no other folder of this repository, no earlier method file.

**The goal:** original assets for custom content that people cannot tell were not made by Jagex. **Only the owner accepts an asset.** A clean check, a good number, your own opinion or another agent's praise means "ready to show".

## What three months of the owner's verdicts say (442 judged items)

1. **The idea and the face decide more than the surface.** The liked ones can be said in five words (a crab wearing a shipwreck, a severed hand with an eye, a hooded cobra). The disliked ones are the plain animal or the plain knight with decoration added.
2. **One mass, carved.** Real creatures are one welded skin: 68 of 110 recent real ones are ONE piece, ours were 8 to 137. "A bunch of blobs stuck together" is what separate closed pieces look like.
3. **Few paints in big fields whose borders lie on edges of the form.** Three colours usually cover 90% of a real animal. Trim runs along the edge of two or three plates, not of every one. Marks have a name (eye, sock, blaze) or are not there.
4. **Start from something real or something liked.** Armour on a real set, figures from the game's own parts, a lair on a real place, creatures beside three real peers (real assets with the same job, size and build). Work drawn from nothing without opening the best earlier piece was the worst received of all.
5. **Restart, do not repair, a design that was rejected.** Every design improved by closing measured gaps on a rejected body got worse. Every big jump was a fresh start.
6. **No number and no agent panel has ever predicted the owner.** Sixty measures were held against the owner's grades and correlate at about zero, and the panel's favourite lost to pieces it had ranked lower. Use numbers to find faults and pictures beside real peers to judge.
7. **Nothing rushed.** A first build that is shown is a wasted showing.

> **26 December 2026: "found N of M", "passes", "not told from a real one" on these pages came from a question that turned out to be blind** (`craft/blind.md`). Low counts of that kind prove nothing any more, for any piece named here. What was MEASURED on real assets stands, and so does what was seen by eye.

## The steps

Work in a folder of your own with `asset.json`, `build.py` and `notes.md` (one line per round: what changed, what the picture showed, what is worst now).

**1. Brief in one sentence** (`craft/ideas.md`, counted on 363 real creatures; for a boss do step 2 first, or you will write one of theirs). What it is, where it stands, what it does to the player, its size in tiles. Then one of three roads:
   - *Something that must be BELIEVED* (new, 24 December; `trials/2026-12-24-gravel/believed.md`): the body plain all through, of a people or a kind the game has or could have, one skin, three paints, one and a half to two players high; a corner of the real map as it lies, nothing arranged round him; **the ONE strange thing in what he DOES.** A plain troll who fights you in his sleep was held for Jagex's own more often than real bosses nobody knows (56 against 42 of 100), and told to a friend first by 8 of 8; eight encounters of ours with the strange thing in the body, in places built round it, 22. *Against:* four judges took him for a real troll boss. **A second one, of no kind the game has** (`trials/2026-12-24-hasp/believed2.md`: Hasp, who holds two doors shut with his feet), stood at 46 beside real ones at 41, in another skin at 38 beside 43. How to ask: `craft/blind.md`
   - *Something of its own* (what is to be liked best rather than believed; half of all creatures): the ONE strange thing about it, in the BODY itself (a sun whose rays are arms, a beast that is its own reef), not carried by it, and seen as one body rather than two joined. If the sentence is an animal or a job plus adjectives or a SIZE, find a better one. One of its moves plays on the strange thing, the rest are ordinary. Write three, keep one.
   - *A plain animal, plain all through:* half of what stands in a real place is that. Do not decorate it.

**2. Look at the real thing.** `osrs.py find "cow,goat"`, then `osrs.py study ID,ID,ID` on 3 to 5 real assets with the same job, footprint and build. `osrs.py moves ID` for anything that moves. `osrs.py mesh ID,ID` on two of them for the part you find hardest: it shows how a form is cut. Open the pictures and write down, for each: its silhouette in three words, where the light and dark lie, how the head is made, how the legs leave the body, what it has that you would have forgotten. Newer models show the current standard: those with a model number (not a creature id; `study` prints it as `models`) above about 30000, and for line-ups the kit takes those above 49000. If an earlier asset of ours of this kind is in `examples/`, open it too.

**3. One painting, or three forms, before one body.** With a picture tool: `craft/painting.md`, the best beginning we know (26 December); build from it and go to step 5. Without one: A blockout is the whole thing in few triangles, without detail: 150 to 500 (a boss 300 to 900), three paints, right size, no clips; for a creature copy `examples/first-blockout`, thirty lines, a folder each. Draw THREE of the one sentence, ten minutes each, whose black shapes differ: another stance, another part that is the largest, the strange thing in another place. `osrs.py board A --versus B,C` puts them on one sheet over the peers. Look at the rows at play size, front three-quarter and from behind; two you cannot tell apart are one. Write down which you take, why, and what the other two were. In doubt between two ask judges (`craft/blind.md`, steps 1 and 2). If none is good, go back to step 1: a polished weak design stays weak, and what gives a blockout away no later work has hidden.
   **All four who made a creature from these pages alone left this out** ("the first form came out well and I went on") and then drew that one body anew two to five times, while judges found it up to nine times of ten. Half an hour here is cheaper.
   If an image generator is available, make a concept from the chosen blockout with the peers' pictures attached, and re-block what it changes. For a boss the concept can also become the body (`craft/sculpt.md`). Without one the blockout and a written part list are the concept. Keep it for the showing.

**4. Build.** From explicit numbers in `build.py` with `osrskit.sculpt` (see `craft/`). First the whole body with its big forms, one skin, right in black outline from every side. Then the planes. Then the head. Then paint. Small things last. Never decorate a form that is wrong.

**5. Look, name the worst, fix it.** `osrs.py build X`, then `osrs.py board X --versus LAST`. (LAST: before you change anything big, copy `model.bin` and `asset.json` to a folder beside it and set `"clips": {}` there.) Open the picture. Compare with the peers at x3 and at play size, view by view, and the head with `osrs.py close X`. Once in the middle of the work put `osrs.py mesh X,PEER --part arm` and, when it moves, `osrs.py motion X walk PEER` beside it: they named in two pictures what five boards had not. Write the single worst thing in words a player would use, fix that, keep the change only if the before and after show it. When the same complaint comes back in new words three times, the design is the fault: step 3.

**6. Make it move** (`craft/motion.md`). Joints first (`osrs.py joints X`), then each clip beside a real one (`osrs.py motion`), then let it really walk and turn (`osrs.py walk X`).

**7. Check, then ask, if you can start judges** (`craft/blind.md`; written anew on 26 December: the old line-up was blind). `osrs.py check X` compares ours with the peers under the same measure. Fix every BAD line or write why the peer does the same; a BAD that the picture excuses may stay when you say so in the notes. A clean check says nothing about looks. Then each round of finishing against the one before, still and moving: `osrs.py pair OLD NEW OUT [--clip attack]`, `osrs.py judge deal | answer | count`.

**8. Say what is worse than the real ones**, in the notes, honestly and by part. Then hand over: the board, the play-size board, the films, the source, the concept or blockout, the brief.

**9. After the owner has accepted it:** `osrs.py export X DEST` writes the game's own files and what a TSPS server takes, with sizes and limits; `craft/server.md` says what looks different there.

## Independent attempts beat directed repair

For anything that matters, give the same brief to two or three makers who do not see each other's work, and pick the best on one board. A finished piece gets defect fixes only: a named PLACE that is wrong (a heel behind the leg, a slit at the wing). A second pass to someone's list of faults made finished work worse five times in five.

## Showing

In the game's own client at play scale, beside real assets with the same job, in the same pose and camera, every side, and film at real speed for anything that moves. The finished piece stands in the middle and its concept or blockout beside it: "concept not shown" was the owner's commonest complaint about a card, and a blockout shown as if it were the work "an overall extremely disappointing demonstration". So never a blockout alone, never a still of something that moves, never a piece without its references. What is met by the dozen, or walks a street, is shown so: `osrs.py group X*4,Y --at quay` (or `cellar`, `beach`, or `X,Y,PLANE`), with a player, at the size of a player's window.
