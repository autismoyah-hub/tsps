---
quest: Forgettable Tale...
key: forgettable_tale
status: untested
tested:
tester:
model:
commit:
cache:
start:
travel:
---

# Forgettable Tale...

## Against live

Compared with the seven public recordings found that play the quest, all on normal worlds. They agree wherever two of them show the same
thing, but for a tick or two in the dark of a scene.

| | Recording | World, revision | The quest |
| --- | --- | --- | --- |
| A | [`3038ef54`](https://rsprox.com/recordings/3038ef54154c46ea9989051591be23bb/?from=1400&to=6399) | 547, 242 | ticks 1400-6651: the start to the Red Axe's first talk |
| B | [`f0da29f3`](https://rsprox.com/recordings/f0da29f3acf84751a16bf9cf54d3e906/?from=10370&to=16885) | 377, 243 | ticks 10370-16872: the start to the end |
| C | [`327b24a2`](https://rsprox.com/recordings/327b24a21c014aa1ae5d4efdccc117b8/?from=100&to=2110) | 311, 243 | ticks 102-2104: the brewed stout to the end |
| D | [`13805143`](https://rsprox.com/recordings/138051431dec44398b88a3d836df84a0/?from=1370&to=1700) | 531, 243 | ticks 1371-1683: the start to the rowdy dwarf |
| E | [`179baf67`](https://rsprox.com/recordings/179baf6748454011ad1770edf5cf495f/?from=11660&to=11835) | 327, 243 | ticks 11662-11830: the end |
| F | [`462c4b27`](https://rsprox.com/recordings/462c4b27737d454a9931ec754ad71435/?from=3230&to=3600) | 311, 243 | ticks 3230-3582: Khorvak, Gauss and Rind |
| G | [`174c8983`](https://rsprox.com/recordings/174c8983604340598e46167e0051fae1/?from=9613&to=9790) | 351, 242 | ticks 9613-9786: back into the archive by the southern cart, and the report |

The quest is `server/plugins/quests/quests/ForgettableTale.Quest.js` with `server/plugins/quests/forgettabletale/`; the vat is
[Brewing](../../brewing.md)'s and the station's carts are the [Keldagrim minecarts](../../keldagrim.md)'. Checked by
`server/tests/forgettable-tale-*.test.cjs` (real Player, packets, plugins, cache and map); `forgettable-tale-playthrough.test.cjs`
plays it from start to end, each click once.

### Varbit 822 (varp 521)

| Value | Comes with | Ticks |
| --- | --- | --- |
| 10 | the player's Continue of "May Guthix protect you!", with the start message | A 1497, B 10459, D 1399 |
| 20 | "I'll shtop, right after you get me shome of the good shtuff!" | A 1603, D 1529 |
| 30 | the first Kelda seed, as his talk closes | A 1685, B 10629, D 1613 |
| 40 | "Thank you! Your advice is much appreciated!" to Rind | A 2640, B 11483 |
| 50 | the hops in hand | A 4559, B 13230 |
| 60 | the glass of stout | A 5849, B 14743, C 121 |
| 65 | the stout given | A 5906, B 14796, C 191 |
| 70 | the tale's last line | A 6010, B 14886, C 285 |
| 80 | the cart conductor's talk closes | A 6094, B 14970, C 357 |
| 100 | "Thanks! I'll investigate the tunnel immediately!" to the director, with varbit 825 to 1 | A 6201, B 15078, C 465 |
| 105, 110 | the first chasm's end; the way out of the Red Axe's room (ours: 110 at the end of their talk) | B 15428, 15556; C 796, 925 |
| 115, 118 | the archive; the way on from it (ours: 118 once its papers are read, 115 not at all) | B 15827, 15932; C 1184, 1239 |
| 119, 120 | the last chasm's end, and three ticks later, with varbit 825 back to 0 (ours: 120 alone) | B 16283, 16286; C 1527, 1530 |
| 130 | "Watch out kebabs, I come for you!" | B 16598, C 1865 |
| 140 | the reward | B 16859, C 2102, E 11830 |

The seeds' varbits: 829, 831 and 830 as each of the drinking buddies is asked ("I might... oh yesh", "Oh, I've got a sheed you
might like to borrow!" and the player's answer to Gauss's toast), 826, 828 and 827 with their seeds. Varbit 838 comes with the
beer. That Khorvak or Gauss has been asked is not saved: after a login they are asked anew.

### The Kelda hops and stout

The patch (varbit 823) is raked, planted, grown and picked as a hops patch: `Patch.ForgettableTale.js` has the ticks. The hops are
grown on the fourth of the player's five-minute growth ticks (A 2678-4328, B 11518-13167) and the stout done on the third (A
4677-5829, B 13369-14659).

### The archive's papers

A box, and with its Continue the paper (B 15887-15921, C 1195-1229): the employee records in 8910 at 1904,4967, the letter in 8914 and the
report in 8915. The crate of lists (8916) is not needed to go on (C 1232).

### The scenes

`Opening`, `Tale`, `Meeting` and `Pub.ForgettableTale.js` hold the timelines, `Scenes.ForgettableTale.js` plays them. A test run with
`FORGETTABLE_TALE_EVERY=1` leaves every talk and scene at every line and tick in every way.

| Scene | Ticks |
| --- | --- |
| From Veldaban past the statue to the drunken dwarf's door | A 1497-1565, B 10459-10527, D 1399-1477 |
| The toast with Gauss | A 2566-2572, B 11415-11420 |
| The drunken dwarf's tale | A 5948-5995, C 227-273 |
| The Red Axe's meeting, the chaos dwarves and Grunsh's spell | B 16283-16476, C 1527-1718 |
| The end in the Laughing Miner | B 16691-16859, C 1936-2102, E 11662-11830 |
## Not as live

- **The patch and the stout:** a swing of the rake that pulls nothing (A 2661-2669) is not there, and the stout's second stage shows
  halfway through its time, not with the first growth tick (A 4835). The archive book's later pages, which no recording opens, are the
  Wiki's words.
- **The opening plays in a private copy of the map (ours):** live has the real one, and so other players in it. Keldagrim's song starts
  with the player's line at the dwarf's door, where live waits for it to close (D 1482).
- **The end in the pub** is a tick or two shorter in the dark in C and E than in B; ours follows B. A kebab ends the quest as a beer does
  (the Wiki).
- **The closed tunnel** between the cart ride in and the last chasm has its junctions, platforms and boxes
  (`Junctions.ForgettableTale.js`), but each ride is a move to its end, the Red Axe's first talk is a talk and not a scene that is
  listened to, and the camera over each chasm is not there. Live refuses a teleport down there ("You cannot teleport from down here,
  you need to go back up to Keldagrim first.", A 7136, G 9783); here it is the only way out before the end, so it is allowed.
- **Not sent**, all shared code: busy (varbit 12393) with the talks, boxes and scenes, client scripts 4871 and 5931, and varp 456 at the
  reward.
- **Never recorded:** Veldaban's refusals, repeats and words after the quest, a second talk with the drunken dwarf, Rind or a drinking
  buddy who has not given his seed, Rind's letter and Elstan, lost seeds, hops and stout, the crate of lists and the journal. Those
  lines are the Wiki's, with the default chat head. So do the five directors, the conductors and the second rowdy dwarf and Gauss no
  recording talks to.
- **Ours:** what an interrupted talk or scene leaves behind (nothing goes on; a tale broken off is told again without another stout until the
  player logs out, and after that the barmaid gives another), the rowdy dwarf's five minutes, and his way of naming the items no
  recording has him ask for.
