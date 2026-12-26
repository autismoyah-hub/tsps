# Human figures (townsfolk, workers, guards, fighters)

Read `METHOD.md` first. **Do not model a body, and do not repaint a finely painted garment.** Dress people from the player's own kit: one garment there is ONE paint, seven parts and six numbers make a person in two minutes, and such people were found 3 times of 32 (`trials/2026-12-23-people`; real people in the same places 8 of 24). The three bodies we modelled were picked out by the owner at once.

*Counted for this page: 583 townspeople and 149 fighters since 2021 (all on the human skeleton), 150 and 40 of them looked at one by one, ten bosses of human form.*

## The order of work

**Since 26 December: one painting first (`craft/painting.md`), for a person too:** the kit man reshaped, the game's own head and boots, coat, straps and load of one's own: 13 minutes (`trials/2026-12-26-holdfast/things/islander`).

1. **One sentence:** who, and the ONE thing (or none: 29% of real townspeople are remembered by nothing). Then one line he says.
2. **Seven parts of one sex from the table,** in this order: head, beard, body, sleeves, hands, legs, shoes.
3. **Six paints** from two families of colour (below). `asset.json`: `models`, `recolor`, `head_models`, `"clips": {"idle": 808, "walk": 819}`. Nothing to build.
4. **The chat head from the table.** No guessing: the same hair, the same paints.
5. The one thing: one own model, or one real tool. Then, only for him who has one, a gesture.
6. `board`, `head --mood neutral,sad,happy --text "his own line"`, `reel`; each round against the one before: `osrs.py pair OLD NEW OUT` (`craft/blind.md`).

### The parts

| | Men | Women |
| --- | --- | --- |
| Head: chat head | 217: 55, 215: 53, 214: 52, 230 (bald): 63, 235: 67, 210: 49 | 390: 113, 393: 115, 391: 114, 378 (bun): 103 |
| Beard: chat head | none 246; 247: 79, 248: 80, 249: 81, 250: 82, 251: 83, 252: 84, 253: 85 | 437, always |
| Body | 28515, collar 326 | 18554, 18914 (to the waist) |
| Sleeves | short 26632, 26634; long 26619, 26630; bare 27139 | short 3476, long 3848 |
| Hands | 176, 177, 10218 | 353 |
| Legs | trousers 28285, 28346, 27639 (wide); torn 28212; shorts 28337 | skirt 14421, 14397; trousers 14423, 14395; torn 14424 |
| Shoes | 181, 185; bare feet 55108, 50914 | 358 |

Heads go with their chat head in 74 to 100% of the real people who wear them. More: `osrs.py parts ID,ID`.

### The paints: `[from, to]`

