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

Compared with the seven public recordings found that play the quest, all on normal worlds. They agree on every line,
head and value cited here that two of them show.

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
`server/tests/forgettable-tale-*.test.cjs`: `forgettable-tale-playthrough` plays it from start to end by the client's packets, each click
once; `-talks` and `-old-saves` talk by packets too; `-talk-exits` starts some boxes and rides from the plugin's own events, and
`-chat-heads` gives the page's lines to the dialogue player one after another.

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
| 119, 120 | the last chasm's end, and three ticks later, with varbit 825 back to 0 (ours: 120 with the last line of the Red Axe's meeting, and 825 stays) | B 16283, 16286; C 1527, 1530 |
| 130 | "Watch out kebabs, I come for you!" | B 16598, C 1865 |
| 140 | the reward | B 16859, C 2102, E 11830 |

The seeds' varbits: 829, 831 and 830 as each of the drinking buddies is asked ("I might... oh yesh", "Oh, I've got a sheed you
might like to borrow!" and the player's answer to Gauss's toast), 826, 828 and 827 with their seeds. Varbit 838 comes with the
beer. That Khorvak or Gauss has been asked is not saved: after a login they are asked anew.

### What each recording shows of the talks

| Talk | Ticks |
| --- | --- |
| Veldaban's offer | A 1395-1493, B 10359-10456, D 1291-1395 |
| the drunken dwarf, without and with the beer | A 1565-1681, B 10527-10626, D 1477-1609 |
| the rowdy dwarf's request: "some broken glass", "a white apron", "a brown toy horsey" | A 1728-1768, B 10656-10696, D 1630-1679 |
| his second talk, the item brought | A 2126-2161, B 10997-11028 |
| Khorvak, on the seeds at once and a stout for his | A 2272-2342, B 11133-11193, F 3230-3298 |
| Gauss and the toast | A 2520-2572, B 11376-11420, F 3469-3522 |
| Rind's advice | A 2599-2640, B 11454-11483, F 3547-3579 |
| the stout and the tale | A 5884-6010, B 14778-14886, C 169-285 |
| the cart conductor (2392 alone) | A 6070-6091, B 14950-14967, C 332-353 |
| the company director: Blue Opal's | C 429-465 |
| the company director: Yellow Fortune's | A 6167-6201, B 15048-15078 |
| the Red Axe's own, listened to | A 6561-6651, B 15441-15531, C 808-898 |
| Veldaban and the kebabs | B 16573-16602, C 1841-1868 |

A chat head is the recorded one only where the NPC talked to, the speaker and the whole line are recorded: 189 lines. The rowdy dwarf
asking for anything but those three items has the default head, and so has a namesake no recording talks to (seven conductors, five
directors, the second rowdy dwarf and the second Gauss).

## Not as live

- **Still to come**, compared with the recordings and not built yet:
  - the patch: raked, planted and picked over its ticks with sounds and Farming XP, and grown on the player's five-minute growth ticks
    (A 2653-4559, B 11490-13230); it is instant here, and the hops take 15 minutes;
  - the stout, done on the third growth tick (A 4677-5829, B 13369-14659; 15 minutes here);
  - the archive's papers to read, from the crates live has them in (B 15887-15932, C 1195-1239);
  - the scenes: from Veldaban past the statue to the drunken dwarf's door (A 1497-1565, B 10459-10527, D 1399-1477), the toast with
    Gauss (A 2566-2572, B 11415-11420), the drunken dwarf's tale (A 5948-5995, C 227-273), the Red Axe's meeting (B 16283-16476,
    C 1527-1718) and the end in the Laughing Miner (B 16691-16859, C 1936-2102, E 11662-11830). They are lines and moves here.
- **The closed tunnel** between the cart ride in and the last chasm has its junctions, platforms and boxes
  (`Junctions.ForgettableTale.js`), but each ride is a move to its end, the Red Axe's first talk is a talk and not a scene that is
  listened to, and the camera over each chasm is not there. Live refuses a teleport down there ("You cannot teleport from down here,
  you need to go back up to Keldagrim first.", A 7136, G 9783); here it is the only way out before the end, so it is allowed.
- **Not sent**, all shared code: busy (varbit 12393) with the talks, boxes and scenes; varbit 16741 to 0 and back with each step; client
  script 4871 as the quest starts; and at the reward varp 456 (0 to -50 to 0) and scripts 5931 and 4871 (B 16859, E 11830).
- **Not in the seven public recordings**, so the Wiki's words with the default chat head (Transcript:Forgettable Tale..., revid 15278851):
  Veldaban's refusals, his repeats and his words after the quest; the drunken dwarf without a beer the second time; the rowdy dwarf
  while his item is still wanted; Khorvak's and Gauss's second talks; Rind's later talks, his letter and Elstan; what is said of lost
  seeds, hops and stout; the crate of lists; the barmaid's and the barman's talks. The journal's words are ours.
- **Inferred, not recorded:**
  - the director's greetings. Three are recorded: Blue Opal's "Hello again" (C 429), Yellow Fortune's "Hello again" (A 6167) and
    "Welcome back" (B 15048). That all seven directors have the same four, two of them in no recording, and that they are drawn evenly, is from
    The Giant Dwarf's transcript;
  - "a", "an" or "some" before the items the rowdy dwarf is not recorded asking for, and that only the broken glass is answered as easy
    to get;
  - that Gauss's question counts as asked with either answer; the recordings have the one of a player with a glass.
- **Ours:**
  - a talk broken off goes no further. A tale broken off is told again without another stout until the player logs out; after that the barmaid
    gives another;
  - Kelda seeds lost after Rind's leave come back from the drunken dwarf, one a talk, up to the four given; the Wiki has that talk before the
    leave only;
  - Rind offers his letter until it is taken on, also before the seeds are planted; a yes broken off before he hands it over is no yes;
  - Khorvak's "Talk about multicannon schematics." goes over to Between a Rock...'s own talk with him;
  - the refusal to plant below level 17 Farming, in Farming's own words. Neither level is asked for at the start (Wiki, Forgettable Tale...,
    revid 15413443: 22 Cooking for the brew and 17 Farming, both boostable, neither needed to start); no recording has a player below them;
  - the rowdy dwarf's five minutes before he asks for something else.
