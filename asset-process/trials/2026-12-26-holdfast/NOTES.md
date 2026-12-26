# From one painting to a game's thing: does the sculpt hold for what is not a creature?

26 December 2026, 02:02 to 03:40. Ten pieces for Holdfast, each made BOTH ways from the same painting: from a sculpt (`pieces/`), and by hand by a fresh maker with the kit's chapter (`hf/`, chosen ones in `final/`). **See `sheets/all-ten.jpg` first.** Nobody but AI judges and I have looked; the owner has accepted nothing.

**The answer: it stands, and it loses.** Every sculpt became a thing that stands in the client, the fish rack too, which I had expected to fail. But the hand's was taken for the game's 98 times of 115 (23 Opus judges whose known one was found, 1 void), and it costs only 3 to 14 minutes. **The painting is the lever, not the sculpt.** So the ten in `final/` are all the hand's.

| | sculpt : hand | how sure for the hand | hand: minutes, faces | sculpt: faces | what gave the sculpt away |
|---|---|---|---|---|---|
| Lee house | 0 : 12 | 86 | 7, 736 | 1,000 | door stones melt into one, torn turf, a rock heap behind |
| Rimmed table | 0 : 12 | 89 | 3, 516 | 422 | bowl and jug crumpled |
| Islander | 0 : 12 | 86 | 13, 946 | 808 | no face, spikes at elbow and heel |
| Gale mill (turns) | 2 : 9 | 86 | 8, 866 | 740 | half barrels torn inside, plain drum |
| Hooded chair | 2 : 9 | 81 | 6, 624 | 354 | gap at the back, which I had patched |
| Fish rack | 2 : 9 | 79 | 5.5, 832 | 611 | fish are lumps without eyes |
| Keel shed | 2 : 9 | 79 | 7, 704 | 519 | planks gone |
| Storm hood | 3 : 9 | 75 | 14, 276 | 296 | flat eye plate, ragged collar |
| The Foothold | 3 : 8 | 64 | 13, 326 | 232 | muddled stone |
| Lee lamp | 3 : 9 | 62 | 5, 367 | 224 | bare hole, one-coloured flame |

**Where the border runs.** Not between hard and soft, nor thin and thick: between ONE LUMP and WHAT IS BUILT OF PARTS. One lump with one mark on it (lamp, Foothold, hood) comes nearest, and lives at the game's own number of faces: 135 for the lamp, 123 for the Foothold (`sheets/ladder.png`, untouched). What is put together (table, mill, shed, laid stones) needs two to four times its peers' faces, because the sculpt spends them on rounded edges and hidden walls. What is round and regular (bowl, jug, barrel) goes crooked first; a face is lost at any number. Straight edges can be had back by rule, hollows stay open.

**What it costs.** A painting 40 to 48 seconds, 8 of 8 good at the first go. A sculpt half a minute to 77 seconds; 8 made of the 10 allowed, 8 of 8 stood. **Two things in one painting, far apart, give two whole things from one sculpt** (chair and table, lamp and hood). Tools and mending for all ten took me about 45 minutes together; I did not clock each piece apart. The hand: 82 minutes for ten, 90,000 to 180,000 tokens each.

**What had to be mended,** all in `pieces/*/build.py`: paints given by hand (the sculpt's come out far too dark: hull 12, 9, 7 for a painted 123, 109, 92); the painting's slant taken for a slope (rack: one post 40% taller); looking 22 degrees aside (hood); inventions at the back (a blind opening in the chair, a second stone pile on the house); the stone floating off his back; wheel swept past its tiles; islander's arms brought down to the player's skeleton (he walks, but spikes at the elbows).
**Found for the tool** (`tools/thing.py`, a proposal): reduce the sculpt CLOSED, as it comes, and take the unseen away afterwards. The kit's cut of the inner walls first leaves torn rims: the shed could not go under 2,287 faces, then it went to about 320. And points doubled at edges over 45 degrees give clean planes on an object; the kit's `combine` welds them again, and so does the client on worn things (a maker found that).

**What stands against it**
- Judges see mess, not the hand of the game (`ERAS.md`). 98 of 115 says "cleaner", no more. Makers and judges are the same kind of model.
- Two of the 23 took nearly every sculpt piece, because the rougher one seemed the thriftier. With them out it is 97 of 105.
- I mended a few minutes a piece. An hour a piece might turn lamp, hood and Foothold; I would not spend it.
- After the count I made in `final/` the turf and straw duller and the shed 12 units narrower; the judges saw the brighter ones.
- Not asked: ours beside a real one (the director's advice; `sheets/beside-real.png` is there, looked at by me: they sit well, paler in the grey and with 1.3 to 3 times the faces). The place was not judged. The makers were told not to look into other folders; I did not check it.
- My order for the mill said open mouths first; cups turn round backs first. Turned in both.

**Weak in the ten:** from the play camera the house's roof hides its door; the rack's fish seem to hang when seen from in front (place it side on); house 79% flat shaded, on purpose; the Foothold cuts the hands twice as much as the Elder maul (male); the hood's slit is short in the icon; the woman's collar cuts her top in a two-handed swing.

**Holdfast** (`holdfast/`, `lay.py` writes it): three houses with their backs to the west, dry stone broken twice, the boat and the fish crowded in the lee, the mill alone in the full wind. Neitiznot, Jatizso and Waterbirth looked at first, `craft/laying.md` kept. Measured once: 87% touch another, 33% turned the commonest way, 27% of the ground bare. Weak: the shore is cut in teeth, little lies on the ground (5%, real 26 to 54), the third house stands whole though it should be cut by the edge.

**Files:** `THINK.md` (thought and expected first: I had expected the sculpt to win the house, and to get 20 to 50 of 100 beside real ones), `paint/` (pictures, `style.txt` the prompt), `sculpt/`, `pieces/`, `hf/`, `final/`, `sheets/`, `answers.csv`, `judges/`, `chapters.md` (what object.md, gear.md and figure.md should say).