Shirt and sleeves 8741, legs or skirt 25238, belt 908 (11146 on some of the women's), shoes 4626, hair and brows 6798, cuffs 43072, 8078 or 7446, skin 4550 (leave it). A colour is `hue << 10 | saturation << 7 | lightness`.

- **Two families of colour hold .91 of the cloth** (middle one; greys count as one family), the largest .60. *Against:* a third of them have three over a tenth.
- **Dull:** saturation 2.7 in the mean. *Against:* one in four wears a third of his cloth at 5 or more.
- **Shirt and legs 8 steps of lightness apart** (middle one), a quarter under 4. So "blocks apart", as this page said, is not a rule.
- **The paint itself does not matter much:** the same kit woman in our paint 2 of 8, in a real woman's 0 of 8; a real woman's garments in our paint 5 of 8, in her own 4 of 8. *Against:* one woman, one cross.

## The one thing

| Remembered by (150 townspeople) | Share | | Fighters (40) |
| --- | --- | --- | --- |
| nothing, plain clothes | 29% | | 2% |
| a tool or weapon in the hand | 25% | half of them on another stand than 808 | 30% |
| a hat or hood | 18% | | 20% |
| a whole costume or uniform | 18% | | 45% |
| a load | 5% | | 2% |
| build, cape, stance | 5% | | |

*Against:* one pair of eyes sorted them.

- **One, not three.** Hat, net, drape and a tall pole gave Hesper away 7 times of 7.
- **It must not cover the body.** A door on a woman's back: life size found 5 of 8, a third smaller 3 of 8, arched 5 of 6, each time for its size and "no hand holding it". Real loads end at the elbow and the crown. Show the ropes on the breast. *Against:* the small door is a "panel" to judges; the life-size one is the better joke.
- **Tiny parts of many paints are what judges name, the game's own too:** a trinket at the hip, laces, speckled trousers. Real people whose parts have at most four paints were picked 16 times of 104, the others 53 of 202. *Against:* the newest real people have more of them, not fewer: 42% have at least one part all their own.
- What we made and Opus found: apron with pale patches that follow no edge, a bib that ends at the waist: single paints changed inside a garment of ten.

- **Made with `osrskit.sculpt`, one more model on the right label:** head 1, chest (all that hangs on back or breast) 8, right hand 27, left 28, held right 50. Draw a tool along the shaft of the still hand; its fist is at (-31, 96, 1).

## A gesture, a stand, a blow

`Player(figure='.')`, `craft/player-motion.md`. Examples: `latch/moves.py`, `swab/moves.py`, `examples/salt-raker/moves.py`.

- **808 and 819 are right for three of four.** All 44 plain ones stand so. A stand nobody else has: 3%.
- **Leave the hips where the real clip has them.** Six units lower, and skirt or shorts break into folds between the legs. Stoop with `torso` (minus 13 to 20), `head` back by .6 of it.
- **Do not turn a wrist far:** it turns about the hand's own points and the hand comes off.
- **The walk is 819 with other arms:** `for c, h, q in R.keys(819)`, the hands put where the load or tool is.
- **A blow is a whole real one:** `Player(real_weapon).keys(SEQ)`, every key, feet and hips and all; only what is in the hand is ours, aimed where the real weapon points (`swab/moves.py`, the great maul, 7516). Fable found it 5 of 5 and the real axeman with the same blow 4 of 5, for the same words ("the deep kneel"); Opus 0 of 5 and 0 of 5. *So:* a blow that kneels is noticed among people who stand, whoever made it. For a quiet one take 13130, 8288 or 11144.
- **What hangs from the tool** (cords, chain, rag): label 161, moved by `heldL`, laid from the collar in every key; then carry the game's block (420) and death (836) over too, or it stays in the left hand.
- **Attack company of people:** `lineup --attack` takes it by itself for `"kind": "figure"` (`moments.PEOPLE`): 11 fighters with NEW clips that fit what they hold. The clips of 2004 (390, 401, 428) are no company.

## The talking head

97% of townspeople have one, 70% of fighters. **`"head_models": [55, 80, "hat.bin"]`**: chat heads of the game by number, the figure's `recolor` over them, and models of yours. Leave the line out and `osrs.py head FOLDER` names the ones that go with his head and beard. `examples/salt-raker` has it without a line of code. Found: 2 of 12, real ones 1 of 8. A fringe over the eyes (115) hides the brows and was named in 7 of 26 answers, on ours and theirs: for one who has something to say take a free forehead. Two people on a sheet with one face void it.

- **Age:** the game's old women have young faces. Grey hair and brows; one step darker on the cheeks and under the eyes (`examples/widow-hesper/head.py`).
- A hat or pipe is a model of its own, made again at four times the size on label 15 (`examples/widow-hesper/head.py`), the hair pulled in under it: hair through a hat is the surest find of all (66, 77), on a real one. A tall hat pushes the chin out of the box: raise all of it.

## Bosses of human form

Another craft: ten of ten have a body of their own, seven on a skeleton that three others at most share; 950 to 4,400 faces, 15 to 66 tones, one to five models. `craft/boss.md`. A fighter of one tile is a townsman with armour: 53% have not one part of their own, a third of the parts are players' gear, 73% stand with 808.
