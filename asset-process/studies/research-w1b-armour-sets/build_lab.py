"""build_lab.py: compile w1b_lab.exe (private research renderer) into THIS folder. Offline; nothing in client-build/ is written.

w1b_lab.exe = examples/research_pose.rs (the standard male/female figure assembled, lit once at rest and posed exactly as
the client poses a player; gender=1 for the female figure) with four patches, each an exact single-occurrence string
replacement (as research-jagex-craft/build_lenses.py does):

  1. LIGHT   `m.light(64, 850, [-30, -50, -30])` (the client's player light) -> env W1B_LIGHT="AMB,CON,X,Y,Z"
             (default unchanged). The ground item light is 64+def.ambient, 768+def.contrast, (-50,-10,-50)
             (examples/live_ground.rs, meridian_ground.rs); the chathead light is 64, 768, (-50,-10,-50).
  2. BACKGROUND `raster.clear(0xff302b25)` -> env W1B_BG (hex RGB, default 302b25).
  3. INVENTORY MODEL  `model:inv=ID@SLOT+...` loads the item's ground/inventory model exactly as the client does
             (item_model.rs Models::inventory: count variant, def scale, def recolours/retextures).
  4. LENS    actor_draw.rs fixed focal 512 -> env CRAFT_FOCAL (as craft_pose.exe).
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, shutil, subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CLIENT = HERE.parents[1] / "client/rust-client"
EX = CLIENT / "examples"
RUSTC = _AP.fix("<CARGO_BIN>/rustc.exe")


def patch(text, subs):
    for a, b in subs:
        assert text.count(a) == 1, f"expected exactly one {a!r}"
        text = text.replace(a, b)
    return text


def main():
    libs = sorted((CLIENT / "target/release/build").glob("*/*/out/*.rlib"))
    client = next(p for p in libs if p.name.startswith("libgielinor_client") and
                  json.loads(next((p.parents[1] / "fingerprint").glob("lib-*.json")).read_text())["features"] == '["default"]')
    deps = [arg for folder in sorted({p.parent for p in libs}) for arg in ("-L", "dependency=" + str(folder))]
    cmd = [RUSTC, "+stable-x86_64-pc-windows-gnu", "--edition=2021", "-C", "opt-level=3", "-C", "overflow-checks=yes",
           *deps, "--extern", "gielinor_client=" + str(client)]
    with TemporaryDirectory(dir=HERE) as tmp:
        src = Path(tmp)
        (src / "support").mkdir()
        text = patch((EX / "research_pose.rs").read_text(), [
            ("} else { m.light(64, 850, [-30, -50, -30])? };",
             "} else { let v: Vec<i32> = std::env::var(\"W1B_LIGHT\").unwrap_or(\"64,850,-30,-50,-30\".into())"
             ".split(',').map(|x| x.trim().parse().unwrap()).collect(); m.light(v[0], v[1], [v[2], v[3], v[4]])? };"),
            ("raster.clear(0xff302b25);",
             "raster.clear(0xff000000 | u32::from_str_radix(&std::env::var(\"W1B_BG\").unwrap_or(\"302b25\".into()), 16)?);"),
            ("let m = Model::decode(&std::fs::read(&path).map_err(|e| format!(\"{path}: {e}\"))?)?;",
             "let m = if let Some(id) = path.strip_prefix(\"inv=\") { models.inventory(cache, items, id.parse()?, 1, None)? } "
             "else { Model::decode(&std::fs::read(&path).map_err(|e| format!(\"{path}: {e}\"))?)? };"),
            ("inventory model {} scale {:?}\", d.recolor, d.retexture, d.model, d.scale);",
             "inventory model {} scale {:?}\", d.recolor, d.retexture, d.model, d.scale); "
             "println!(\"  W1BDEF ambient={} contrast={} zoom={} angles={:?} offset={:?}\", d.ambient, d.contrast, d.zoom, d.angles, d.offset);"),
        ])
        (src / "w1b_lab.rs").write_text(text)
        (src / "support/actor_draw.rs").write_text(patch((EX / "support/actor_draw.rs").read_text(), [
            ("[0.0, 0.0, 1.0], 512.0)", '[0.0, 0.0, 1.0], std::env::var("CRAFT_FOCAL").unwrap_or("512".into()).parse::<f32>()?)')]))
        subprocess.run([*cmd, str(src / "w1b_lab.rs"), "-o", str(HERE / "w1b_lab.exe")], check=True)
    print("built", _AP.exe('w1b_lab.exe', HERE))


if __name__ == "__main__":
    main()
