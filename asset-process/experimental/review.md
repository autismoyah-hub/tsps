# A review another maker can repeat

[Start here](README.md) · [Standing studies](sheet-only.md) · [Other assets](methods.md)

Keep one private record per decision. A selected concept, a successful build, a preferred comparison and an owner verdict answer different questions. Write **untested** where evidence is missing. Keep the name key and prior judgements away from a blind reviewer until their answer is recorded.

## Before handing over

- Record the job, usage distance, expected dimensions, target game revision and one likely failure. State what would cause a return to the designer.
- Record the source permission and selected revision. Save the alternative and a reason for the choice. Check both sides, face, silhouette, support and paint. If a required part is hidden in every view, repair the reference first.
- Copy only the pristine maker folder into the maker's workspace. For the default method, list the contents and check for exactly `BRIEF.md`, `sheet.png` and `above.png`. Use neutral folder names. Keep the comparison key elsewhere.
- Give each maker the same kit version, clock, dimensions and output requirements. Keep the drawings immutable. A correction to the drawings starts a new version for everyone.

## Repeat the example from source

After [the quickstart](README.md#try-it-without-a-game-cache), run this block from `$Work`. It tests the saved builder without copying its generated answers. It creates a fresh, small folder for inspection. Read a builder before running it. The kit's directory guards are no sandbox for arbitrary Python.

```powershell
Set-Location $Work
$Source = Join-Path $Work 'first/worked'
$Repeat = Join-Path $Work ('repeat-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $Repeat -ErrorAction Stop | Out-Null
Copy-Item -LiteralPath (Join-Path $Source 'build.py') -Destination $Repeat -ErrorAction Stop
& $P $K run (Join-Path $Repeat 'build.py')
if ($LASTEXITCODE -ne 0) { throw 'The fresh build failed' }
& $P $X sheet inspect $Repeat --high 230 --size 2
if ($LASTEXITCODE -ne 0) { throw 'The saved model missed the brief' }
foreach ($File in 'model.bin','asset.json') {
    $Before = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $Source $File) -ErrorAction Stop).Hash
    $After = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $Repeat $File) -ErrorAction Stop).Hash
    if ($Before -ne $After) { throw "Rebuild differs at $File" }
    Write-Output "$File $After"
}
```

Expect two matching hashes. For a new asset use its actual brief and copy every declared input, including any original local helper modules. For a rigged actor compare the whole file list, all models, sequences, bases and frames. For a wearable compare pickup, worn and head variants, definition fields and inventory camera. Separate logs containing temporary paths from game files. Explain and investigate any difference.

## Check the comparison itself

With the [native setup](README.md#optional-native-review-on-windows) and the two example builds above, use the repeat as a control.

```powershell
& $P $X native check $Source --all
& $P $X sheet compare control $Source $Repeat
```

The two rows in each control image should have identical pixels. Read the full diagnostic even when the command succeeds. For example, in the tested kit the original practice body has 19 shells and zero open edges, yet the checker reports 724 crossing faces at rest. The wing and tail volumes pass into the trunk. Examine how those joins would move before considering a rig. This control checks reproduction and camera consistency only. For a choice between interpretations, use [independent builds](sheet-only.md#compare-and-extend).

## Decide what to change

| First place the problem is visible | Check | Send the revision to |
| --- | --- | --- |
| Original at play size | Gesture, silhouette, expression, use, action path | Selector or concept artist |
| Drawings | Facing, asymmetric mark, ground, matched pose, UVs, exposure | Person preparing the packet |
| Standing model beside the drawings | Height, depth, support, paint boundaries, negative spaces, hidden side | Maker |
| Rigged neutral only | Rest transforms, labels, pivot geometry, winding, colour | Rigger |
| Saved animation | Decoded contacts, joins, planted motion, interrupted return, occlusion | Animator |
| Staged client | Scale, lighting, peer comparison, camera and actual icon or dialogue crop | Maker and reviewer |
| Running encounter | Delivered sequence, correct tile, event, projectile origin, player visibility and reset | Integration owner |

Show the same views before and after a repair. A single close-up may conceal a regression at distance. For a blind comparison use one order per viewer, balance orders across viewers and ask one question at a time. Permit a tie or an unreadable view. Record the first specific defect, angle and cycle before revealing the key. If known controls fail, discard that judgement round and repair the test.

## Private record to copy

```text
Task and required player action =
Asset type, method and deviations =
Source permission, design revision and strongest alternative =
What determined selection =
Kit commit, cache revision if used, Python and package versions =
Input file list and hashes =
Maker files supplied, dimensions, time and inferred details =
Build command, working folder and declared dependencies =
Output list and hashes, fresh rebuild differences =
Checks run, exit codes, warnings and unexplained issues =
Drawing check and unseen angle =
Assigned scale, matched peers, comparison order and question =
Native evidence, exact camera, clip and cycles =
Controller event, measured contact and discrepancy =
Actual gameplay evidence, build revision and players present =
Weakest specific view or moment =
Untested conditions =
Next repair, responsible role and repeat test =
Scratch removed, free space checked, retained files =
Owner judgement = pending
```

Retain the small sources, brief, decisive comparisons, review record and any evidence required to revisit the decision. Reclaim your own disposable build and renderer scratch once verified. Never include game data, private recordings, private comparison keys or credentials in a public handoff.
