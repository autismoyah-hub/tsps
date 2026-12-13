"""Stage one verified Forge motion in a new copy of the configured 239 cache."""
from pathlib import Path
import copy
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import zlib

from .motion_package import bind_motion
from .native_motion import CLIPS, _digest
from .npc_corpus import _codec
from .object_study import _integer
from .paths import get_rev239_cache_dir


def _packer():
    path = Path(__file__).resolve().parents[2]/"builds/research-effects2/fxpack.py"
    if not path.is_file():
        raise FileNotFoundError("Install the bundled research-effects2 writer")
    spec = importlib.util.spec_from_file_location("_forge_motion_writer",path)
    module = importlib.util.module_from_spec(spec)
    saved = sys.path[:]
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = saved
    return module


def stage_motion(motion, out_dir, npc_id, model_id, first_sequence, revision, ambient=0, contrast=0):
    return _stage_motion(motion,out_dir,npc_id,model_id,first_sequence,revision,ambient,contrast)


def _stage_motion(motion,out_dir,npc_id,model_id,first_sequence,revision,ambient,contrast,markers=()):
    if revision != 239:
        raise ValueError("Motion staging requires revision 239")
    root = get_rev239_cache_dir()
    if not root:
        raise ValueError("Configure OSRS_CACHE_239 with a read-only revision 239 cache")
    root = root.resolve(strict=True)
    dest = Path(out_dir).resolve()
    if dest.exists() or dest.is_relative_to(root):
        raise ValueError("Use a new directory outside the source cache")
    npc_id = _integer(npc_id,1,65534)
    model_id = _integer(model_id,1,65534)
    first_sequence = _integer(first_sequence,1,65531)
    ambient,contrast = (_integer(x,-128,127) for x in (ambient,contrast))
    path = Path(motion).resolve(strict=True)
    meta = json.loads(path.read_bytes())
    folder = path.parent
    profile = meta["profile"]
    size = profile["size_tiles"]
    bind_motion([folder/"weighted.bin"],dict(motion=str(path),npc_id=50000),meta["model_id"],
                [size]*2,profile["creativity"],profile["palette_guard"])
    codec = _codec()
    source = codec.Cache(root)
    index = _digest(source.raw(255,2))
    expected = os.environ.get("OSRS_CACHE_239_INDEX_SHA256")
    if expected and index != expected:
        raise ValueError("Configuration index differs from the pinned cache")
    packer = _packer()
    definitions = dict(name="Performer",models=[model_id],size=size,scale=[128,128],
                       ambient=ambient,contrast=contrast,zbuffer=True,stand=first_sequence,walk=first_sequence+1)
    changes = {(7,model_id):{0:(folder/"weighted.bin").read_bytes()},
               (1,meta["base_id"]):{0:(folder/"base.dat").read_bytes()},
               (2,9):{npc_id:packer.encode_npc(definitions)},(2,12):{}}
    for offset,blob in enumerate(markers,1):
        ident=_integer(model_id+offset,1,65534)
        actor=_integer(npc_id+offset,1,65534)
        changes[7,ident]={0:blob}
        changes[2,9][actor]=packer.encode_npc(dict(definitions,models=[ident]))
    clips = {}
    for i,role in enumerate(CLIPS):
        info = meta["clips"][role]
        changes[22,info["group"]] = {0:(folder/(role+".dat")).read_bytes()}
        changes[2,12][first_sequence+i] = (folder/(role+".seq")).read_bytes()
        clips[role] = [first_sequence+i,info["cycles"]]
    tables,trailers = {},{}
    for ar,group in changes:
        if ar not in tables:
            table = tables[ar] = copy.deepcopy(source.reference(ar))
            raw = source.raw(255,ar)
            trailers[ar] = raw[codec.container_span(raw):]
            if table["flags"]&11 or codec.build_reference(table)!=codec.unpack(raw):
                raise ValueError(f"Unsupported reference table for archive {ar}")
        groups = tables[ar]["groups"]
        if ar!=2:
            if group in groups:
                raise ValueError(f"Archive {ar} group {group} is occupied")
            continue
        raw = source.raw(2,group)
        if zlib.crc32(raw[:codec.container_span(raw)]) != groups[group]["crc"]&0xffffffff:
            raise ValueError(f"Configuration {group} CRC mismatch")
        if set(changes[ar,group]) & set(groups[group]["files"]):
            raise ValueError(f"Choose unused definition IDs in configuration group {group}")
    files = [p for p in root.glob("main_file_cache.*") if p.is_file() and not p.is_symlink()]
    dest.parent.mkdir(exist_ok=True,parents=True)
    if sum(f.stat().st_size for f in files)+32*1024**2>shutil.disk_usage(dest.parent).free:
        raise ValueError("Insufficient space for the private cache copy")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        working = Path(tmp)/"stage"
        working.mkdir()
        for p in files:
            shutil.copyfile(p,working/p.name)
        for (ar,group),entries in changes.items():
            data = dict(source.files(ar,group)) if ar==2 else {}
            data.update(entries)
            packer.store(working,ar,group,data,tables[ar])
        for ar,table in tables.items():
            table["version"]+=1
            packer.write_group(working,255,ar,codec.pack_container(codec.build_reference(table))+trailers[ar])
        staged = codec.Cache(working)
        hashes = {}
        for (ar,group),entries in changes.items():
            raw = staged.raw(ar,group)
            if zlib.crc32(raw[:codec.container_span(raw)])!=staged.reference(ar)["groups"][group]["crc"]&0xffffffff:
                raise ValueError("Private copy has a CRC mismatch")
            readback = staged.files(ar,group)
            for ident,blob in entries.items():
                if readback[ident]!=blob:
                    raise ValueError("Staged data differs from the supplied bytes")
                hashes[f"{ar}/{group}/{ident}"]=_digest(blob)
        args = dict(cache_dir=str(dest),npc_id=npc_id,size=size,clips=clips,
                    out_dir=str(dest.with_name(dest.name+"-view")),stride=2,include_last=True)
        result = dict(ok=True,revision=239,configuration_sha256=index,pinned=bool(expected),
                      files=hashes,next=dict(name="render_native_motion",arguments=args))
        (working/"motion-stage.json").write_text(json.dumps(result,indent=2),encoding="utf8")
        working.rename(dest)
    return result
