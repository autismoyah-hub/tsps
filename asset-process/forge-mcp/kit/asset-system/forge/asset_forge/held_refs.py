"""Local reference collection for fictional magical hand props. No cache content travels in the kit."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image, ImageDraw

from . import paths
from .held_study import _sha


def _directions(brief):
    if not isinstance(brief,str) or not brief.strip() or len(brief)>1500:
        raise ValueError("Enter a short brief")
    b=brief.casefold()
    choices=[
        (r"troph|award|prize|winn|victor|ceremony","dragon trophy|rune trophy|banner|crozier",
         "Check if the outline communicates the event without colour. Preserve its strongest cue in the profile and the slot."),
        (r"light|lamp|candle|lantern|torch","lantern|torch|candle|light",
         "Trace the housing and the bright interior separately. Check the warm highlight on both bright and dark floors."),
        (r"flower|festival|plant|vine|bloom|wood|tree|moss|botan|garden","flower|bryophyta|druidic|dramen|redwood",
         "Bend the support into the head. Move leaves beyond hand travel. Test a turned bloom with the stem visible behind it."),
        (r"bird|flying|paper|fan|wing|mail|scroll","fan|scroll|armadyl crozier|sanguinesti",
         "Fold across two planes and expose a central mark on both sides. Test a single broad wing against separated tips."),
        (r"charm|apprentice|simple|beginner|starter","beginner wand|apprentice wand|staff of water|dramen",
         "Keep one readable colour island. Try a crooked shelter, a plain end volume and a hanging mark. Inspect at one pixel per game pixel."),
        (r"music|harp|star|celestial|moon|clock|shell|coil","pharaoh|lunar staff|nightmare staff|warped sceptre|twinflame",
         "Compare a turned arc with an inset solid centre. Test whether an open contour needs a second identity cue from the side.")]
    for pattern,match,advice in choices:
        if re.search(pattern,b):
            return match,advice
    return "staff|wand|crozier|sceptre","Compare one solid volume, a deliberately open arc and staggered planes. Reserve the opposite profile."


def _select(candidates, pose_id, pattern, reference_ids=None):
    if reference_ids is None:
        reference_ids = []
    if (not isinstance(reference_ids, list) or len(reference_ids) > 7
            or any(type(key) is not int or key < 0 for key in reference_ids)
            or len(set(reference_ids)) != len(reference_ids)):
        raise ValueError("Provide up to seven unique nonnegative integer reference IDs")
    if pose_id not in candidates:
        raise ValueError("The configured cache lacks the requested stance reference")
    selected = [candidates[pose_id]]
    seen = {selected[0]["model"]}
    for key in reference_ids:
        if key not in candidates:
            raise ValueError(f"Reference {key} is unavailable as a fitted held item in this cache")
        if key != pose_id:
            selected.append(candidates[key])
            seen.add(candidates[key]["model"])
    # Respect explicitly requested looks even when their ground meshes are shared.
    for term in pattern.split("|") + ["twinflame", "staff of air", "ancient staff", "staff of bob", "candy cane"]:
        if len(selected) >= 8:
            break
        for item in candidates.values():
            if term in (item["name"] or "").casefold() and item["model"] not in seen:
                selected.append(item)
                seen.add(item["model"])
                break
    return selected


def _probe_tracking(cache, handles, sequence):
    from .motion_labs import select
    entries = ["model:"+handles[name]+"@weapon" for name in ("male_fit","female_fit")]
    return select(cache, entries, sequence)[1]


def references(brief,out_dir,stance="shadow",rev_era="rev239_osrs",reference_ids=None,probe_tracking=False):
    if type(probe_tracking) is not bool:
        raise ValueError("probe_tracking must be boolean")
    from .fable_craft.weapon_kit import REAL_WEAPON_SPECS
    if rev_era!="rev239_osrs" or stance not in ("shadow","sangstaff","nmstaff"):
        raise ValueError("This route needs rev239 and a supported magical staff pose")
    pattern,lesson=_directions(brief)
    cache=paths.get_rev239_cache_dir()
    exe=paths.get_research_items_exe()
    if not exe or not cache:
        raise FileNotFoundError("Configure OSRS_CACHE_239 and OSRS_RESEARCH_ITEMS_EXE")
    reader=Path(__file__).resolve().parents[2]/"tools/osrscache.py"
    module=importlib.util.spec_from_file_location("local_held_reader",reader)
    reader_module=importlib.util.module_from_spec(module)
    module.loader.exec_module(reader_module)
    output=Path(out_dir).resolve()
    output.mkdir(parents=True,exist_ok=False)
    pose=REAL_WEAPON_SPECS[stance]
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        table=Path(tmp)/"defs.jsonl"
        subprocess.run([exe,cache,"defs",table],capture_output=True,check=True,timeout=240)
        with table.open(encoding="utf8") as f:
            candidates={d["id"]:d for d in map(json.loads,f)
                        if d["wear_positions"][0]==3 and min(m[0] for m in d["wear_models"])>=0}
        selected = _select(candidates, pose["item"], pattern, reference_ids)
        peer = selected[0]
        icons=Path(tmp)/"icons.bmp"
        subprocess.run([exe,cache,"icons",icons,"bg=3e3529",*["item:"+str(d["id"]) for d in selected]],
                       capture_output=True,check=True,timeout=180)
        with Image.open(icons) as im:
            if im.size!=(36*len(selected),32):
                raise ValueError("Unexpected icon size")
            board=Image.new("RGB",(190*4,196*2),"#3e3529")
            draw=ImageDraw.Draw(board)
            for i,row in enumerate(selected):
                cell=im.crop((36*i,0,36*i+36,32))
                x,y=(i%4)*190,(i//4)*196
                board.paste(cell,(x+76,y+2))
                board.paste(cell.resize((144,128),Image.Resampling.NEAREST),(x+23,y+34))
                draw.text((x+7,y+164),str(row["id"])+" "+(row["name"] or "Unnamed")[:21],fill="white")
            board.save(output/"reference.png")
    handles={}
    for key,models in zip(("male_fit","female_fit"),peer["wear_models"]):
        raw=reader_module.unpack(reader_module.group(7,models[0],cache=Path(cache)))
        file=output/(key+".bin")
        file.write_bytes(raw)
        handles[key]=str(file)
    summary=dict(brief=brief,stance=stance,fit_source_id=peer["id"],requested_reference_ids=reference_ids or [],
                 selection_scope="Pose source first, then requested looks and name suggestions. Verify same-job relevance and family overlap separately.",rev_era=rev_era,advice=lesson,reference_sheet=str(output/"reference.png"),
                 peers=[{k:d[k] for k in ("id","name","model","wear_models","zoom","angles","ambient","contrast")} for d in selected],
                 **handles,fit_sha256s=[_sha(Path(p)) for p in handles.values()],
                 next="Inspect the actual pixels and render the stance peer with render_w1b_studio. Create a separate original concept PNG. Use the fit files only for placement.")
    if probe_tracking:
        summary["tracking"] = _probe_tracking(cache,handles,pose["seqs"][0])
    (output/"references.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
    return summary
