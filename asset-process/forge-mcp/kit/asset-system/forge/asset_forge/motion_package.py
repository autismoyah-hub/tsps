"""Bind an Archive 22 build to an exact, single-model TSPS sampled stream."""
import base64
import json
from pathlib import Path
import struct
import zlib

from .native_motion import CLIPS, LOOPS, _digest, _fnv
from .object_study import _integer
from .osrs_codec import decode_model
from .fable_craft.anim_kit import validate_skinned_extended_rig


FILES = {"weighted.bin", "base.dat", "sampled.json"} | {
    role + ext for role in CLIPS for ext in (".dat", ".seq")
}


def _check_bundle(rows, model, vertices, clip, loop):
    n = _integer(clip["cycles"], 2, 400)
    meta = clip["sampled"]
    if not 1 <= len(rows) <= 48 or len(rows) != meta["chunks"]:
        raise ValueError("Missing motion chunks")
    durations = rows[0]["frameLengths"]
    if (not 2 <= len(durations) <= 240 or sum(_integer(k, 1, 400) for k in durations) != n
            or [sum(durations[:i]) for i in range(len(durations))] != meta["keys"]):
        raise ValueError("Invalid motion timings")
    data = base64.b64decode("".join(row["data"] for row in rows), validate=True)
    signature = _fnv(data)
    for i, row in enumerate(rows):
        expected = dict(part=i, total=len(rows), id=clip["sequence"], modelId=model,
                        loop=loop, vertexCount=vertices, hash=signature,
                        frameLengths=durations, data=row["data"])
        if (row != expected or type(row["loop"]) is not bool or not 1 <= len(row["data"]) <= 32000
                or any(type(row[k]) is not int for k in ("part","total","id","modelId","vertexCount"))):
            raise ValueError("Inconsistent sampled motion row")
    size = len(durations)*vertices*6
    decoder = zlib.decompressobj()
    raw = decoder.decompress(data, size+1)
    if (not decoder.eof or decoder.unused_data or len(raw) != size
            or _digest(raw) != meta["raw_sha256"]):
        raise ValueError("Sampled motion failed decompression or digest check")
    return raw


def bind_motion(models, kit, model_id, size, creativity, palette):
    if set(kit) != {"motion", "npc_id"} or len(models) != 1:
        raise ValueError("Supply one weighted model, motion.json and npc_id")
    _integer(kit["npc_id"], 50000, 65022)
    _integer(model_id, 1000000, 0x7fffffff)
    path = Path(kit["motion"])
    report = json.loads(path.read_bytes())
    profile = report["profile"]
    if (path.name != "motion.json" or report["schema"] != 1 or report["model_id"] != model_id
            or profile["rev_era"] != "rev239_osrs" or profile["creativity"] != creativity
            or profile["palette_guard"] != palette or size != [profile["size_tiles"]]*2
            or set(report["files"]) != FILES or set(report["clips"]) != set(CLIPS)):
        raise ValueError("Compile profile, model ID, file set or clips do not match")
    blobs = {key:(path.parent/key).read_bytes() for key in FILES}
    if (any(_digest(v) != report["files"][k] for k,v in blobs.items())
            or Path(models[0]).read_bytes() != blobs["weighted.bin"]):
        raise ValueError("Motion build changed after compilation")
    mesh = decode_model(blobs["weighted.bin"])
    rig = validate_skinned_extended_rig(mesh)
    if (not rig["ok"] or not 1 <= rig["verts"] <= 24000
            or rig["packet_bytes"] + len(blobs["sampled.json"]) >= 4*1024*1024):
        raise ValueError("Motion exceeds rig or payload limits")
    base = _integer(report["base_id"], 0, 65535)
    bones = _integer(report["bones"], 1, 48)
    if (blobs["base.dat"][:4] != struct.pack(">BHB", 0, bones, 1)
            or len(blobs["base.dat"]) != 4+78*bones or rig["bone_slots_used"] > bones):
        raise ValueError("Wrong bind skeleton")
    rows = json.loads(blobs["sampled.json"])
    seqs = {}
    for role in CLIPS:
        clip = report["clips"][role]
        seqs[role] = _integer(clip["sequence"], 50000, 65534)
        group = _integer(clip["group"], 0, 32767)
        count = _integer(clip["cycles"], 2, 400)
        loop = role in LOOPS
        header = struct.pack(">BHHHBH", 1, base, 0, count, 0, 6*bones)
        prefix = struct.pack(">BH", 2, count if loop else 1) if loop or role == "death" else b""
        if (not blobs[role+".dat"].startswith(header) or clip["loop"] is not loop
                or len(blobs[role+".dat"]) != len(header)+6*bones*(9+22*(count+loop))
                or blobs[role+".seq"] != prefix+struct.pack(">BIBHHB",13,group<<16,15,0,count,0)):
            raise ValueError("Archive and sampled header disagree")
        _check_bundle([v for v in rows if v["id"] == seqs[role]], model_id, rig["verts"], clip, loop)
    if (len(set(seqs.values())) != 4 or {row["id"] for row in rows} != set(seqs.values())
            or len({clip["group"] for clip in report["clips"].values()}) != 4):
        raise ValueError("Use one distinct ID per sequence and group")
    return [path]+[path.parent/key for key in sorted(FILES-{"weighted.bin"})], seqs, report


