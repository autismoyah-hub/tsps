"""proof_equip.py: the equip_board.py proof for the Meridian Astrolabe Pack (sitting 2026-11-30-f), and a second slot
(head: Neitiznot faceguard vs Torva / Justiciar) to show the tool is not cape-specific. Run with -I."""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TF = HERE.parents[1]
PROOF = TF / "render/research-jagex-craft-proof"
PACK = TF / "builds/hd-original-astrolabe-pack"
s = json.loads((PACK / "set.json").read_text())
SET = "+".join("model:" + Path(p["path"]).as_posix() + "@" + p["slot"] for p in s["pieces"])
jobs = {
    "equip-board-proof.png": ["--slot", "cape", "--ours", "model:" + (PACK / "male-worn-labelled.bin").as_posix() + "@cape",
                              "--refs", "item:7535", "item:22109",
                              "--labels", "OURS Astrolabe Pack", "Diving apparatus 7535", "Ava's assembler 22109",
                              "--set", SET, "--set-label", "Meridian v5",
                              "--ground-ours", str(PACK / "ground.bin"), "--ground-refs", "7535", "10499",
                              "--keep", str(PROOF / "equip-panels"),
                              "--title", "Meridian Astrolabe Pack (cape slot) beside the diving apparatus and Ava's assembler"],
    "equip-board-head-check.png": ["--slot", "head", "--ours", "item:24271", "--refs", "item:26382", "item:22326",
                                   "--labels", "Neitiznot faceguard", "Torva full helm", "Justiciar faceguard",
                                   "--set", "item:26384@body+item:26386@legs", "--set-label", "Torva body+legs",
                                   "--ground-ours", str(PACK / "ground.bin"), "--ground-refs", "24271", "26382",

                                   "--title", "Tool check, head slot (all real; the ground row reuses the pack's ground model)"],
}
for out, args in jobs.items():
    if len(sys.argv) > 1 and sys.argv[1] not in out:
        continue
    r = subprocess.run([sys.executable, "-I", str(HERE / "equip_board.py"), str(PROOF / out), *args], capture_output=True, text=True)
    print(out, r.returncode, r.stdout[-800:], r.stderr[-2500:])
