---
quest: Learning the Ropes
key: learning_the_ropes
status: passed-with-issues
tested:
tester: agent
model:
commit:
cache: osrs-241_2026-10-20
start:
travel:
---

# Learning the Ropes

Fresh tutorial account reached completion naturally and kept it after relog. Supplemental and not accepted as a full route.

## Findings

Live facts below are from recording f31903eb, revision 241.

- **fixed** The tutorial steps of Vannaka, Brother Brace and Terrova moved on at Talk-to. They now move on with the line
  that does it live, and the tab and step text follow as recorded
  ([Vannaka](https://rsprox.com/recordings/f31903ebe79747f59829d457af41bf24/?from=655&to=692#t661), [Brother Brace](https://rsprox.com/recordings/f31903ebe79747f59829d457af41bf24/?from=962&to=980#t966), [Terrova](https://rsprox.com/recordings/f31903ebe79747f59829d457af41bf24/?from=1000&to=1004#t1003)).
- **fixed** Vannaka's sword and shield came after his line was continued; live gives them as it shows
  ([t689](https://rsprox.com/recordings/f31903ebe79747f59829d457af41bf24/?from=687&to=692#t689)).
- **fixed** An open tutorial door or gate now leaves an invisible wall in its doorway ([t987](https://rsprox.com/recordings/f31903ebe79747f59829d457af41bf24/?from=985&to=990#t987)).
- **fixed** Completion plays jingle 153 (it played 238), and the scroll lists only "1 Quest Point" and "Access to the
  Mainland!" ([t1028](https://rsprox.com/recordings/f31903ebe79747f59829d457af41bf24/?from=1026&to=1030#t1028)).
- **open** The Magic Instructor's leaving question and its options are worded differently live
  ([t1047](https://rsprox.com/recordings/f31903ebe79747f59829d457af41bf24/?from=1044&to=1056#t1047)). The words are generated dialogue data.

## Runs

### 2026-11-02 · agent · capture audit

- **Source:** rsprox database recording 826 (rev 234) and the OSRS Wiki.
- **Result:** the completed journal now matches the captured 39-line Tutorial Island narrative; the quest was renamed Learning the Ropes on 11 February 2026. Completion at tutorial step 671 and the stage following varp 281 to 1000 were already correct.
- **Checked:** `node tests/qh728-q129.test.cjs` (7 pass, including the new journal case).
- **Not checked:** no in-progress journal capture and no live replay.

### date not recorded · agent · model not recorded

- **Source:** issue [#728](https://github.com/RSPSApp/tsps/issues/728) supplemental (q129); moved here from its ledger on 2026-10-29. Proven against plugin hashes, not a commit, so a later plugin change is not flagged automatically.
- **Result:** varp 281 = 1000; QP +1.
- **Checked:** relog (completion and 25-coin bank balance kept).
- **Not checked:** Lumbridge destination and optional repeat dialogue unverified; Pinned Quest Helper has no route for it; Overlay unchecked.
- **PRs:** [#1137](https://github.com/RSPSApp/tsps/pull/1137).
