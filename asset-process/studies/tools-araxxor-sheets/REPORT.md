# Araxxor 13668 · sheet and gate wrapper for blind Phase 2 rebuilds

Private to this machine: everything here comes from the game cache. Built 2026-11-28 with
`P = {PYTHON} -I -B`, run in this folder from Git Bash. No shared tool was edited:
`tools-titan-sheets/`, `research-tone/`, `research-creatures/`, `research-paint/`, `research-npc/` and
`research-boss-anatomy/` are imported read-only. Their storage is redirected into `./teacher-only/13668/` the way
`titan.setup` does it. Bytecode writing is off (`-B` and `sys.dont_write_bytecode`), and there is no `__pycache__` anywhere.

## Files

| file | what it is |
| --- | --- |
| `araxxor_titan.py` | The wrapper over `titan.py`. It sets `titan.ROOT` to this folder, `ATTACKS[13668]` to the eight attacks and `DEATH[13668]` to 11481 (stand 11473, walk 11474). It patches `tl.real_mesh(13668)` to return the one-model mesh: 54289 then 54290, faces offset, and every per-vertex and per-face list (labels, face labels, alpha, priorities, colours, depth, render types) concatenated in order. Filters: `body` hides labels 4, 5 and 255 (654 faces) for the body sheet and close-ups; `nodome` hides label 255 for the pose diagnostic layers. The camera is framed on the body for the pose and action pictures. Actions: `fixtures body-sheet effects-sheet pose actions detail materials tone verify overview`. |
| `araxxor_gate.py` | The Teacher gate. It is `teacher_gate.py rebuild-npc` for 13668: the stock `gate_npc` gate plus decomp's solid-body paint/light split for each attack, then the small-mark detail line, plus informational STRUCTURE lines. Its default attacks are nine: the eight of TRACK2-TARGET plus 11493. |
| `author_check.py` | The author-side self-check. It reads only the submission and `packet-13668/`. |
| `packet-13668/` | **Author-visible**: 711 files (700 PNG, plus JSON and two MD files). See `packet-13668/SHEET.md` and `AUTHOR-CHECKS.md`. |
| `private-fixtures-13668/` | Teacher only: `ceiling`, `jitter2-tones16`, `jitter5-tones32-hue3`, `leg-unlabelled` (one model each, `.bin` + `.json`, read back field for field). |
| `teacher-only/13668/` | Teacher only: harness scratch, gate runs (`submissions/<stem>-*/summary.json`, per-attack gate and tone logs), distinctness data, `verify.json`. |
| `logs/` | The console logs of every run below. |
| proof | `{ROOT}/render/tools-araxxor-sheets-proof/packet-overview.png` (2400 × 3328) |

## How an author uses the packet

Read `packet-13668/SHEET.md`, then `packet-13668/AUTHOR-CHECKS.md`. Build one model: the body first, then the dome as
the last 380 faces (vertex label 255, face label 255, alpha 254). The spiral (label 5), the pool (label 4) and the 162
bristle cards (alpha 10) belong to the same model. To self-check:

```bash
{PYTHON} -I -B {ROOT}/studies/tools-araxxor-sheets/author_check.py PATH/submission.json
```

This prints the structure and counts against the packet's aggregate tables, plus the label-centroid gap. It writes the
six axis-view comparison pictures and `check.json` to `PATH/../author-check/`. On the encoded reference it reads
1.0 outline overlap and 1.0 same-paint share in all six views, with a 0.0 centroid gap (Teacher-side self-test in
`teacher-only/13668/author-check-ceiling/`).

## How the Teacher scores a submission

```bash
cd {ROOT}/studies/tools-araxxor-sheets
{PYTHON} -I -B araxxor_gate.py rebuild-npc 13668 PATH/submission.json
```

The exit code is the worst verdict (0 PASS, 1 BORDERLINE, 2 FAIL). Results go to
`teacher-only/13668/submissions/<stem>-XXXX/summary.json`. A full run takes on the order of half an hour to an hour (9 × gate +
9 × decomp + detail; not timed precisely).

Calibration only: `--attacks 11493 --no-detail`.

To rebuild the packet: `$P araxxor_titan.py fixtures`, then `body-sheet`, `effects-sheet`, `detail`, `materials`,
`actions`, `pose`, then `verify`, then `overview`.

## Gate calibration (run; logs in `logs/`)

The runs were: the eight TRACK2 attacks with the detail line (`logs/gate-*.log`), plus a supplementary 11493 run
(`logs/gate11493-*.log`). The counts below are scored lines (INFO lines excluded).

