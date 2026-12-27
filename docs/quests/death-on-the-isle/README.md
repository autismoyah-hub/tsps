---
quest: Death on the Isle
key: death_on_the_isle
status: passed-with-issues
tested: 2026-12-08
tester: agent
model: claude-opus-5-5
commit: 6f4fba8fae
cache: osrs-242_2026-11-03
start: fresh
travel: travel_to
---

# Death on the Isle

The earlier headless run checked rewards, repeat talks and a relog. The normal-world recordings
[F](https://rsprox.com/recordings/f56c6e47712843e9a9e87cd26aec2db0/) (310) and
[B](https://rsprox.com/recordings/38f9b57f0467402589c594a3266f8584/) (358) use revision 243.
See also the [Wiki](https://oldschool.runescape.wiki/w/Death_on_the_Isle).
The earlier reports about rsprox.net 1695 and 1106 remain unverified. Recording 1106 is
Leagues VI and supplies no normal-world evidence. Search hit 2246 was also undecoded.
The historical run log below describes its original build.

## Dialogue and movement

- F (f56c6e47) and B (38f9b57f) show the quest through completion. The squeeze pays on landing (F369/395, B3067/3088). The server checks the departure stage again before awarding that progress. Guest flags now follow the relevant lines (F663 and F1227), as does the body inspection.
- The first commit covers 475 distinct speaker and text keys. The final fixture has 485. The packet comparison matched 484 against F or B. Five commas follow revision 243 at F2188, 2237, 2471, 2487 and 2610. F416 and B3110 show the window reply. Scoped playback rejects stale replies and preserves a replacement interface. Once the final blow is recorded, reopening resumes on the unanswered farewell. Continue triggers the fall (F2605, B5494-5495). The Fremennik response attributed to 1695 remains unverified.
- F369/395 and B3067/3088 give 1 Agility XP per squeeze with chat only. The wardrobe plays 9529 (F384/B3077). The statement remains through the fade (F431-435/B3125-3129). Fourteen routes hold clicks and release controls one tick after moving (F1651-1652, F2207-2210 and F2406-2409). The Butler swaps gear on entry (F568/B3275). The case file comes with the move (F1115). Upstairs uses 810 from the light until surrender (F1652-2009/B4497-4861). Adala’s HUD, watcher steps, calls and three-tick yield follow F1941-2016/B4800-4868. Admission equips 29911 and selects 242 at 1472,2929,0 (F2494/B5380). Bravo ends it (F2607/B5497).
- The last guard line pays the reward once. F2667 and B5568 show jingle 154 for 5869 ms.

## Resuming the performance

F2590–2592 shows the final blow and a closed farewell. F2601 reopens directly on that line.
F2605 shows the accepted answer and fall. B5491–5497 shows the answer at 5494 and fall
at 5495. Both put the fall before Bravo. The existing final-fight value 5 resumes the
farewell, while 6 resumes at Bravo. Holding, closing or replacing the line cannot trigger the fall.
The stage song follows admission, the equipped prop and the player's position. The villa,
the theatre entrance and the previous line use area music.

## Open differences and inferences

- Pickpockets always succeed here. The observed failures do not establish a rate. The reported level 99 run without failures in 1695 is unverified.
- When the watchers call out in Adala's fight is a guess. No public recording loses the fight.
- The theatre stairs land on 1478,2926, live on 1478,2928, which our collision map blocks.
- Not sent: the second song (774) under 810, Adala's form 13824 already at "Murder!" (ours at the fight's first tick), and the combat-mode varps with the prop sword.
- The scenes use the world's own tiles in a private area; live uses an instance.
- Interruption policy (no public recording) cancels a displaced squeeze or fade and preserves a newer mount. Rock landings require stage 34 and stop for pending travel, relocation or another force.
- Local recovery (no public recording) restores the returning private cast, limits aftermath at 32-33 to the player’s upstairs actors and lets Hutza retry admission. One stored prop can transfer from either Butler container. A full pack with another weapon keeps the stored sword until there is room. No migration consolidates old duplicates.
- The Wiki says the prop cannot be unequipped. Here removal is possible and stops the play. The exact stage perimeter, retry after interruption, loss of delayed eligibility and handling of a replacement Guide prices window are inferences. F2605 and B5494-5495 differ by one tick from answer to effect. The server acts on the accepted answer.
- Travel or lost eligibility cancels a pending surrender. Leaving after resolution preserves progress and clears Adala’s bar. No public recording verifies those exits. The reported older end of 810 in 1695 remains unverified.
- No independent decode of rsprox.net 1695, 1106 or 2246. The reported older ticks are unverified. Leagues VI recording 1106 is excluded from normal-world evidence.
- The quest does not reproduce every busy (12393) change or the temporary varp 6230 transition at F369 (2949315 to 2949120 and back). Shared recent-quest updates still run.

## Runs

### 2026-12-08 · agent · claude-opus-5-5

- **Start:** fresh account with all skills 99, Children of the Sun complete, invulnerable, a bronze
  shortsword and iron platebody worn and 500 coins held. It was placed by Patzi at 1414,2936 with
  `::tele`; every later move was `travel_to` or a click.
- **Recordings:** local RSProx 1106 (revision 237, ticks 5949-6964) and 1695 (revision 226, ticks
  5884-7030), reported as full runs, unverified here. The seasonal run supplies no normal-world evidence. Instance tiles were mapped to world tiles by matching locs in the
  cache map.
- **Route:** Patzi (2, 4), the window and wardrobe (6), Patzi and Adala (8, 10), the Head Butler (12,
  14), the guests and Patzi (16), the cellar wine (18, 19) and the body (20, 21, 22), the clues, the
  guests and Hutza (24, 26), the four pickpockets, the evidence and Stradius (27, 28), the
  accusations and Adala's fight (30, 32), the departure (33, 34), the rocks (36), backstage (38, 40),
  Naiatli named (42), the stage fight (45, 49) and the wrap-up (50).
- **Found and fixed in the run:** the arrest-room door kept the player in the room; the duplicate Head
  Butler at the staff entrance; the evidence, body and backstage boxes shown as chat messages; the
  Costumer offering clue questions before the clues were found; the spectators not calling out or
  changing back (a transformed NPC reports its form's id).
- **Checked:** every fade landing, the tray removed at the arrest, the case file with no move, no
  duplicate actors upstairs or at the theatre, Adala yielding at 1 HP, the prop sword on stage, the
  exit at 1444,2934 with the gear back (shortsword and uniform worn, platebody and coins held).
  Thieving +40 from the pickpockets. Rewards: +10,000 Thieving, +7,500 Agility, +5,000 Crafting.
- **After:** Patzi's post-quest talk, the Head Butler's equipment menu (bird mask given), and a relog
  at stage 50 with the items kept.
- **Tests:** `server/tests/qh728-q016.test.cjs` (10/10) and
  `server/tests/p2p-varlamore-group-2-parity.test.cjs` (79/79).
- **Not checked:** visuals, audio and camera in a real client.

### 2026-11-03 — capture/source audit (1695 header, digest and ticks unverified here)

- **Capture:** [RSProx 1695](https://rsprox.net/download/1695), revision 226.1, world 367,
  `rsprox-1695.bin` size 2,503,774, SHA-256
  `12A97E68C11480256C828A63B780A04CCDD676066D11F901046D8DD1192DFA80`.
  Start `RunClientScript` at tick 5882, line 95871; stage first set at tick 5884, line 95896.
  Completion message at tick 7030, line 124690. Relied on lines ~95870-124730.
- **Wire:** varbit 11210 `doti` in varp 4401 bits 0-6. Captured stages:
  `2, 4, 6, 8, 10, 12, 14, 15, 16, 18, 19, 20, 21, 22, 24, 26, 27, 28, 30, 32, 33, 34, 36, 38,
  40, 42, 45, 49, 50`.
- **Auxiliary bits at completion (capture):** met/pickpocket/investigated/questioned/clue flags
  all `1`, `adala_fight_outcome=1`, mask assignment `1`, final fight **6**, backstage clues and
  chats `1`, final-accusation intro `1`, accusations `0`.
- **Rewards observed by the fixture:** 2 quest points, 10,000 Thieving, 7,500 Agility and 5,000
  Crafting XP, no duplicate on repeat completion. The fixture's final-fight bit stayed 0 because
  the command path did not play the staged finale; the unit test covers the natural attribute=6
  login.
- **Not checked:** a full native playthrough, the villa/theatre scenes, Adala's real fight, the
  backstage clue chain, the staged finale, held-gear return, visuals and audio/jingle parity.
  The earlier live 0→50 run recorded in `docs/p2p-varlamore-group-2-parity.md` is not revalidated
  here.
- **Quest Helper:** bridge unavailable; pinned source
  `06da90f982518a093f2fe1c9cfac5547fa7053d3` uses `DOTI_FINAL_FIGHT >= 6` for the downed state.


## Owned bookshelf input follow-up · 2026-12-09

Issue #7571: the backstage shelves were already replaced for the player during stages 36–39,
with Search supplied by their active cache form. The browser correctly sends the placed
multiloc ID (`54734`), but owner-only object lookup accepted only the resolved form
(`54726` or `54727`). The click therefore stopped before routing or the quest handler.
Owner-only lookup now accepts either the visible placed object or its active form; a hidden
form, another player's object and a stale former form remain unavailable.

The two shelf placements, access masks, collision and quest Search handler are unchanged.
This repairs the bookshelf input boundary; it does not claim that all observations in #6291
have been reproduced or resolved. Cache revision 242 supplies the IDs and Search forms;
the expected packet ID is also the current browser scene/menu contract, rather than a new
quest-specific interaction rule.
