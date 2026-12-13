# Playbook: `media_showcase` — Native Turntable & Combat Reels (Forge v6.0-frozen)

> **Acceptance Rule:** A clean MP4 showcase reel makes moving assets inspectable; **the owner's judgment of the moving native render is the only acceptance (`AGENTS.md` Rule 1).**

## Delivery format (`encode_showcase_reel`)
- **Native Frame Authority:** Always assemble showcase reels from **real native client renders** (`arena_view.exe`, `w1b_lab.exe`, or live TSPS client captures) — never from placeholder pure-Python diagnostic wireframes.
- **Standardized Encoding:**
  - Resolution: **`1280×840 @ 25 fps`**, H.264 High Profile (`yuv420p`, `+faststart`, crisp CRF `16–18`) + decoded keyframe contact sheet so every frame is visually inspectable.
  - Zero unauthorized paid video/image APIs (`$0.00` default; optional BYOK bridges stay disabled unless explicitly authorized).
- **Verification:** Verify stream dimensions, fps, codec, and duration, inspect decoded non-intro frames, and verify `0` private cache exfiltration.
- **TSPS Pack:** `showcase-1280x840.mp4`, decoded frame contact sheet, stream verification metadata, `SHA256SUMS.txt`.

## Continuous play

Record the real client canvas and keep a full-window still to show what the canvas leaves out.
Retain the unedited stream, timestamps, game state, package hashes, click or command log and restoration receipt.
Log both a held target and movement where relevant. Track a full cycle through recovery. Check the last
observed animation frame against the sequence length, especially when an actor is removed on a server tick.

Call `encode_showcase_reel` with `gameplay_video`, a new `out_mp4`, a neutral `title` and one or two
`concept_sheets` in display order. Omit `model_bin` in this mode. With two concepts, give the lower one
its own `second_title`. Reserve 548 pixels on the selected edge during the opening. Choose `intro_s` so
the key motion and its design appear together, then check that the panel clears before the action
crosses its edge. Use four or eight times in `sample_s`. For a targeted attack show charge, warning,
launch, movement, impact, residue, a stationary comparison and the final pose.
Measure player location against the initial target at warning, launch and contact. Camera motion alone
cannot establish an escape. Preserve failed trials where the player starts too early or too late.
The source runs once at its recorded rate. Conversion to 25 fps may skip or repeat frames. Audio is omitted.

Set `OSRS_FFMPEG_EXE` to a local build with H.264 support when FFmpeg is outside PATH.
Check the returned source and output frame counts, timestamp gaps, hashes, duration and decoded sheet.
The source report counts gaps over 50 ms and lists the start of every gap over 100 ms. After the
opening, a 25 fps probe removes near-duplicates with FFmpeg mpdecimate and checks for a half-second
window containing at least six retained pictures. This catches slow slide reels. A moving overlay
can fool it and a mostly static shot can fail it. Inspect the actual scene and keep the source.
These checks cannot establish the origin of a recording or whether a cue is readable. Review the visible
event against the client and server logs. A queued graphic can appear in a log before it is visible.

## Inspect a continuous take

Study a native peer, a strong prior take and a failure from the same task at play size.
Mark where the motion becomes visible and where it disappears. Plan two different lines
of sight. Keep one for a separate check. Decide what must be seen before recording.
Use only local captures and original concepts. Keep source, state and input logs private.

For a six-second or longer clip, call `encode_showcase_reel` with these arguments.
Replace the paths, times and boxes with observations from your own recording.

```json
{
  "gameplay_video": "take.webm", "out_mp4": "cut01.mp4",
  "title": "The opening", "concept_sheets": ["design.png"],
  "intro_s": 2, "panel_side": "auto", "sample_s": [0.6, 2.4, 3.8, 5.4],
  "beats": [
    {"name":"Reveal", "start_s":0.4, "end_s":1.2, "box":[112,90,680,645]},
    {"name":"Contact", "start_s":3.72, "end_s":3.88, "box":[540,282,745,480]},
    {"name":"Recovery", "start_s":5.2, "end_s":5.6, "box":[374,120,824,623]}
  ]
}
```

Use seconds from the first picture, start inclusive and end exclusive. Supply 1 to 16
uniquely named windows per inspection. Boxes use left, top, right and bottom edges
on the scaled, padded 1280 by 840 picture before the panel. Exclude right and bottom
edges. Include all positions of the subject over that window. Split a moving path
into short windows. Use a rehearsal with the opposite panel side to see a hidden edge.
Check visible onset against logs with a shared event. Client and server clocks can differ.

Auto chooses one side for the take, minimizing the worst fraction of a box obscured,
then the sum of those fractions, then preferring left. With no beats it defaults to left.
Force left or right to test one change. The panel slides off over the last 0.48 s of
the opening. Check `overlap_px` at the first protected frame. If both edges conflict,
change the staging or clear the panel earlier. Keep a complete opening comparison.

Read `beat_review.advice` and each beat's `advice`. The encoder compares source and
25 fps checksums before compositing and checks decoded output timestamps. A trace
mismatch stops delivery. For beat proof use a local FFmpeg with named showinfo
filters, fps, mpdecimate, libx264, PNG and fps_mode passthrough support.
If the trace fails, check the build and source timing. Preserve the original.

* Compare source starts (`capture_frames`) with those surviving anywhere in the
  conversion (`retained_capture_frames`). `matched_ticks` counts output ticks in the
  window mapped to source starts also inside it. A held picture can span many ticks.
  If a brief cue disappears, warm up and record again. Test a longer native pose if
  compatible with gameplay. Never patch in stills or slow the recording.
* Inspect `-beats.png` locally. Each row shows the source nearest the window midpoint
  and three decoded samples around a central tick, expanding to the window edges.
  Short windows can borrow context or repeat an endpoint. Check the source times under
  the MP4 labels. Crops fit 384 by 248 without enlargement. Widen clipped boxes.
  For a spark lost against the face, rotate the camera to expose clear space along
  its path. Check the same event at the original scale and a second angle.
* Verify the full-size movie at speed. A marked region is an author's claim.
  Counts, panel geometry and checksum agreement cannot identify a pose, distinguish
  camera movement from player movement or judge legibility. Advice is for review.
  Keep diagnostic labels out of the blind presentation. Only the owner judges.
