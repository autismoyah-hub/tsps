"""build_lenses.py [--ground]: compile the private review renderer equip_board.py uses, into THIS folder. Offline.

Each is a client example copied and patched by exact string replacement (each replaced string must occur exactly once,
as tools-render-quality/build_renderer.py does), then compiled against the installed client's release libraries.
Nothing in client-build/ is written.

  craft_pose.exe    examples/asset_pose.rs (the standard figure posed exactly as the client poses a player; worn items,
                    our models in a slot) with the actor painter's fixed lens 512 replaced by env CRAFT_FOCAL.
  craft_ground.exe  BUILT ONLY WITH --ground. A meridian_ground.rs copy with env camera, frame, spacing and tile colour
                    (GROUND_W GROUND_H GROUND_FOCAL GROUND_EYE GROUND_TARGET GROUND_SPACING GROUND_HSL GROUND_STEP).
                    On this machine (2026-11-28) Windows Application Control BLOCKED the compiled file ("An Application
                    Control policy has blocked this file", WinError 4551), so equip_board.py uses the already-installed
                    examples/live_ground.exe instead (meridian_ground.rs + LIVE_FOCAL). The policy was not worked around.
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
import json, shutil, subprocess, sys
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
        shutil.copyfile(EX / "asset_pose.rs", src / "asset_pose.rs")
        (src / "support/actor_draw.rs").write_text(patch((EX / "support/actor_draw.rs").read_text(), [
            ("[0.0, 0.0, 1.0], 512.0)", '[0.0, 0.0, 1.0], std::env::var("CRAFT_FOCAL")?.parse::<f32>()?)')]))
        subprocess.run([*cmd, str(src / "asset_pose.rs"), "-o", str(HERE / "craft_pose.exe")], check=True)
        if "--ground" not in sys.argv:
            print("built", _AP.exe('craft_pose.exe', HERE))
            return
        g = patch((EX / "meridian_ground.rs").read_text(), [
            ('if args.len()!=6 {return Err("CACHE OUT.bmp SPEC SPEC SPEC".into());}',
             'if args.len()<4 {return Err("CACHE OUT.bmp SPEC [SPEC..]".into());}\n'
             '    let env=|k:&str|->R<String>{Ok(std::env::var(k).map_err(|_|format!("set {k}"))?)};\n'
             '    let v3=|k:&str|->R<[f32;3]>{let v:Vec<f32>=env(k)?.split(\',\').map(|x|x.trim().parse()).collect::<Result<_,_>>()?;Ok([v[0],v[1],v[2]])};\n'
             '    let (gw,gh):(usize,usize)=(env("GROUND_W")?.parse()?,env("GROUND_H")?.parse()?);\n'
             '    let (ghsl,gstep,gspace):(i32,i32,i32)=(env("GROUND_HSL")?.parse()?,env("GROUND_STEP")?.parse()?,env("GROUND_SPACING")?.parse()?);\n'
             '    let nitems=args.len() as i32-3;'),
            ("let focal=if widest>65. {495.} else {700.};", 'let _=widest; let focal:f32=env("GROUND_FOCAL")?.parse()?;'),
            ("let camera=Camera::look_at([28.,-278.,-340.],[0.,-4.,0.],focal)?;", 'let camera=Camera::look_at(v3("GROUND_EYE")?,v3("GROUND_TARGET")?,focal)?;'),
            ("let mut frame=Frame::new(766,210)?;", "let mut frame=Frame::new(gw,gh)?;"),
            ("for x in -4..=4 {for z in -3..=3 {", "for x in -12..=12 {for z in -8..=8 {"),
            ("let h=18*1024+2*128+38+(x+z+8)%2*2;", "let h=ghsl+(x+z+40)%2*gstep;"),
            ("[(i as i32-1)*128,0,0]", "[(2*i as i32-(nitems-1))*gspace/2,0,0]"),
            ("std::fs::write(&args[2],bmp(766,210,&frame.pixels))?;", "std::fs::write(&args[2],bmp(gw,gh,&frame.pixels))?;"),
        ])
        (src / "craft_ground.rs").write_text(g)
        subprocess.run([*cmd, str(src / "craft_ground.rs"), "-o", str(HERE / "craft_ground.exe")], check=True)
    print("built", _AP.exe('craft_pose.exe', HERE), _AP.exe('craft_ground.exe', HERE))


if __name__ == "__main__":
    main()
