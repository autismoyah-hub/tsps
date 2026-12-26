# A place where one works: a person, a thing, a trade, what one earns

For a fight begin at `craft/encounter.md`; here nobody dies. This chapter says in what order the others come and what holds the pieces together. One has been made: **Osric's bell yard** (`trials/2026-12-23-fresh-place`), by one maker of the cheaper kind in 75 minutes: person 2 of 8, thing 3 of 8, yard 2 of 8, window 3 of 8, reward 0 of 8 found. Live since 23 December, everything in it at the first start.

## The order

1. **One sentence: what the HAND does to what, and what comes out.** "A new bell is knocked out of its coat of clay, band by band, where the clay has cracked." The trade gives the person, the room and the reward; if one of them does not follow, change the sentence.
2. **The act as a table, before anything is modelled:** stage | how the thing looks | what one sees that says "now" | what the hand does | what a wrong hand costs. Three to five stages. **What can go wrong must be seen coming,** or it is luck, and cost something one sees. Is there something to decide? As made, Osric's was: wait, then click the one crack there is. **What helped, by data alone: the good moment moves on.** The crack runs down, crown, waist, lip, and then into the bell; one blow at the lowest place it has reached takes off all above it. Strike now and be sure, or wait and have more. Then reckon what each way brings (`trials/2026-12-23-fresh-place/server/pay.py`): the bold way must pay a little more and be spoilt often (a third here), or there is nothing to weigh.
3. **The hand.** `osrs.py work hands smith` lists the game's clips and what each puts into the hands: 898 brings its own small hammer whatever one wears, 8894 is the same blow with the tool one wears, 401 needs one, 899 empties both. A blow of your own: `craft/player-motion.md`. The effect comes with the tool, not with the click: 898 lands at cycle 20, so `"at": 1`.
4. **The thing** (`craft/object.md`): one state a stage, told apart by SHAPE at play size, all of one footprint.
5. **A window only if the hand must choose WHERE or WHICH** and the thing itself cannot be clicked there; the smoke stump has none. Then `craft/interface.md`, one state a stage. It shuts when somebody speaks: what was done is seen on the thing. **It opens in the middle of the screen, over the visitor, the thing and every blow:** `"at": [-121, 0]` stands it to the left.
6. **The person** (`craft/figure.md`): beside the thing, not before it. How it is done, a line when it went right, one when it did not, one with the reward; 160 letters at most.
7. **The room last** (`craft/laying.md` first, then `craft/room.md`; beside a real one of its kind: `craft/blind.md`): the real place of that trade first (`scenery where`). `osrs.py scenery placing` says whether it is laid as real ones are. From the gate to person and thing the way is free, and a free tile lies beside both.
8. **What one earns:** something of the trade (`craft/gear.md`), after so many, or a little each time. An option of its own ("Ring") is there in the pack only, not when it is worn; its clip puts the thing in the hand (`work adopt` sees to it).
9. **Put together:** export all of it side by side (the place with `--states`, the window with `ui export`), `osrs.py work begin EXPORT`, fill in `work.json` (its form: top of `kit/osrskit/work.py`), `work check EXPORT`: five visitors try it, right, wrong, one who walks off, two at once, a full pack.
10. **`osrs.py work film EXPORT right`, then `wrong`.** Look: does each stage differ from afar, does what flies off come with the blow, is the wrong one understood without reading?
11. **Blind** (`craft/blind.md`), each part among its like.
12. `osrs.py work adopt EXPORT DEST`: free numbers, free ground, one plugin for all such places (`kit/extra/Work.plugin.js`). Then into a server (`craft/server.md`).

## What it hands over

`person/`, `thing/` (its states), `effects/`, `window/`, `room/`, `reward/`, each with `asset.json` and `build.py`; `export/` with one folder a piece and `work.json`; the script that fills it in; `work-right.mp4`, `work-wrong.mp4`; `README.md` (what one does there, what is weak, what is unchecked).

*Against:* one place, one maker, no visitor but a test player. A stage that must not run on in an empty yard says `"held": true`.