def _host_motion(rows, clip):
    """Play every original key. Leave the last one onscreen across despawn."""
    n = _integer(clip["cycles"], 2, 400)
    ticks = (n + 10 + 29) // 30
    hold = min(60, 400-n)
    if n + hold < ticks*30 + 10:
        raise ValueError("Shorten the death sequence to allow a safe final hold within 400 cycles")
    for row in rows:
        if row["id"] == clip["sequence"]:
            if row["loop"] or row["frameLengths"][-1] != 1 or sum(row["frameLengths"]) != n:
                raise ValueError("Death must have an explicit one-cycle final sample")
            row["frameLengths"] = row["frameLengths"][:-1] + [1+hold]
    return dict(authored_cycles=n, terminal_hold_cycles=hold, removal_ticks=ticks,
                server_tick_cycles=30, client_cycles=n+hold)


def _packet_budget(model, rows):
    """Emulate the host's deflated content batches for an otherwise empty registry."""
    def size(datasets):
        raw = json.dumps(dict(gamemodeId="server", datasets=datasets), separators=(",", ":")).encode()
        return len(zlib.compress(raw)) + 8  # opcode, short, compression flag, raw size
    def samples(batch):
        return dict(key="customSampledAnimations", rows=batch)
    models = [size([dict(key="customModels", rows=items)]) for items in ([], [model])]
    prefix, batch, packets = [samples([])], [], []
    for row in rows:
        if size(prefix + [samples(batch+[row])]) > 65535+3:
            if not batch:
                raise ValueError("Sampled row exceeds short packet size")
            packets.append(size(prefix+[samples(batch)]))
            prefix, batch = [], []
        batch.append(row)
    packets.append(size(prefix+[samples(batch)]))
    total = sum(packets) + sum(models)
    if max(models) > 65535 or max(packets) > 65535+3 or total >= 4*1024*1024:
        raise ValueError("Motion packets exceed TSPS budget")
    return dict(sampled_packet_bytes=packets, model_packet_bytes=models,
                total_packet_bytes=total, login_burst_pct=round(100*total/(4*1024*1024), 3),
                scope="Estimated standalone sampled and model content including resets. "
                      "Excludes definitions, other content and transport framing. Check target login.")


def write_plugin(folder, npc_id, report):
    root = folder/"anims"
    for key in FILES-{"weighted.bin"}:
        if _digest((root/key).read_bytes()) != report["files"][key]:
            raise ValueError("Copied animation bytes changed")
    if json.loads((root/"motion.json").read_bytes()) != report:
        raise ValueError("Copied motion report changed")
    name = f"ForgeMotion{npc_id}"
    source = json.loads((folder/"motion-source.json").read_bytes())
    definition = json.dumps(json.dumps(source["rows"][0]))
    model = base64.b64encode((folder/"assets"/source["assets"][0]["file"]).read_bytes()).decode()
    # Parse the bounded verified JSON as data, never interpolate executable input.
    rows = json.loads((root/"sampled.json").read_bytes())
    clip = report["clips"]["death"]
    sequence = _integer(clip["sequence"], 50000, 65534)
    terminal = _host_motion(rows, clip)
    event = f"forge-motion-{npc_id}:collapse-and-remove"
    budget = _packet_budget(dict(id=report["model_id"], data=model), rows)
    payload = json.dumps(rows, separators=(",", ":"), ensure_ascii=True)
    (root/"host-sampled.json").write_text(payload, encoding="ascii")
    data = json.dumps(payload)
    script = f"""'use strict';
module.exports = {{
    name: '{name}',
    dependsOn: ['ItemDefinitionLoader', 'CacheEditorCatalog'],
    description: 'Sampled pose registration for NPC {npc_id}.',
    registerDeferred(api) {{
        api.core.CacheDefinitions.registerCustomDefinitions([JSON.parse({definition})], '{name}');
    }},
    register(api) {{
        const retiring = new WeakSet();
        api.onCustomEvent('{event}', (request) => {{
            const npc = request?.npc;
            if (!npc || !npc.isRegistered() || npc.getId() !== {npc_id} || retiring.has(npc)) return;
            const {{Animation, Task, TaskManager, World}} = api.core;
            retiring.add(npc);
            npc.performAnimation(new Animation({sequence}));
            TaskManager.submit(new (class extends Task {{
                constructor() {{ super({terminal["removal_ticks"]}, null, false); }}
                execute() {{
                    if (npc.isRegistered() && npc.getId() === {npc_id})
                        World.getRemoveNPCQueue().push(npc);
                    retiring.delete(npc);
                    this.stop();
                }}
            }})());
        }});
        api.onServerStartup(() => {{
            const cache = api.core.CacheDefinitions;
            const model = {{id: {_integer(report["model_id"], 1000000, 0x7fffffff)}, data: '{model}'}};
            const old = cache.getCustomModels();
            if (old.some(row => row.id === model.id)) throw new Error('Motion model ID collision');
            if (cache.getCustomDefinitionOwner('npc', {npc_id}) !== '{name}')
                throw new Error('Missing deferred motion definition');
            api.core.encodeContentData('server', [{{key:'customModels',rows:[model]}}]);
            const rows = JSON.parse({data});
            for (const row of rows) {{
                api.core.encodeContentData('server', [{{key:'customSampledAnimations',rows:[row]}}]);
            }}
            cache.registerSampledAnimations(rows, '{name}');
            cache.setCustomModels([...old,model]);
            api.core.NpcDefinition.invalidateCache({npc_id});
        }});
    }}
}};
"""
    filename = name+".plugin.js"
    (folder/filename).write_text(script, encoding="utf-8")
    return dict(plugin=filename, npc_id=npc_id, source_sha256=_digest((root/"motion.json").read_bytes()),
                sampled_json_bytes=len(payload), sampled_file="anims/host-sampled.json",
                sampled_sha256=_digest(payload.encode("ascii")), packets=budget,
                collapse_event=event, terminal=terminal,
                action_triggers="Trigger the opening by sequence. Emit collapse_event with {npc} "
                                "only when the host intends to remove this actor. A direct death "
                                "sequence without removal eventually returns to idle.")
