"""Retrieve native movement clocks without guessing action sequence IDs."""
import json
from pathlib import Path

from . import paths
from .npc_corpus import _codec, _sha
from .research_peers import research_npc_peers


def motion_references(brief, out_dir, size_tiles=3, terms=None, anchors=None, exclude=None):
    if not isinstance(brief,str) or not brief.strip():
        raise ValueError("Describe the character and action")
    words = brief.casefold()
    flying = any(w in words for w in ("fly","glid","hover","wing","fin","aerial"))
    long = any(w in words for w in ("coil","worm","serpent","snake","slither"))
    legged = any(w in words for w in ("spider","crab","insect","beetle","many-leg"))
    bird = any(w in words for w in ("stilt","wader","beak","bird"))
    if not terms and not anchors:
        if bird:
            terms=["terrorbird","vulture","penguin","chompy bird"]
        elif flying:
            terms=["bat","ray","eagle","roc","moth"]
        elif long:
            terms=["wyrm","snake","serpent","leech"]
        elif legged:
            terms=["crab","spider","scarab","scorpion"]
        else:
            terms=["boar","bear","yak","tortoise","hound","wolf"]
    cache = paths.get_rev239_cache_dir()
    if not cache:
        return dict(ok=False,missing=["OSRS_CACHE_239"],next="Configure a read-only revision 239 cache")
    result = research_npc_peers(out_dir,size_tiles,terms,anchors,exclude,limit=8)
    if not result["ok"]:
        return result
    catalog = json.loads(Path(result["report"]).read_bytes())
    reader = _codec()
    c = reader.Cache(cache)
    import zlib
    container = c.raw(2,12)
    if zlib.crc32(container[:reader.container_span(container)]) != c.reference(2)["groups"][12]["crc"]&0xffffffff:
        raise ValueError("Sequence reference mismatch")
    definitions = c.files(2,12)
    candidates, seen, skips = [], set(), []
    for row in catalog["peers"]:
        clips,notes = {},{}
        for role in ("idle","walk"):
            sid = row[role]
            if sid in (-1,65535) or (role=="walk" and sid==row["idle"]):
                continue
            try:
                seq = reader.decode_sequence(definitions[sid])
                weighted = seq["cached_animation"] is not None
                if weighted:
                    a,b = seq["cached_range"]
                    cycles = b-a
                else:
                    cycles = sum(seq["lengths"])
                if not 2<=cycles<=400:
                    raise ValueError("Clock outside capture range")
                clips[role] = [sid,cycles]
                notes[role] = dict(sequence_sha256=_sha(definitions[sid]),
                    type="weighted" if weighted else "classic",
                    holds=None if weighted else seq["lengths"])
            except (ValueError,AssertionError,IndexError,KeyError,TypeError) as e:
                skips.append([row["id"],role,str(e)])
        key = row["exclusion_group"]
        if not clips or key in seen:
            skips.append([row["id"],"No usable clock or linked family"])
            continue
        seen.add(key)
        args=dict(cache_dir=str(cache),npc_id=row["id"],size=row["size"],clips=clips,
                  out_dir=str(Path(out_dir).resolve()/str(row["id"])),stride=2,include_last=True)
        candidates.append(dict(name=row["name"],group=key,notes=notes,
                               call=dict(name="render_native_motion",arguments=args)))
    lens = ("Compare acceleration of the wing root with the delayed tip. Check edge-on disappearance."
            if flying else "Compare the head turn with the following curve. Check the inside fold."
            if long else "Track the visible toe through stance against the moving floor. Inspect the opposite side.")
    data = dict(brief=brief,candidates=candidates,skipped=skips,observation=lens,
                limits="Candidates only. Verify role and quality visually. Supply action IDs from your own host records.")
    path = Path(out_dir)/"clocks.json"
    path.write_text(json.dumps(data,indent=2),encoding="utf8")
    return dict(ok=bool(candidates),report=str(path),observation=lens,
                peers=[r["name"] for r in candidates],next=candidates[0]["call"] if candidates else "Try explicit NPC anchors")
