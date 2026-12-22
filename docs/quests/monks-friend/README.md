---
quest: Monk's Friend
key: monks_friend
status: passed
tested: 2026-12-05
tester: agent
model: claude-opus-5-5
commit: 2a2ac5ec8
cache: osrs-241_2026-10-20
start: fresh
travel: travel_to
---

# Monk's Friend

Fresh natural route to the party and completion with exact rewards once. A later fresh recheck on the revised source (2026-10-22) confirmed the full-bag handover, pickup, repeat and persistence without adding to the count.

## Findings

- **fixed** The 8 law runes were paid at Omad's item box; all four live captures add them at completion (varp 30 = 80).
- **fixed** Blanket, water and wood hand-overs sent game messages ("You help Cedric repair the cart." has no live source); live shows item boxes only.
- **fixed** The party played as a 2-tick dialogue cutscene; live is up to twelve overheads 3 ticks apart with dance 818 and party balloons in the monastery yard.
- **fixed** (2026-12-22) The player could walk (also with the keyboard), click and open the journal during the party. Live keeps the player busy (varbit 12393) until the completion scroll closes. Clicks it ignores: a balloon ([29dea326](https://rsprox.com/recordings/29dea3267cbf4eecba1aada91edf2acd/?from=978&to=1034#t1011) t1011, popped after another click at t1024), the quest list's Read journal (29dea326 t989) and Talk-to Omad ([35a6a565](https://rsprox.com/recordings/35a6a5651a824063a17fb1a434cc158e/?from=868&to=908#t880) t880, 884, 889, 894, 899, 904; [64d3e30e](https://rsprox.com/recordings/64d3e30e43ad471484756cf1939fcdfe/?from=700&to=745#t730) t730, 736, 740). A side tab still answers (29dea326 t988). Walks by click or keyboard, item clicks and spells on a target are held too; nobody tries one in the six recordings, so that is inferred, as is letting go of a player who teleports, dies, leaves or is moved.
- **correct** The dump's wood transcript ends with "Ok! I'll see you later!". An earlier run found no capture showing it; five of the six recordings below do, e.g. [35a6a565 t808](https://rsprox.com/recordings/35a6a5651a824063a17fb1a434cc158e/?from=795&to=815#t808). In the sixth, 29dea326, the player closes the chat a line earlier.
- **fixed** (2026-12-22) Stages and hand-overs came early: at the menu choice, the item box or the start of a talk. They now come at the line where live has them (table below), so leaving before that line changes nothing.
- **fixed** (2026-12-22) The party always took 36 ticks and any monk nearby spoke. Live leaves lines out (next section).

- **fixed** Normal-rune payment came too late (after the party).
- **fixed** Named Monk dialogue variants were unreachable.

## When the stage changes

The tick of each change of varp 30 in six public rsprox.com recordings, normal worlds. An item leaves on the same tick as its change.

| varp 30 | As | [29dea326](https://rsprox.com/recordings/29dea3267cbf4eecba1aada91edf2acd/) | [0dba39ab](https://rsprox.com/recordings/0dba39ab814c4739a04638b69b08c918/) | [2eb3dce4](https://rsprox.com/recordings/2eb3dce4281d41f5bdb5b7a54ad9d273/) | [2ffabf3c](https://rsprox.com/recordings/2ffabf3c62dd482587cd002761c781e9/) | [35a6a565](https://rsprox.com/recordings/35a6a5651a824063a17fb1a434cc158e/) | [64d3e30e](https://rsprox.com/recordings/64d3e30e43ad471484756cf1939fcdfe/) |
|---|---|---|---|---|---|---|---|
| 10 | "They hide in a secret cave..." shows | 542 | 3242 | 1801 | 27587 | 480 | 330 |
| 20 | "*yawn*..I'm off to bed!..." is continued; blanket | 742 | 3411 | 1967 | 27755 | 632 | 479 |
| 30 | "Ok, I'll go and find him." is continued | 771 | 3488 | 2035 | 27826 | 690 | 539 |
| 40 | "Pleashhh, find me a jug of water..." shows | 895 | 3541 | 2088 | 27881 | 733 | 583 |
| 50 | the water's box is continued; jug, "Gulp... gulp!" overhead, sound 2401 and "Aah! That's better!" | 915 | 3573 | 2122 | 27914 | 762 | 614 |
| 60 | "Excellent, I just need some wood..." shows | 926 | 3592 | 2139 | 27929 | 778 | 631 |
| 70 | "Well done! Now I'll fix this cart..." shows; logs | 937 | 3621 | 2168 | 27955 | 804 | 657 |

No public recording found hands over a plank; it follows the logs.

## How long the party takes

From "Party!" to varp 30 = 80 in the six recordings:

| Recording | Ticks | Length | Left out |
|---|---|---|---|
| [29dea326](https://rsprox.com/recordings/29dea3267cbf4eecba1aada91edf2acd/?from=978&to=1034#t984) | 984-1020 | 36 | nothing |
| [35a6a565](https://rsprox.com/recordings/35a6a5651a824063a17fb1a434cc158e/?from=868&to=908#t870) | 870-906 | 36 | nothing |
| [2ffabf3c](https://rsprox.com/recordings/2ffabf3c62dd482587cd002761c781e9/?from=28015&to=28060#t28019) | 28019-28055 | 36 | nothing |
| [0dba39ab](https://rsprox.com/recordings/0dba39ab814c4739a04638b69b08c918/?from=3699&to=3735#t3702) | 3702-3732 | 30 | "Yeah!", "GO!"; "Dance!" and "You go!" are silent |
| [2eb3dce4](https://rsprox.com/recordings/2eb3dce4281d41f5bdb5b7a54ad9d273/?from=2234&to=2270#t2237) | 2237-2267 | 30 | "Yeah!", "GO!" |
| [64d3e30e](https://rsprox.com/recordings/64d3e30e43ad471484756cf1939fcdfe/?from=718&to=745#t721) | 721-742 | 21 | "Yeah!", "Let's boogie!", "GO!", "Get down!", "Oh my!"; "Dance!" and "You go!" are silent |

The rule below is inferred, from where everyone stands. Replayed on the recorded tiles and our map, it gives every line, speaker, tick and length in all six:

- A monk's line, and each of Omad's after "Party!", is said only if the player sees the speaker: a clear line of sight from the player, and at most 7 tiles for a monk (8 fits too; one in plain sight at 9 is silent, 2eb3dce4 t2249). In 64d3e30e a pillar stands between the player and Omad.
- A line left out takes no time, except "Dance!" and "You go!", whose three ticks always pass.
- The monk who says "Yeah!" stands still, facing the player, until "You go!" (29dea326, 35a6a565; in 2ffabf3c after one more step). One first seen at "Dance!" walks on (2eb3dce4). Omad stands still from "Woop!" to "Oh my!".

Ours: with several monks in sight the nearest speaks, and Omad is held to the same 7 tiles; no recording shows either case.

## Runs

### 2026-12-05 · agent · claude-opus-5-5

- **Source:** RSProx 105422, 105626, 105691, 106076 (four full live runs).
- **Start:** fresh account, `::tele` to Brother Omad only; `travel_to` for every leg after.
- **Result:** varp 30 0 → 10 → 20 → 30 → 40 → 50 → 60 → 70 → 80; QP +1, Woodcutting +2,000 XP, 8 law runes at completion.
- **Checked:** stone-circle ladder both ways (2561,9621 / 2561,3221 as captured), blanket pickup, all three item boxes, party cadence and dance, 16 balloons and a burst, relog keeps stage 80 and runes, repeat Omad talk gives the party line.
- **Not checked:** plank branch and full-bag drop in game (covered by tests only); how the party looks on screen.

### date not recorded · agent · model not recorded

- **Source:** issue [#728](https://github.com/RSPSApp/tsps/issues/728) active (q074); moved here from its ledger on 2026-10-29. Proven against plugin hashes, not a commit, so a later plugin change is not flagged automatically.
- **Start:** fresh.
- **Result:** varp 30 = 80; QP +1, Woodcutting +2,000 XP, 8 law runes.
- **Checked:** full-bag rune drop and pickup, relog after rune handover, repeat dialogue, logout/offline.
- **Not checked:** A Wiki-marked later dialogue and overlay unchecked; Plank-only branch, interrupted pending-box relog and post-window selector unchecked on the newer revision.
- **PRs:** [#1144](https://github.com/RSPSApp/tsps/pull/1144).