| fixture | attacks | scored lines PASS / BORDERLINE / FAIL | solid body max paint / light | small marks | verdict |
| --- | --- | --- | --- | --- | --- |
| ceiling (re-encoded one model) | 8 + 11493 | **279 / 0 / 0** | 0.0 / 0.0 | PASS, 0.0 of 78 missing | **PASS, every attack** |
| jitter ±5, tones 32, hue +3 | 8 + 11493 | 171 / 54 / 54 | 15.66 / 4.41 | BORDERLINE (25.7 of 78) | **FAIL, every attack** (colour distance 4.80; tone 13.9-17.3; overlap 0.86-0.88) |
| one front leg (labels 170-175) frozen | 8 + 11493 | 203 / 25 / 51 | 0.11 / 0.12 | PASS (2.0 of 78) | **FAIL, every attack** (motion only: overlap lost against standing, outline overlap) |

On the ceiling, every motion line reads outline overlap 1.0 and tone 0.0. The leg control is identical at rest and
fails only in motion, which is what it should do. `jitter2-tones16` is written but was not run here
(research-boss-anatomy measured it BORDERLINE on 11480).

## Decisions and findings

- **Attack set.** `sequence-distinctness.json` lit-draws each sequence at 8 matched fractions (yaw 704) and measures the
  share of figure pixels that differ.
  - **11477 acid_leak and 11478 acid_spray are the same body motion (0.0).** They are kept as the brief specifies;
    together they count once.
  - 11476 against 11477 is 0.30. Every other pair is ≥ 0.66.
  - **11493 acid_cannon is distinct** (≥ 0.79 from every other sequence) and its ceiling is clean, so it was added as
    the ninth gate attack and is shown in the packet.
- **Orientation.** The head faces **−z** in cache coordinates (the `front` views show the face). Labels 16-60 are the
  abdomen, not the head. Labels 128-133 are a rear leg and 164-175 are the front pair. A first draft of the close-ups
  had these backwards. I caught it on the top view, fixed it and regenerated. The fixture note was corrected to "front
  leg"; the bytes did not change.
- **Bristle cards.** 328 faces at alpha 10 make 163 shells: 162 two-triangle cards plus one four-face shell (two cards
  sharing a vertex, on a −x leg of pair 2). There are 18-22 per leg, all on the three outer segment labels. Per-leg table
  in `effects/effects.json`.
- **Blind safety.** `verify` passed with no problems. It checks that the packet holds only `.md`, `.png` and `.json`
  files, that every PNG opens, that all 18 views × 7 layers and the 96 × 4 pose layers are registered, and that no
  label has min/max. A scan finds no list of raw coordinate triples or vertex/face arrays in any JSON, and no packet
  file matches a private `.bin` byte for byte. What the packet does give, as the Royal Titans packet did: label
  centroids and vertex counts (the gate scores the centroid gap), bounds, view frames, and the known leak of sheet_boss
  (where every face has its own paint, the paint and ink maps outline faces).

## What did not work or stays unproven

- `titan.py`'s own `sheet` action cannot run on Araxxor as is. `sheet_npc` loads the NPC through `cmesh.load`, not
  `tl.real_mesh`, so it would paint the dome opaque. The wrapper patches `cmesh.load` for that one call to hide the
  effect faces.
- `titan.py`'s `phases`, `gallery`, `board`, `game-marks` and `marks/` catalogue (supplement / phase_poses /
  material_boards) were **not built** for Araxxor. Their roles are covered by `actions/` + `poses-*.png`,
  `alpha-bands.png`, the close-ups and the effects sheet. There is no visibility-class (phase) panel set.
- The tone diagnostic (`decomp`) ran through the wrapper inside every gate run above, and `materials` ran. The separate
  `araxxor_titan.py tone` action is written but was not run on its own.
- The ninth attack was calibrated in a separate `--attacks 11493 --no-detail` run, not in one nine-attack invocation.
  The default invocation now runs all nine but has not been run end to end.
- Pose and action cells use a body-framed camera with the 1.7 margin. The spider is small in its 420/800 px cells, and
  no cell touches the border. The spiral rising in the spawn is outside that frame (spawn 11482 is not in the packet).
- The leg close-ups crop around the front +x leg's label box, so a neighbouring leg also appears in the frame.
- The dome's refraction cannot be shown as paint. The effects sheet shows its paint at 55% and the lit pose cells show
  the real game image.
- As TRACK2-TARGET.md section 6 says, whether the gate's PASS thresholds are calibrated for a spider's motion is
  unknown. The controls show it can fail here, not that a blind PASS means a good spider. Only the owner's judgment
  of the render accepts a rebuild.
