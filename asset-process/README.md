# asset-process

The tools, rules, briefs, prompts and review method an AI agent team uses to make game assets for this server
that read as genuine Old School RuneScape assets: a harness that draws what the game draws, rules measured from
the game's own assets, blind rebuilds scored by gates, and originals judged by a person in short review sittings.

Start with [PROCESS.md](PROCESS.md) (the method and who does what; section 10 is the current v2.0 standard), [METHODS-BLENDER-AND-2D-TO-3D.md](METHODS-BLENDER-AND-2D-TO-3D.md) (the complete Pure-Blender and 2D-to-3D `TRELLIS.2` → seam-locked OSRS authoring workflows, calibrated blind visual gate, and falsified dead ends), and [SETUP.md](SETUP.md) (what to install and which game data you must supply yourself). [INVENTORY.md](INVENTORY.md) lists what was taken from the original working folder and what was left out, and why.

| Folder / File | What it holds |
|---|---|
| `METHODS-BLENDER-AND-2D-TO-3D.md` | step-by-step Pure-Blender (4-stage craft) and 2D-to-3D AI-assisted (`TRELLIS.2` → ray-strip → MRF seam-fairing → seam-locked QEM → OSRS HSL) workflows, plus blind visual gating |
| `asset_paths.py`, `config.example.toml` | the one place every machine path is set |
| `tools/` | the harness and the core tools: cache reader, model writer, Blender bridge, line-ups, figures, scenes, the scenery and worn-gear gate; the v2.0 shared tools `a22lib.py` (archive-22 skeletal codec and packer), `stretchcheck.py`, `motiondelta.py`, `tsps_budget.py`, `hd_craft.py` |
| `author-pack/` | what an author reads: `RULES.md`, the briefs, the room, wall-decoration, player-gear and fashion rules, small author tools; the v2.0 standard `STANDARD-v2.md`, the measured TSPS limits `TSPS-BUDGET.md`, and the HD briefs (`BRIEF-hd-boss.md`, `BRIEF-a22-animation.md`, `BRIEF-hd-weapon.md`, `BRIEF-hd-room.md`) |
| `portable-cache/` | **Custom OSRS Cache Asset Pack v3**: `custom-osrs-pack.zip` (our own assets as raw revision-239 cache payloads, no stock Jagex data), its `manifest.json`, the standalone packer `pack_into_cache.py` + `_rs2cache.py`, and a README with the module table and the owner-verdict status of each module |
| `studies/` | one folder per study: its rules (`*.md`) and the scripts that measured them and check against them (`research-*`), and the tool builds (`tools-*`) |
| `gates/` | index of every gate and checker, with its command |
| `render/` | the renderer contract, scene format and picture presets |
| `sittings/` | the review page maker and collector, the spec format and a sample |
| `prompts/` | the agent prompts as templates (`{ROOT}`, `{BUILD}`, `{PYTHON}` ...); `authors/` and `producers/` examples |
| `teacher/` | the Teacher role (`SKILL.md`, `core/`, `templates/`, `playbooks/`, `exam/`, `check.sh`) and a project template |
| `examples/barrel/` | the worked example of a model written by script |
| `client/` | the Rust client source the harness is built on, the reference-sheet program and how to build them; the prebuilt executables are a release download (`client/BUILD.md`) |

Nothing here is the game's own data: no stock cache files, keys, real models, pictures or sheets of real assets. `portable-cache/` holds only entries we authored, each checked by id and by content against a stock revision-239 cache (0 stock entries); you supply the cache it is packed into.

Only the owner's grade of a render is acceptance. A gate score, a checker pass or a Teacher's prediction means an asset is ready to be shown, nothing more.
