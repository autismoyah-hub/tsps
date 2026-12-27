# Experimental asset methods

Start with [the sheet-only method](sheet-only.md) if you have a finished, posed and painted design. The selector chooses one design. A different maker gets **two pictures and a short brief** and builds a standing body from scratch. The original study's preferred version kept the design's character and gave the maker freedom over its construction.

If you have an idea, one painting, an object, clothes, a person, a place, a pet, an effect, an interface or a fight, use [the field guide](methods.md). [Evidence and limits](evidence.md) explains which steps were compared. [Review record](review.md) is a copyable handoff for the next person.

Everything here runs beside [the standard kit](../README.md). Keep this folder next to `kit/` and `craft/`. The experimental commands live in [run.py](run.py). The standard command and its defaults are unchanged.

## Try it without a game cache

The tested setup uses 64-bit Windows, Python 3.11 or newer and Git. These PowerShell commands keep all generated files outside the checkout. If you already have the fork's `asset-process` branch, start inside its `asset-process` directory and skip the fetch.

```powershell
git clone --depth 1 --filter=blob:none --sparse --single-branch --branch asset-process https://github.com/autismoyah-hub/tsps.git tsps-assets
Set-Location tsps-assets
git sparse-checkout set asset-process/experimental asset-process/kit asset-process/craft
Set-Location asset-process
```

```powershell
$env:PYTHONUTF8 = '1'
$A = (Get-Location).Path
$X = Join-Path $A 'experimental/run.py'
$K = Join-Path $A 'kit/osrs.py'
$Work = Join-Path (Split-Path (Split-Path $A)) ('my asset study ' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $Work -ErrorAction Stop | Out-Null
Write-Output $Work
Set-Location $Work
python -m venv .venv
$P = (Resolve-Path '.venv/Scripts/python.exe').Path
& $P -m pip install -r (Join-Path $A 'kit/requirements.txt')
& $P $X doctor
& $P $X test
& $P $X demo first
& $P $X sheet inspect first/worked --high 230 --size 2
```

Use [these exact package versions](requirements-tested.txt) instead of the kit requirements to reproduce the tested Windows Python 3.13 setup. The GLB reader needs a current trimesh with `load_scene`. Use the same interpreter throughout. Installation can require network access. The demo and automated tests run locally without a cache, service or API key.

**Expected result** — the test suite ends with `OK`. The demo writes a new `first` folder. The inspection lists 1,810 solid triangles, 230 units high, two tiles, zero flat faces, zero textures and an empty `issues` list. Repeating the demo requires another destination.

| Open in order | What to look for |
| --- | --- |
| `first/selector/choices.png` | Two painted GLBs at 35° and 90°. The worked example uses the second bird, with a long bill and swept crest. |
| `first/maker/` | Exactly `BRIEF.md`, `sheet.png` and `above.png`. Give a fresh maker a copy of this folder alone. |
| `first/worked/` | [Measured points](example/landmarks.csv), a [standalone Skin builder](example/build.py), model, manifest and [notes](example/notes.md). Keep these out of the maker's view. |
| `first/fit.png` | The drawing, the rebuilt body, outline differences and interior differences. Look at both sides of the breast, the gold band, eye direction and staggered feet. |
| `first/checks.json` | Technical checks on the saved model. They cannot judge the design. |

The demo uses two original test designs and a separately written answer. It exercises the handoff. To check the answer independently, [repeat the build in a fresh folder](review.md#repeat-the-example-from-source). It cannot select a good concept or turn pictures into a finished model automatically.

## Follow the maker's steps

Stay in the same shell with `$A`, `$P`, `$X`, `$K` and `$Work` set. For a first practice run, the commands below use the worked answer. In a blind trial the maker writes their own builder in a fresh private folder.

```powershell
& $P $K sheet read first/maker/sheet.png first/read --as 0,90,180,35 --high 230
& $P $K run first/worked/build.py
& $P $K sheet make first/worked/model.bin first/turn.png
& $P $K sheet make first/worked/model.bin first/high.png --tilt 40
& $P $K sheet make first/worked/model.bin first/low.png --tilt -40
& $P $K sheet beside first/worked/model.bin first/maker/sheet.png first/check-fit.png --as 0,90,180,35 --high 230
```

The [full procedure](sheet-only.md) covers searching for an original, preparing a real handoff, the optional measurement exercise, comparing two answers, and checking motion and play. Use `& $P $X sheet --help` or `& $P $X sheet brief --help` for arguments.

## Optional native review on Windows

The offline checks need no installation of game files. For native review use an authorised local revision 239 installation and the kit's bundled renderer. Follow [kit setup](../README.md) if needed. Set `OSRSKIT_CACHE239` to the existing unpacked cache directory. Pick a scratch volume with enough free space. For example, if `$Cache` already holds the full path to the local cache, use `$env:OSRSKIT_CACHE239 = $Cache` in PowerShell. These variables affect only the current shell and its children.

```powershell
$env:OSRSKIT_SCRATCH = Join-Path $Work 'review scratch'
& $P $K doctor
& $P $X native board first/worked --out first/board.png --peers none
```

A successful board confirms the client can render the example. For a real evaluation choose peers doing the same job. A board or a staged client film is a different test from a recording of an actual encounter.

`sheet compare` and the `native` commands in the [field guide](methods.md) use a new scratch folder per call. Use a writable copy of the asset outside the kit. The wrapper also sets `OSRSKIT_LIMIT=1` during that call for kit versions which honour it. Before launching, they require at least 30 GiB free and room for one cache copy plus 128 MiB while leaving 25 GiB. For longer reviews, `native` also rechecks that reserve before the kit copies each `main_file_cache.*` file with Python. The check covers those copies only. Concurrent writers and long recordings can still exhaust a volume. Run one renderer at a time, watch free space, and keep outputs outside scratch. The temporary folder is removed after success or a handled failure. A hard kill or locked file may leave that run's `study-*` directory. Check ownership and closed processes before reclaiming it. Never empty the shared scratch root. Plain `kit/osrs.py` commands retain the kit's own storage behaviour.

## If a step fails

| Symptom | Action |
| --- | --- |
| Missing module or kit | Confirm `$P` is the interpreter used for installation and `$X` points into the same checkout as `$K`. Run `& $P $X doctor`. |
| Existing target or read-only tree | Choose a new name outside the checkout. The experimental sheet writers refuse to replace a board or maker folder. The standard kit may replace its own prior outputs. |
| No visible faces, missing paint or a blank angle | Inspect the GLB's pose, winding, colour and UVs. Bake a static, self-contained copy. Check the [supported inputs](sheet-only.md#prepare-the-source). |
| Two views touch or feet are misread | Check the ground and the gap between panels. For an equal four-cell sheet of width W, use `--cuts` at W/4, W/2 and 3W/4 in pixels, comma-separated. Recheck the grid against the feet. |
| Inspection reports issues | Read the JSON and correct the source. Exit 1 means a technical mismatch or a failed operation. Invalid CLI syntax exits 2. In PowerShell check `$LASTEXITCODE` after each command. |
| Native client is unavailable or clips a subject | Use the offline steps and mark native review outstanding. Check the renderer, cache revision, free space and scale before comparing again. |

Keep private designs, game references, comparison keys, credentials and local paths out of shared changes. Only the owner can accept the result.
