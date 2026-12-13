# Forge MCP · 9.3.22 development freeze

A local authoring server for original OSRS-style assets and playable TSPS scenes. This directory contains the full frozen Python distribution, tools, schemas, ten short author cards, example workflows, playbooks, tests and agent skill. No previous chat or Teacher session is needed to start.

**New author** · [Operating instructions](AGENTS.md) · [Ten domain entry points](DOMAINS.md) · [Agent skill](kit/asset-system/forge/skills/osrs-asset-forge/SKILL.md) · [Release manifest](kit/handoff.json)

## Install and check

Use Python 3.13 on Windows x64 for the tested path. Run these from this directory. Keep the environment and commissions outside `kit/`. The verifier checks the exact installed file set.

```powershell
py -3.13 -m venv .venv
$python = (Resolve-Path .venv\Scripts\python.exe).Path
& $python -m pip install -r requirements.txt
& $python -I -B verify.py --replay
& $python -I -B verify.py --config toml
```

On a system with Python 3.13 and a different environment manager, use its interpreter in place of `$python`. Native executables have separate platform requirements. The check uses disposable directories, with machine-specific Forge paths removed. Expect 129 tools, 10 guides, 67 onboarding responses, then creature, room and animation replays. A standard-library-only integrity check is available with `python -I -B verify.py --hashes`. Omit the option for integrity and discovery only.

## Connect your agent

* **Codex / T3 using Codex** — Merge the printed section into the active Codex configuration, normally `~/.codex/config.toml`. Replace any existing `osrs_asset_forge` entry. For a client with a graphical stdio setup, copy the command, arguments and environment as separate fields.
* **JSON MCP clients** — Run `& $python -I -B verify.py --config json` and merge the entry into `mcpServers`.
* **Any local stdio host** — The executable is the environment's Python. Its arguments are `-I`, `-B` and the absolute path to [server.py](kit/asset-system/forge/mcp/server.py). Use the full server. The motion-only launcher has a smaller catalog.

The helper prints configuration without editing your settings or reading credentials. Add the paths for the job below, restart the client and open a new session. Regenerate the settings if you move this folder. Give the agent [AGENTS.md](AGENTS.md) or the linked skill when working outside this tree. Start with one sentence, for example

> Use Forge to make an original two-state tide clock for a fishing lobby. Players should see when the next catch opens from either approach. Show the working change in game.

Confirm `get_agent_bootstrap({})` lists ten domains and `forge_doctor({})` reports the dependencies for the job. Then request one card, for example `get_agent_bootstrap({"domain_id":"object_furniture"})`. The agent can call `read_guide` with the same domain ID for exact examples. Use `compact:false` on bootstrap for the longer workflow.

## Connect native tools as needed

[Repository setup](../SETUP.md) describes the game data and optional tooling. [Client builds](../client/BUILD.md) covers the native viewers. The portable server uses explicit paths. Add absolute paths to the generated MCP environment, using forward slashes in Windows TOML. Configure the capabilities you need and test one real reference before commissioning work.

| Job | Configuration |
| --- | --- |
| Native scenes, actors and objects | `OSRS_CACHE_239` points to the disk cache directory. `OSRS_ARENA_VIEW` points to the compatible arena viewer. For clocked studies use `OSRS_ARENA_CLOCK_EXE` where requested. |
| Wearable and carried art | `OSRS_W1B_LAB_EXE` for the [fit lab](../studies/research-w1b-armour-sets/build_lab.py), `OSRS_RESEARCH_ITEMS_EXE` for inventory. If pose extraction fails, supply trusted alternate lab paths in `OSRS_W1B_TRACK_LABS` separated by `;` on Windows. Recheck both fits with tracking. |
| Panels and shared resources | Node 22 via `OSRS_NODE_EXE` or PATH. Pass `cache_file` pointing to a local JSON file such as `{"revision":242,"root":"C:/data/osrs-242"}` for native font previews. |
| Effects and moving materials | The generated environment points `OSRS_FXPACK_PY` at the bundled helper. Supply the requested actor, local source and target caches by revision in the study. |
| Concept and mesh work | Use authorized reference inputs and a permitted concept tool in the agent session. For Blender tasks set `OSRS_BLENDER_EXE`. Optional mesh import paths can require `trimesh`. |
| Capture and delivery | `OSRS_FFMPEG_EXE` for video. `OSRS_FORGE_RUNS` selects a writable output root. `OSRS_TSPS_REPO` may point to a dedicated TSPS test checkout. Follow [the host rules](../../AGENTS.md) for its own worktree, ports and client. |

A verified installation can run offline exercises without any game cache. Game data, the native executables, a concept service, and an isolated live TSPS host are separate inputs. The verifier does not install or launch a game server. Keep the source cache read-only and stage changes in a fresh copy.

## Freeze and evidence

This is the unpacked **Forge-9.3.22-dev-033f440** distribution with all 255 payload files and its original manifest. The same archive was independently installed on MSI with Python 3.13.7. The packaging checkout was tested with Python 3.13.17. The server build and handoff identify this freeze. Older version labels in the compatibility contracts, legacy setup helper and skill describe their own revisions.

* Source revision `033f44071b39a81eadcb91391541ead9bd4863e4`
* Original ZIP SHA-256 `84f68849977e792b60603566e310ac9014ef72e5b4755c1c0381c8a303492a29`
* Handoff SHA-256 `4ad16704bd92ce5e5ccaf7e96acdf836935d984e1d86eab836e58d368bd4404b`

The ZIP digest identifies the original distribution, not a GitHub-generated download. Use `verify.py` for this checkout. Keep experimental edits in a separate copy. If a digest differs, check for line-ending conversion, local changes or generated files before restoring a clean copy.

[Domain limits](DOMAINS.md) describe what needs a fresh test. [Research goals](kit/asset-system/forge/AUTHORSHIP.md) and [evaluation method](kit/asset-system/forge/QUALITY.md) describe the longer programme. The freeze establishes a repeatable starting point. Artistic parity, a 100× gain and a fully independent ten-domain live production remain unproven.

