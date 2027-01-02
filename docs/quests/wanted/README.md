---
quest: Wanted!
key: wanted
status: untested
tested:
tester:
model:
commit:
cache:
start:
travel:
---

# Wanted!

No native playthrough recorded; natural completion pending. The quest follows five public recordings, all
normal worlds, revision 243, and an earlier private capture. None shows a whole playthrough: A and C stop before the hunt, B and D
begin at its start, and E is one talk. The links open
at the first part of each.

| Name | Recording | Shows |
| --- | --- | --- |
| A | [2223ad18](https://rsprox.com/recordings/2223ad1821da4387a8efbe66990ffa27/?from=248&to=440) (2026-12-13) | The start to the call from Canifis (159-1951); the squireship declined, the CommOrb bought |
| B | [8f6aed1f](https://rsprox.com/recordings/8f6aed1f6b034e76b626a22a85691089/?from=10&to=200) (2026-12-13) | From that call to the end (10-1750): Canifis, Brimhaven pub, Champions' Guild, McGrubor's Wood, Dorgesh-Kaan mine, Castle Wars, essence mine |
| C | [714ad099](https://rsprox.com/recordings/714ad09975114f47b710266889eabb3c/?from=551&to=747) (2026-12-21) | The start to Lord Daquarius (to 1696), with the same choices |
| D | [ded1bb52](https://rsprox.com/recordings/ded1bb523885410ba52cb3244a26cbc3/?from=443&to=640) (2026-12-22) | From the end of the call to the end (443-2026): Canifis, Musa Point, Champions' Guild, Lumbridge Swamp Caves, Dorgesh-Kaan mine, Slayer Tower, essence mine |
| E | [5eaa3344](https://rsprox.com/recordings/5eaa3344c7794523804767fa4a0925b8/?from=184&to=338) (2026-12-22) | The mage's price, its payment and where Solus went (184-338), as in A |
| P | The user's private capture "Wanted!" (revision 242.1, 2026-11-12) | One run that accepted the squireship and had the CommOrb made: Canifis, Draynor Market, Champions' Guild, Brimhaven pub, Dorgesh-Kaan mine, Yanille pub, essence mine |

Tick numbers without a letter are P's. Bug thread: issue #4198.

## Capture facts the plugin relies on

### Quest varbit (1051 `wanted_main`) and helpers

Each moves on the tick of the line named.

| Value | When | Ticks |
| --- | --- | --- |
| 1 | "I'm still up for joining the Temple Knights..." after "Yes." to "Start the Wanted! quest?" | P 282, A 248, C 551 |
| 2 | Player's "I guess... I don't really like blindly following orders though..." | P 296, A 268, C 569 |
| 3 | Player's "Okaaaay...." | P 321, A 287, C 589 |
| 4 | Amik's "You are a strange one..." after the squireship is declined | A 440, C 747 |
| 5 | Player's "You know... Is all this back and forth strictly necessary?" to Tiffy; after an accepted squireship, his "Go and speak to Amik again..." | A 508, C 814; P 737 |
| 6 | Amik's "Very well then; In the name of King Valence..." | P 871, A 642, C 946 |
| 7 | Tiffy's "Well old boy, we will need to equip you..." | P 977, A 732, C 1038 |
| 8 | The CommOrb is handed over: made, or bought for 10,000 coins with "Here, take this Communications Orb" | P 1008, A 768, C 1074 |
| 9 | Savant's "Wow, that's some good thinking..." at the end of the mage's deal | P 2053, A 1636, E 338 |
| 10 | Two ticks after Solus dies, with "Now that Solus is defeated..." | P 4299, B 1604, D 1877 |
| 11 | The hat is handed to Sir Amik and the completion scroll opens | P 4479, B 1714, D 1989 |

| Varbit | When | Ticks |
| --- | --- | --- |
| `wanted_joke_option` (1052) = 1 | "As you wish, from this day forth you are my Squire!"; Amik's "squiring" lines follow at once and on every later visit | 639 |
| `wanted_commorb_intel` (1053) = 1 | Savant's "No, that would take far too long..." | A 844, C 1157 |
| `wanted_contacted_savant` (1054) = 1 | Savant's "Well, hello!" | A 794, C 1102 |
| `wanted_daquarius_hint` (1055) = 1, 2 | The player's "Understood." after Savant's advice; Daquarius's "Stop!" continued after a Black Knight's death | A 1245, 1290; C 1595, 1634 |
| `wanted_zammy_mage_hint` (1056) = 1, 2 | "Twenty parts of rune essence is my price..."; "I have your essences right here, take them." (the essence goes) | A 1565, 1592; E 263, 292; P 2030 |
| `wanted_black_knight_dead` (1057) = 1 | Solus's summoned knight dies | P 4012, B 1362, D 1656 |
| `wanted_lord_d_exposition` (1058) = 1 | Savant's "Yes, it is, but back to the task at hand." | A 1341, C 1687 |

### Lines

`plugins/quests/wanted/data/lines.json` has the breaks and head animation of the 406 lines of the quest that A to E show, in 766
chatheads, by the NPC talked to (or `scan` for the CommOrb's scenes), the speaker and the words as the player reads them. The five
agree on every line they share. A player's name changes how its line wraps: A and B's wraps five lines otherwise than C, D and E's. In the essence mine
Solus says each taunt in the chatbox as well, held and whole, with the first part of his overhead; "YOU DIE NOW!" is
overhead alone (B 1483-1572, D 1767-1849).

### The CommOrb

- Scan before the hunt: "There is nothing nearby to scan." with no animation (1038, 2085).
- Scan during the hunt: seq 2721, spotanim 454 (height 92), area sound 1900 (range 5); found or not.
  A wrong place answers two ticks later with one of Savant's ten failing-scan lines.
- After Solus: the scan plays, then "You have nothing to scan for..." (4329). Contact after completion:
  "Your Comm Orb remains dark." (4542).
- Entering Canifis (the player on 3457,3484 at 2328, 3455 at 2327) starts Savant's call a tick later
  (2329); mission 1 (1065) is set on "So I should try a scan here in Canifis?" (2409, B 167, D 443), and
  the plugin's hunt starts there: left before it, she calls again.

### Scenes (ticks from the Scan click)

Common: at +2 the cutscene starts (`cutscene_status`, minimap 2, npc/obj ops hidden, `fov_clamp`,
`draw_distance_max_override`, areasounds 56/1, side tabs closed), Solus (`wanted_solusN`, 4938 + the
destination's mission id) appears facing the player, the camera looks at him (height 100, rates 100/100).
Every line is held (no "Click here to continue"), six or seven ticks apart; only the last continues.

Solus's tile is not fixed per stop: it follows where the player scans from and differs from run to run. The plugin
draws one of the offsets seen for the stop at random. A blocked tile gives way to the next of them, then to the tile west of the
player, then to the player's own. The draw and both fallbacks are ours:

| Stop | Offsets from the player |
| --- | --- |
| Canifis | +0,-4 (P); +1,-2 (B); +0,-3 (D); +0,+4, +1,+2, +1,+3 (rsprox.net 229/02617 and 231/00365) |
| Champions' Guild | +3,-1 (P); -1,-2 (B); +1,+0 (D) |
| Dorgesh-Kaan mine | -1,+1 (P); +0,-1 (B); -1,-1 (D) |
| Brimhaven pub | +0,-1 (P); -4,+0 (B) |
| Draynor Market, Yanille pub | -1,+1; -1,+0 (P) |
| McGrubor's Wood, Castle Wars | +2,-2; +1,+0 (B) |
| Musa Point, Lumbridge Swamp Caves, Slayer Tower | -3,+0; -1,-2; +0,-1 (D) |
| The summoned Black Knight | +2,-1 (P); +1,-1 (B); -1,+1 (D); +1,-1 (41540593); +1,-2 (df15d3ca) |

The knight's offsets are samples from five stops, +1,-1 at two of them; the plugin draws from all four at any stop (ours). Draynor Market is
[41540593](https://rsprox.com/recordings/4154059313f5445ea7d5f2ae07535394/?from=1360&to=1372) (world 322) and Rellekka
[df15d3ca](https://rsprox.com/recordings/df15d3caf24548d79667eb169be46905/?from=545&to=560) (world 330), each made by a bystander, who sees the
knight and nothing of Solus. [5c8ae8c8](https://rsprox.com/recordings/5c8ae8c829da478b939bae20312d2231/?from=3228&to=3240) has the knight at
Ardougne Market, already in the fight.

The unmasked maiden walks off away from the player, so each walk goes with its tile: north-west (P), south-west (D
1421-1436), or a step west and back with a wall behind her (B 1094-1102). On any other tile, a fallback one included, she
stands still (ours).

The table is P's; B and D have the same ticks at every stop, a tick or two late only where a teleport loads a map.

| Stop | Captured at | Solus tile (offset from the player) | Events | Varbits | Item box |
| --- | --- | --- | --- | --- | --- |
| 1 Canifis | 2449 | 3489,3478 (+0,-4) | +22 seq 714; +29 gone, camera reset | +29 | +83 grey toy horsey (2526) |
| 2 (Draynor Market) | 2685 | 3082,3249 (-1,+1) | +36 spotanim 345; +50 spotanim 343 + seq 1818, sound 199; +51 player seq 1816 + spotanim 342, sound 200; +54 player on 2756,3479 (Camelot) | +121 | +97 blue cape |
| 3 Champions' Guild | 2901 | 3194,3361 (+3,-1) | +16 seq 1979, projectile 390, sound 183; +17 gone | +39 | +60 eye patch |
| 4 (Brimhaven pub) | 3240 | 2797,3162 (+0,-1) | +49 player spotanim 78 (delay 20), Solus seq 811, sound 1655; +50 player seq 2724 and a hit that leaves 10 HP (59 from 69; B 807 64 from 74; D 1141 63), with its head bar and the player's hurt voice at delay 20 (518 at B 807, 521 at D 1141); +51 the screen fades out and the Hitpoints display is hidden (B 808, D 1142; not built); +55 player on 2971,3338 | +145 | +145 bone spear |
| 5 Dorgesh-Kaan mine | 3634 | 3316,9612 (-1,+1; the "Woman", 6264) | +38 player seq 1156 + spotanim 245, sound 2727; +40 becomes 4941; +48 walks off to 3302,9618; +65 gone | +156 | +156 Greenman's ale |
| 6 (Yanille pub) | 3949 | 2550,3082 (-1,+0) | +23 seq 2720; +25 cutscene ends, "Solus" line continues; a tick after the continue the knight (4959) on 2553,3081 (+2,-1) says "Solus commands you die now!" with smokepuff 86, sound 1930 and a hint arrow, and attacks | knight's death | knight's death: 20 noted pure essence (7937) |

### Finale (ticks from Aubury's Curse, 4144)

+1 fade out; +4 instance (live: the mine rotated a quarter), player 2910,4830, Solus (4930) 2900,4821
facing south, "rune essence" track; +6 camera at 2900,4821 h10 from 2908,4828 h450 (232/100); +7 fade in;
+8 "There he is!" and the camera to 2897,4817 h300 (3/3); Solus's taunts are overheads ("Argh! I am so
sick of your" / "interference!" +27/+32, ...); +47 the player steps 2911,4830, 2911,4831, then 2896,4816
to 2898,4818; +69 fifteen White Rangers (4961); +81 Ice Barrage (seq 1979, sound 171, spotanim 369 and
sound 168 on each ranger) and their bones (the player's own); +82 70 hits, +83 deaths, +85 gone; +87 the
cutscene ends; +116 "YOU DIE NOW!", Solus becomes 4962 and attacks. His death (4297): +2 the hat, varbits
and "Now that Solus is defeated..."; +13 fade out; +17 back where the Curse was cast (3252,3401); +22 fade
in; +23 "VERY well done, ..." continues.

## Completion and interrupted conversations

In two normal-world revision 243 recordings, the scroll opens with jingle 152 (6,325 ms).
Sir Amik starts explaining the armoury on the tick the player closes it. See
[world 503, ticks 1714–1716](https://rsprox.com/recordings/8f6aed1f6b034e76b626a22a85691089/?from=1714&to=1716)
and [world 567, ticks 1989–1991](https://rsprox.com/recordings/ded1bb523885410ba52cb3244a26cbc3/?from=1989&to=1991).
The existing scroll and jingle settings apply. The shared completion scripts 5931, 917 and 4871
and the dip in varp 456 to -50 are outside this comparison.

If the hat goes missing before hand-in, Sir Amik stops without completing the quest.
Guarded dialogue ends if the player dies, teleports, is moved or starts a forced move.
A replacement chatbox, bank, creation menu or amount prompt keeps its own input.
These are local safeguards without public recording evidence. They do not cover the chase
scenes or every Playback menu.

## Not covered

- No public recording shows Solus at Goblin Village, Ardougne Market, the Grand Tree, the shrine of Scorpius, Ali Morrisane, the
  Wizards' Tower or Rellekka: Solus stands a tile west of the player there, or on the player's own tile where that is blocked
  (ours). How live picks his tile is not known.
- Lines in a form no public recording has keep the default head and breaks: those for a player who is not "boy" and "sirrah", a
  name that fills another number of rows, the accepted squireship, the CommOrb made, the clues to the stops not visited, and what
  Savant and Sir Tiffy say of a lost hat or CommOrb.
- The Flames of Zamorak left 10 Hitpoints in every recording (B 807, D 1141, P 3290), and the Wiki's quest page has 111 damage from
  121. It calls the damage a percentage, but no one percentage gives all four. Its "up to 96" for level 99 does not say from how many
  Hitpoints. A player with 10 or fewer is in no source and is not hit (ours). Which of the four or two hurt voices comes is drawn at random (ours).
- A tick after the Flames' hit the screen fades out and the Hitpoints display is hidden (B 808, D 1142); neither is built.
- The finale instance is not rotated; live's is.
- Bringing Sir Amik the Asgarnian Ale, and Tiffy's lines between hearing what the CommOrb needs and making it, are in no
  public recording and not played.
- No public recording opens Playback: its menus follow the Wiki's tree, and a dossier plays as message boxes (ours).
- The Black Knight that intimidates Lord Daquarius counts wherever it dies (the Wiki has a rule about leaving his room).

## Findings

None recorded.

## Runs

No run yet. Tracked in issue [#728](https://github.com/RSPSApp/tsps/issues/728) active (q123); PRs: [#1186](https://github.com/RSPSApp/tsps/pull/1186).
