# Wrackhaven Salvage: what a server has to do

Group 30900, a window (not an overlay). `tidetown/tsps/30900.json` is the component file for `registerCustomInterface`;
`tidetown/tsps/30900-states.json` has the names of the 190-odd parts a server changes and the calls from each shown state to the next.
Those calls were replayed here from the first state: all 16 steps give the pictured state to the pixel (`replay.txt`), items left out.
**Never run in a TSPS client or server.** Component numbers move whenever the source changes, so use the names, and re-export after every build.

## Rules

| What | Rule |
| --- | --- |
| Houses | Fish stall, Alehouse (dry from the start), then Smithy, Chapel, Counting house. `n` = houses dry |
| Water | ground of each house, in the town's own pixels: 56, 74, 92, 110, 128. `f` = goods in / goods needed for the next house. `tide` is placed at (0, ground[n-1] + round((ground[n] - ground[n-1]) * f)); with all five up it stays at 128 |
| Where it will fall | `mark` (yellow dashes) at (93n + 3, level with what is chosen); hidden when nothing is chosen or it would move under 2 px |
| Where it stood | `was` (grey dashes), same x, at the old level, on the reward panel |
| House names | `name0..4.dry / .next / .deep`: show one. `count1..4`: "48 to go" under the next house |
| Lit windows, forge, smoke | `lit*`, `forge`, `flame*`, `smoke*`, `catch*`, `ale*`: shown when that house is dry (names in the parts list) |
| Sparkle | `cheer`, on the risen panel only; placed at (93 x house + 3, ground - 45) |
| Middle | show one of `mid.goods`, `mid.paid`, `mid.risen` |
| Card `<i>` (0-4) | frame `frame<i>.up/.on`; name `good<i>.yes/.no` (grey when none carried); box `tick<i>.no/.yes/.done/.none`; lines `want<i>.n/.done`, `have<i>.some/.none/.give`, `pay<i>.each/.sum` |
| Card texts to send | `title<i>` and `titleoff<i>` (the two colours of the name), `need<i>`, `carried<i>`, `giving<i>`, `price<i>`, `value<i>`. Reward panel: `coins`, `paidfor`, `paidline` |
| Buttons | `all`, `hand`: looks `.look.off/.up/.over/.down`; hide `all` outside the goods panel. Texts `all.<look>.text` (Tick all / Clear all), `hand.<look>.text` (Hand in / Carry on) |
| Footer | `msg`: "N more goods raise the X." / "N goods for C coins." / "They need nothing you carry." / "Nothing to give. Try the wrecks." / "Coins are in your pack." |
| Ops on a card | Choose (toggle all the player can give), Give-1, Give-5, Give-X |

## Items (the export lists the slots, not what goes in them)

Ten 1x1 grids in this order: the five cards, the coin picture, four wares.

| Slot | Item (cache 239) | Pays |
| --- | --- | --- |
| card 0 wreck timber | 32847 | 45 |
| card 1 red coral | 31484 | 120 |
| card 2 seaweed | 21504 | 8 |
| card 3 oyster pearls | 413 | 400 |
| card 4 sealed bottle | 31992 | 900 |
| coin picture (reward panel only) | coins; pictured with 1004, send 995 with the sum | |
| wares (risen panel only) | 2347, 2349, 2351, 2353 | |

Card slots are filled only while `mid.goods` shows. These items stand in for the sea-bed goods: a real content pack would make its own five.

Needs used in the pictures: Smithy 30, 12, 15, 6, 3 (66); Chapel 40, 8, 30, 10, 2 (90). The Counting house list is not designed.

## Not covered by the export

- **Pointed at and pressed** need the client: a script on mouse-over/leave and on click that swaps `hand.look.*` and `all.look.*`. A server cannot see a pointer.
- The water moves in jumps of one game tick; the pictures use one middle step (`fall`, `drain`).
- The risen panel's words are written for the Smithy; the texts are named (`risen.title`, `.line1`, `.line2`, `.next`, `.sells`) so the other houses can set their own.
