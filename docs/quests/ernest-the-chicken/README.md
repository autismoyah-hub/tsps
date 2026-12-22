---
quest: Ernest the Chicken
key: ernest_the_chicken
status: passed-with-issues
tested: 2026-12-06
tester: agent
model: claude-opus-5-5
commit: 5997a41081
cache: osrs-242_2026-11-03
start: fresh
travel: travel_to
---

# Ernest the Chicken

Three local captures play the whole quest: 106205 and 105728 (start to completion) and 105337
(levers, compost and closet). 3209 covers the post-quest Professor Oddenstein conversation.

## Findings

- **fixed** Veronica now asks "Start the Ernest the Chicken quest?" / "Yes." / "No."
  ([2576473a ticks 265-268](https://rsprox.com/recordings/2576473a863e4e7bbdff61089e510c96/?from=265&to=268#265), [32eebc31 ticks 169-173](https://rsprox.com/recordings/32eebc31476a422eb7e0fab03a68da49/?from=169&to=173#169)), and the quest starts as "Ok, I'll see what I can do." shows, not a line
  later ([2576473a tick 283](https://rsprox.com/recordings/2576473a863e4e7bbdff61089e510c96/?from=283&to=283#283), [32eebc31 tick 188](https://rsprox.com/recordings/32eebc31476a422eb7e0fab03a68da49/?from=188&to=188#188)).
- **fixed** Breaking off Ernest's thanks left the quest unfinished until Oddenstein was talked to again. Live completes it at
  once: in both recordings a click (on the professor, on the floor) closes his first line and the scroll opens on that tick
  ([2576473a ticks 1022-1023](https://rsprox.com/recordings/2576473a863e4e7bbdff61089e510c96/?from=1022&to=1023#1022), [32eebc31 ticks 897-898](https://rsprox.com/recordings/32eebc31476a422eb7e0fab03a68da49/?from=897&to=898#897)). Heard to the end, the talk completes it as before.
- **fixed** The secret-room lever's exit took the bookcases a tile a tick; live moves both tiles in one tick at walk speed
  ([2576473a tick 888](https://rsprox.com/recordings/2576473a863e4e7bbdff61089e510c96/?from=888&to=888#888), [32eebc31 tick 770](https://rsprox.com/recordings/32eebc31476a422eb7e0fab03a68da49/?from=770&to=770#770)).
- **fixed** The scroll's feather is at zoom 400 ([2576473a tick 1023](https://rsprox.com/recordings/2576473a863e4e7bbdff61089e510c96/?from=1023&to=1023#1023)).
- **open** Both recordings also enter the bookcases in one tick ([2576473a tick 624](https://rsprox.com/recordings/2576473a863e4e7bbdff61089e510c96/?from=624&to=624#624), [32eebc31 tick 524](https://rsprox.com/recordings/32eebc31476a422eb7e0fab03a68da49/?from=524&to=524#524)); ours is a tile a tick.
- **fixed** Reward was 300 coins; live (106205 and the Wiki, since 3 November 2026) gives 500
  coins and the lamp, and the scroll lists "An Antique Lamp" before "500 Coins".
- **fixed** Hand-in sent only the first of its two messages; "and a can of oil to the
  professor." added.
- **fixed** Machine scene: chicken 2831 and Ernest 6142 as captured; the professor stands at
  3111,3367 (as in 106205; in 105337 he walks there first). Map anim 173 is at height 50, and
  projectile 174 goes from 50 to 0 over cycles 15-45 with progress 0, locked on the chicken. The
  chicken's spot anim 80 now has delay 45 and height 0, which reverses the generic 124/no-delay
  value from #4591. The Wiki transcript's "The machine turns Ernest back into human form." is a
  stage direction ({{Qact}}), not a chat message, and no recording sends it, so it is not sent.
- **fixed** The fountain search adds "... and a lot of dead fish." before the gauge.
- **fixed** Added the captured sounds: compost 1470, fountain 1566/2601, closet 2402/2419/58,
  bookcase 54, lever 2400/42, and the puzzle doors' 71 now has delay 15.
- **fixed** The closet door now sends "You unlock the door." and opens for two ticks as captured:
  the inviswall 38848 replaces door 131 and the open leaf 11445 appears at 3108,3367 (rotation 3),
  with sound 58 on the same tick. The
  bookcase now sends "You've found a secret door!". The secret-room lever now plays seq 834 and
  shows its down loc (161). The front doors from inside now say only "The doors won't open."
- **fixed** The manor's doors and bookcases now match the live capture
  (`captures/draynor_manor.bin`, rev 243.1; transcript tick numbers): `PassThroughLoc` swaps the
  exact locs and steps the player through, never `moveTo`. Front doors: both leaves plus
  inviswalls, `bigdoor_open` 46, the next tick "The doors slam shut behind you." with
  `bigdoor_close` 45, restored two ticks after the click. Backdoor: `inviswall` + 11448 and
  `creakydoor_open` 56, restored two ticks later. See
  [draynor-manor-locs.md](../../draynor-manor-locs.md).
- **fixed** The bookcases' two panels now slide OUTWARD (middle tiles cleared; `157` at 3097,3357
  and 3097,3360) for two ticks with `coffin_open` 54, as captured (t39-41); the lever's exit uses
  the same pair with `bookcase_open_and_close` 42 (t117-119).
- **fixed** The secret-room lever now plays `human_leverdown` 834, 161 and `lever` 2400 at +0, the
  player steps south at +2, the lever is up at +3, the bookcases open and the player leaves at +4,
  and they are back at +6 (capture t113-119).
- **fixed** The basement and secret-room puzzle ladders land on the walkable tile south of the
  destination ladder, play 827/828, send `ernest_clunk` 1565 with delay 5 on the descent only
  (t62), and the up climb says "You climb up the ladder." with no captured clunk (t106-107).
- **fixed** The basement prison gates (137-145) open as `inactiveprisondoor_l` 1553 for two ticks
  with `iron_door_open` 71 delay 15 and the player walks through, instead of being moved across
  (capture t76-101); the BUSY varbit clears a tick after the gate opens. The 1553 swap follows the
  player's step onto the gate (after-movement walk callback), not a fixed click offset, so an
  adjacent click opens on the next tick and a one-tile approach when it arrives. The levers and
  gates are multi-locs driven by varp 33/668 (capture t66/t75 sends the varps only); the plugin no
  longer sends a resolved 11449/11450 leaf per player, which had left two locs on the tile on the
  first crossing.
- **fixed** Every forced crossing is a real walk (movement queue, `setWalkOnly`) so run cannot
  outpace a closed gate; the lever's exit goes at +4 (both tiles, above) and the panels are back at +6. The bookcase
  entry picks the nearer middle row (3096,3358/3359) and the backdoor is used from the player's
  own side with no forced north route step.
- **open** The journal's not-started and stage 1 pages have no capture. 105337 opens the journal
  at stage 2 [489] and complete [1347], after the January 2026 rewrite, and `buildJournal` matches
  both pages line for line.
- **open** The hand-in line says "a rubber tube" as in all three recordings; the Wiki transcript
  has "the rubber tube".

- **fixed** Added Professor Oddenstein's captured post-quest chat-head animations from 3209.
- **fixed** The reward's access to the Killerwatt plane: the portal machine's portal never appeared after the
  quest, and neither it nor the plane's Portal Home could be entered. See [killerwatt-plane.md](../../killerwatt-plane.md).

## Runs

### 2026-12-06 — agent — claude-opus-5-5

- **Start:** fresh account. Setup: a spade (declared supply) and `::infhp`. Placed at Veronica
  with `::tele`. Baseline: varp 32 = 0, quest points 0, inventory only the spade.
- **Route:** after the baseline, travel was by `travel_to` and the real doors, ladders and
  bookcase.
  - Veronica started the quest (varp 32 = 1). Oddenstein moved it to 2.
  - Picked up the poison and the fish food, then poisoned the food.
  - Left by the back door, dug the compost for the key, poisoned the fountain and searched it for
    the gauge.
  - Unlocked the closet; the skeleton is there. Took the rubber tube.
  - Bookcase, then ladder down. In the basement, replayed 106205's 22 lever and door clicks in
    order; every crossing landed as captured. Took the oil can.
  - Ladder up (levers reset to 0), out through the secret-room lever, then hand-in. The machine
    scene set varp 32 = 3, and the final reply completed the quest.
- **Result:** rewards were 500 coins, lamp 34750 and 4 quest points (0 to 4), each given once.
  The repeat talk to Oddenstein gives the post-quest menu. After a relog, the stage, rewards and
  lever state persisted. Veronica's post-quest dialogue plays.
- **Notes:**
  - `travel_to` tries the front doors from inside the manor and is blocked. Live does the same
    ("The doors won't open."), so the back door was opened by hand.
  - A non-exact `travel_to` to the poison landed outside its room ("I can't reach that!"). An
    exact tile worked.
- **Not checked:** the skeleton fight, full-inventory branches, unpoisoned fish food, items used on
  the fountain, the visuals in a client, the journal, and Quest Helper.

### 2026-11-02 — agent — DeepSeek V4.1 Flash

- **Start:** checkpoint account with the quest completed through `::quest`, placed at
  Oddenstein with `::tele`; the quest route itself was not replayed because no database
  capture covers it.
- **Route:** Professor Oddenstein's post-quest menu and both branches; the 3209 lever and
  door varbits are covered by the existing `f2p-adventure-parity` checks.
- **Result:** the post-quest menu offered "What does the portal machine do?" and "Is this
  your house?"; the three captured replies and their chat-head animations (570, 567, 589)
  matched 3209. The lever/door bitset test still passes every recorded state.
- **Not checked:** the full quest route, the 2026 journal text, alternate full-inventory
  branches and the skeleton fight. The archive has no route capture for this quest.

### 2026-10-25 — community (thehardcorenoobs1234) — model not recorded

- **Source:** community report ([#1257](https://github.com/RSPSApp/tsps/issues/1257)); moved here from its ledger on 2026-10-29. Proven against plugin hashes, not a commit, so a later plugin change is not flagged automatically.
- **Not checked:** Single account/run report; no full Quest Helper, recovery, multiplayer, dialogue, event or cutscene parity claim.
