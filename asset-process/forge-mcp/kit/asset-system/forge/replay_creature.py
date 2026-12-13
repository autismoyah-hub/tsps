"""Offline self-check of this installed MCP. No game assets or image provider needed."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest


def main():
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root))
    from PIL import Image
    tests = unittest.defaultTestLoader.discover(str(root / "tests"), pattern="test_creature_*.py")
    if not unittest.TextTestRunner(verbosity=1).run(tests).wasSuccessful():
        raise SystemExit("Creature geometry tests failed")
    guide = (root/"playbooks/boss_hd_static.md").read_text(encoding="utf-8")
    source = guide.split("## Branching skins")[1].split("```json")[1].split("```")[0]
    with tempfile.TemporaryDirectory(prefix="Creature check ") as scratch:
        folder = Path(scratch)
        Image.new("RGB", (8, 8)).save(folder/"concept.png")
        (folder/"exercise.json").write_text(source, encoding="utf-8")

        def batch(*calls):
            requests = [
                dict(jsonrpc="2.0", id=1, method="initialize",
                     params=dict(protocolVersion="2024-11-05", capabilities={}, clientInfo=dict(name="fixture", version="1"))),
                dict(jsonrpc="2.0", method="notifications/initialized"),
            ]
            requests.extend(dict(jsonrpc="2.0", id=i, method="tools/call", params=dict(name=tool, arguments=args))
                            for i, (tool, args) in enumerate(calls, 2))
            env = dict(os.environ, OSRS_FORGE_STRICT_ISOLATION="1")
            result = subprocess.run([sys.executable, "-I", "-B", str(root/"mcp/server.py")],
                                    input="".join(json.dumps(m)+"\n" for m in requests),
                                    text=True, capture_output=True, check=True, timeout=300, env=env, cwd=folder)
            replies = [json.loads(line) for line in result.stdout.splitlines()]
            by_id = {r["id"]: r for r in replies if "id" in r}
            records = []
            for i in range(2, 2+len(calls)):
                reply = by_id[i]
                if reply.get("error") or reply["result"].get("isError"):
                    raise RuntimeError(reply)
                records.append(json.loads(reply["result"]["content"][0]["text"]))
            return records

        def build(spec, stem):
            return ("build_cad_asset", dict(domain_id="boss_hd_static", boss_spec=spec, out_bin=stem, scale_tiles="1x1"))

        built, change, bend = batch(
            build("exercise.json", "study.bin"),
            ("pose_creature_region", dict(boss_spec="exercise.json", new_spec="eye2.json",
                edit=dict(region="eye", move=[1,0,0]), part="head", protect=["trunk"], scale_tiles="1x1")),
            ("pose_creature_region", dict(boss_spec="exercise.json", new_spec="curve.json",
                edit=dict(region="eye", axis=[0,0,1], bend_degrees=20),
                part="head", protect=["trunk"], scale_tiles="1x1")))
        edge = built["reach"]["limits"]["max_x"]
        side = dict(parts=["head"], limit="max_x", lock=0, to=edge+4)
        # Restart after editing. The new process has only the files left in the scratch folder.
        bent, rebuilt, stretch, replay, restored = batch(
            build("curve.json", "curve.bin"),
            build("eye2.json", "study2.bin"),
            ("correct_creature_rest", dict(boss_spec="exercise.json", model_bin="study.bin",
                                           new_spec="extended.json", side=side)),
            build("extended.json", "extended.bin"),
            ("correct_creature_rest", dict(boss_spec="extended.json", model_bin="extended.bin",
                                           new_spec="undo.json", side=dict(side, to=edge))))
        if bend["surface_stretch"]["worst"]["region"] != "eye":
            raise ValueError("Stretch report points outside the changed region")
        if bend["before"] != change["before"] or bend["changed"] != ["eye"] or not bend["other_faces_unchanged"]:
            raise ValueError("Bend failed to isolate the requested feature")
        for receipt, path, expected in [(built, "study.bin", change["before"]),
                                        (rebuilt, "study2.bin", change["after"]),
                                        (bent, "curve.bin", bend["after"])]:
            digest = hashlib.sha256((folder/path).read_bytes()).hexdigest()
            if digest != receipt["model_sha256"] or digest != expected or receipt["surface_contacts"]["self_pairs"]:
                raise ValueError("Rebuild differs from preview")
        if change["before"] == change["after"] or change["changed"] != ["eye"]:
            raise ValueError("Unexpected regional change")
        if change["joins"]["lost"] or change["joins"]["gained"]:
            raise ValueError("Unexpected overlap in the single-surface fixture")
        if (replay["reach"]["limits"]["max_x"] != edge+4 or stretch["after"] != replay["model_sha256"]
                or restored["after"] != built["model_sha256"] or not restored["paint_unchanged"]):
            raise ValueError("Side edit or exact reversal failed")
    print("Offline geometry and MCP restart verified. Art, renderer and live use untested.")


if __name__ == "__main__":
    main()
