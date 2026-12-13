# Forge • quick start

Use one clean work directory per commission. Supply a one-sentence brief, a local cache and a permitted concept generator. The MCP can run diagnostics with fewer dependencies. No game files, external services, credentials or native executables are bundled.

> Design an original tide clock for a fishing lobby. At play distance the player should know when the next catch opens. Show it in both states and prove the interaction.

## Start the local MCP

Use a Python environment with NumPy, Pillow and SciPy. Development tests used Python 3.13 on Windows. Register this stdio entry for the session after replacing both absolute paths.

```json
{
  "mcpServers": {
    "osrs-asset-forge": {
      "command": "/absolute/path/to/python",
      "args": ["-I", "-B", "/absolute/path/to/asset-system/forge/mcp/server.py"],
      "env": {"OSRS_FORGE_STRICT_ISOLATION": "1"}
    }
  }
}
```

Run `python -B smoke.py` here to exercise all ten cards through a clean stdio process. For native work configure the necessary absolute paths in the server environment. Use `OSRS_CACHE_239` and `OSRS_ARENA_VIEW` for the native scene viewer, `OSRS_W1B_LAB_EXE` for outfits, `OSRS_RESEARCH_ITEMS_EXE` for inventory, `OSRS_FFMPEG_EXE` for video and `OSRS_FXPACK_PY` for the included `../builds/research-effects2/fxpack.py`. Inspect `forge_doctor` for route availability. Test the exact client revision separately.

For motion, keep the primary viewer. If it omits poses, set `OSRS_W1B_TRACK_LABS` in the server environment to trusted absolute lab paths separated by the operating system path separator. Restart Forge. Check `find_held_references` with `probe_tracking` enabled or run a garment seam study. Forge tries the primary first and verifies each alternate against its pixels on both fits. A single sample only checks compatibility.

## Give this to the author

Call `get_agent_bootstrap` with `{"compact":true,"domain_id":"object_furniture"}` for the example, or omit the ID to discover the domains. Follow the card. Check the dependencies, inspect same-function references, draw a new concept and build. Save the weakest native view, predict a correction and check it against an untouched view. Deliver the source, package, matched evidence and known limits. Human feedback is optional.

[Agent skill](skills/osrs-asset-forge/SKILL.md) · [Full research and qualification goal](AUTHORSHIP.md) · [Critic experiments](QUALITY.md)

This development build inherits 9.2 contracts. See the handoff manifest for exact files and version. A working server demonstrates setup only. Full independent order tests and calibrated quality comparisons have separate evidence.
