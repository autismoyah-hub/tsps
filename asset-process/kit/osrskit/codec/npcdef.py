"""NPC definitions as records, for capturing a figure assembled outside the cache (job J2b, for J4).

`decode(data)` reads one NPC definition (archive 2, group 9, file ID) the way the revision-239 client's
`npc::Definition::decode_local` does (rust-client/src/npc.rs; every
opcode it accepts is read with the same widths), and returns the fields that decide how the NPC is drawn,
plus the list of opcodes seen. `encode(record)` writes a record back as definition bytes. `load(path)`
reads a figure from files: a JSON record (below) or raw definition bytes (`.dat`).

A record (JSON) holds only what draws the NPC in the world:

    {"name": "Guard", "size": 1,
     "models": [{"file": "parts/235.bin"}, {"cache": 246}, 1234, ...],   # ORDERED; a file, a cache id, or an id
     "recolor": [[from, to], ...],          # ORDERED: the client applies the pairs one after another
     "retexture": [[from, to], ...],
     "scale": [128, 128],                   # xz, y (opcodes 97, 98)
     "ambient": 0, "contrast": 0,           # STORED units: signed bytes as in the cache (the client uses
                                            #   ambient + 64 and contrast * 5 + 850); never pre-multiplied
     "animations": {"idle": 808, "walk": 819, "turn_left": -1, ...},   # names in ANIMATION_SLOTS
     "head_models": [...], "priority": 0, "low_priority": false, "rotation": true, "z_buffer": true,
     "turn_speed": 32, "footprint": -1, "overlay_height": -1, "hide_overlap": false, "overlap": 39188,
     "restart_idle": false}

Labels and face priorities are not record fields: they are inside the model files and travel with them
unchanged. Fields a record does not carry (menu options, combat, stats, params, sounds, head icons,
category, description) do not affect the picture and are not written. Transforms (opcodes 106/118) are
refused: such an NPC is drawn as another id. `encode` always decodes its own output and refuses a record it
cannot write exactly.
"""
from __future__ import annotations

import json
from pathlib import Path

# client animations[i] <- slot name; opcodes: 13 -> 0, 15 -> 1, 16 -> 2, 14 -> 3, 17 -> 3..6, 114 -> 7,
# 115 -> 7..10, 116 -> 11, 117 -> 11..14
ANIMATION_SLOTS = ('idle', 'turn_left', 'turn_right', 'walk', 'walk_back', 'walk_left', 'walk_right',
                   'run', 'run_back', 'run_left', 'run_right', 'crawl', 'crawl_back', 'crawl_left', 'crawl_right')
# The sequences that turn the figure (named "turn sequences" in round 4's adjudication c8): idle turns (15, 16)
# and the walk's turn-around and quarter turns (17).
TURN_SLOTS = ('turn_left', 'turn_right', 'walk_back', 'walk_left', 'walk_right')

DEFAULTS = dict(name='null', size=1, models=[], head_models=[], animations=[-1] * 15, recolor=[], retexture=[],
                scale=[128, 128], ambient=0, contrast=0, turn_speed=32, rotation=True, priority=0,
                low_priority=False, z_buffer=True, footprint=-1, overlay_height=-1, hide_overlap=False,
                overlap=39188, restart_idle=False, minimap=True, interactable=True, follower=False)
RENDER_FIELDS = tuple(DEFAULTS)
NOT_WRITTEN = (3, 18, 30, 31, 32, 33, 34, 74, 75, 76, 77, 78, 79, 95, 102, 148, 149, 150, 151, 152, 249, 251,
               252, 253, 129, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216)


class Reader:
    def __init__(self, data: bytes):
        self.d, self.p = bytes(data), 0

    def take(self, n):
        if self.p + n > len(self.d):
            raise ValueError('definition truncated')
        b = self.d[self.p:self.p + n]
        self.p += n
        return b

    def u8(self): return self.take(1)[0]
    def u16(self): return int.from_bytes(self.take(2), 'big')
    def u24(self): return int.from_bytes(self.take(3), 'big')
    def u32(self): return int.from_bytes(self.take(4), 'big')
    def peek(self):
        if self.p >= len(self.d):
            raise ValueError('definition truncated')
        return self.d[self.p]

    def string(self):
        try:
            n = self.d.index(0, self.p) - self.p
        except ValueError:
            raise ValueError('definition truncated') from None
        s = self.take(n).decode('cp1252', 'replace')
        self.p += 1
        return s

    def large_smart(self): return (self.u32() & 0x7fffffff) if self.peek() & 128 else self.u16()
    def unsigned_smart(self): return self.u8() if self.peek() < 128 else self.u16() - 32768


def decode(data: bytes) -> dict:
    """The client's decode_local, keeping the drawing fields. Returns a record plus `opcodes` (in order)."""
    d = json.loads(json.dumps(DEFAULTS))
    d['transforms'] = None
    ops = []
    r = Reader(data)
    while True:
        op = r.u8()
        if op == 0:
            break
        ops.append(op)
        if op == 2: d['name'] = r.string()
        elif op == 3: r.string()
        elif op == 12: d['size'] = r.u8()
        elif op == 13: d['animations'][0] = r.u16()
        elif op == 14: d['animations'][3] = r.u16()
        elif op == 15: d['animations'][1] = r.u16()
        elif op == 16: d['animations'][2] = r.u16()
        elif op == 17:
            for i in range(3, 7): d['animations'][i] = r.u16()
        elif op == 18: r.u16()
        elif 30 <= op <= 34: r.string()
        elif op in (40, 41):
            d['recolor' if op == 40 else 'retexture'] = [[r.u16(), r.u16()] for _ in range(r.u8())]
        elif op in (1, 60):
            d['models' if op == 1 else 'head_models'] = [r.u16() for _ in range(r.u8())]
        elif op in (61, 62):
            d['models' if op == 61 else 'head_models'] = [r.u32() for _ in range(r.u8())]
        elif 74 <= op <= 79: r.u16()
        elif op == 93: d['minimap'] = False
        elif op == 95: d['level'] = r.u16()
        elif op in (97, 98): d['scale'][op - 97] = r.u16()
        elif op == 99: d['priority'] = 1
        elif op == 100: d['ambient'] = r.u8() - 256 * (r.d[r.p - 1] >= 128)
        elif op == 101: d['contrast'] = r.u8() - 256 * (r.d[r.p - 1] >= 128)
        elif op == 102:
            mask = r.u8()
            for i in range(mask.bit_length()):
                if mask & (1 << i):
                    r.large_smart(); r.unsigned_smart()
        elif op == 103: d['turn_speed'] = r.u16()
        elif op in (106, 118):
            varbit, varp = r.u16(), r.u16()
            fallback = r.u16() if op == 118 else None
            ids = [r.u16() for _ in range(r.u8() + 1)]
            d['transforms'] = dict(varbit=varbit, varp=varp, ids=ids, fallback=fallback)
        elif op == 107: d['interactable'] = False
        elif op == 109: d['rotation'] = False
        elif op == 111: d['priority'] = 2
        elif op == 114: d['animations'][7] = r.u16()
        elif op == 115:
            for i in range(7, 11): d['animations'][i] = r.u16()
        elif op == 116: d['animations'][11] = r.u16()
        elif op == 117:
            for i in range(11, 15): d['animations'][i] = r.u16()
        elif op == 122: d['follower'] = True
        elif op == 123: d['low_priority'] = True
        elif op == 124: d['overlay_height'] = r.u16()
        elif op == 126: d['footprint'] = r.u16()
        elif op == 130: d['restart_idle'] = True
        elif op == 145: d['hide_overlap'] = True
        elif op == 146: d['overlap'] = r.u16()
        elif op == 147: d['z_buffer'] = False
        elif op == 148: r.take(4)
        elif op in (149, 151): r.u8()
        elif op == 150: r.take(6)
        elif op == 152:
            r.take(6)
            r.take(2 * r.u8())
        elif op == 249:
            for _ in range(r.u8()):
                kind = r.u8(); r.u24()
                if kind == 1: r.string()
                else: r.take(8 if kind == 2 else 4)
        elif op == 251: r.take(2); r.string()
        elif op in (252, 253): r.take(13 if op == 252 else 15); r.string()
        elif op in (129, 210): pass
        elif op in (200, 201, 202, 205, 206, 207, 208, 209, 212): r.u8()
        elif op in (204, 211, 213, 214, 215, 216): r.u16()
        elif op == 203:
            for _ in range(r.u8() + 1): r.take(5)
        else:
            raise ValueError(f'unknown NPC opcode {op}')
    if r.p != len(r.d):
        raise ValueError('NPC trailing bytes')
    d['opcodes'] = ops
    return d


def drawing_fields(d: dict) -> dict:
    """The fields that decide the picture (what the parity comparison of two definitions uses)."""
    return {k: d[k] for k in RENDER_FIELDS} | {'transforms': d.get('transforms')}


# ---------------------------------------------------------------- records

def _u16(v, what):
    if not isinstance(v, int) or not 0 <= v <= 65535:
        raise ValueError(f'{what} must be an integer 0..65535, got {v!r}')
    return v


def _signed_byte(v, what):
    if not isinstance(v, int) or not -128 <= v <= 127:
        raise ValueError(f'{what} is a stored signed byte (-128..127), got {v!r}; the client multiplies contrast by 5 '
                         'itself, so pass the value as stored in the definition')
    return v


def normalise(rec: dict) -> dict:
    """A record with every drawing field filled and checked; model entries reduced to ids (files must have been
    assigned ids by the caller, see rig.FigureCache)."""
    known = set(RENDER_FIELDS) | {'level', 'note', 'source', 'transforms', 'opcodes'}
    extra = set(rec) - known
    if extra:
        raise ValueError(f'figure record has fields it cannot write: {sorted(extra)}')
    if rec.get('transforms'):
        raise ValueError('figure record has transforms (opcode 106/118): the client would draw another id')
    out = json.loads(json.dumps(DEFAULTS))
    for k in RENDER_FIELDS:
        if k in rec:
            out[k] = json.loads(json.dumps(rec[k]))
    anim = out['animations']
    if isinstance(anim, dict):
        bad = set(anim) - set(ANIMATION_SLOTS)
        if bad:
            raise ValueError(f'unknown animation slots {sorted(bad)}; use {ANIMATION_SLOTS}')
        out['animations'] = [anim.get(s, -1) for s in ANIMATION_SLOTS]
    if len(out['animations']) != 15:
        raise ValueError('animations: 15 values or a dict of slot names')
    for i, v in enumerate(out['animations']):
        if v != -1:
            _u16(v, f'animation {ANIMATION_SLOTS[i]}')
    if not isinstance(out['size'], int) or not 1 <= out['size'] <= 255:
        raise ValueError(f"size must be 1..255, got {out['size']!r}")
    for k in ('recolor', 'retexture'):
        if len(out[k]) > 255:
            raise ValueError(f'{k}: at most 255 pairs')
        out[k] = [[_u16(a, k), _u16(b, k)] for a, b in out[k]]
    for k in ('models', 'head_models'):
        if len(out[k]) > 255:
            raise ValueError(f'{k}: at most 255 entries')
        for m in out[k]:
            if not isinstance(m, int) or not 0 <= m < 2 ** 32:
                raise ValueError(f'{k} entries must be model ids once files are assigned, got {m!r}')
    if not out['models']:
        raise ValueError('figure has no models')
    out['scale'] = [_u16(out['scale'][0], 'scale xz'), _u16(out['scale'][1], 'scale y')]
    _signed_byte(out['ambient'], 'ambient')
    _signed_byte(out['contrast'], 'contrast')
    if out['priority'] not in (0, 1, 2):
        raise ValueError('priority is 0, 1 (opcode 99) or 2 (opcode 111)')
    for k in ('turn_speed', 'overlap'):
        _u16(out[k], k)
    for k in ('footprint', 'overlay_height'):
        if out[k] != -1:
            _u16(out[k], k)
    return out


def encode(rec: dict) -> bytes:
    """Definition bytes for a normalised record, in ascending opcode order; checked by decoding them again."""
    rec = normalise(rec)
    b = bytearray()
    u16 = lambda v: b.extend((v & 0xffff).to_bytes(2, 'big'))
    a = rec['animations']
    b += bytes([61, len(rec['models'])])
    for m in rec['models']:
        b += m.to_bytes(4, 'big')
    if rec['name'] != 'null':
        b.append(2); b += rec['name'].encode('cp1252') + b'\0'
    if rec['size'] != 1:
        b += bytes([12, rec['size']])
    if a[0] != -1:
        b.append(13); u16(a[0])
    if a[1] != -1:
        b.append(15); u16(a[1])
    if a[2] != -1:
        b.append(16); u16(a[2])
    if any(v != -1 for v in a[4:7]):
        b.append(17)
        for v in a[3:7]: u16(v)
    elif a[3] != -1:
        b.append(14); u16(a[3])
    for op, key in ((40, 'recolor'), (41, 'retexture')):
        if rec[key]:
            b += bytes([op, len(rec[key])])
            for x, y in rec[key]: u16(x); u16(y)
    if rec['head_models']:
        b += bytes([62, len(rec['head_models'])])
        for m in rec['head_models']:
            b += m.to_bytes(4, 'big')
    if not rec['minimap']: b.append(93)
    for i, op in ((0, 97), (1, 98)):
        if rec['scale'][i] != 128:
            b.append(op); u16(rec['scale'][i])
    if rec['priority'] == 1: b.append(99)
    if rec['ambient']: b += bytes([100, rec['ambient'] & 255])
    if rec['contrast']: b += bytes([101, rec['contrast'] & 255])
    if rec['turn_speed'] != 32: b.append(103); u16(rec['turn_speed'])
    if not rec['interactable']: b.append(107)
    if not rec['rotation']: b.append(109)
    if rec['priority'] == 2: b.append(111)
    if any(v != -1 for v in a[8:11]):
        b.append(115)
        for v in a[7:11]: u16(v)
    elif a[7] != -1:
        b.append(114); u16(a[7])
    if any(v != -1 for v in a[12:15]):
        b.append(117)
        for v in a[11:15]: u16(v)
    elif a[11] != -1:
        b.append(116); u16(a[11])
    if rec['follower']: b.append(122)
    if rec['low_priority']: b.append(123)
    if rec['overlay_height'] != -1: b.append(124); u16(rec['overlay_height'])
    if rec['footprint'] != -1: b.append(126); u16(rec['footprint'])
    if rec['restart_idle']: b.append(130)
    if rec['hide_overlap']: b.append(145)
    if rec['overlap'] != 39188: b.append(146); u16(rec['overlap'])
    if not rec['z_buffer']: b.append(147)
    b.append(0)
    out = bytes(b)
    back = drawing_fields(decode(out))
    want = drawing_fields(rec | {'transforms': None})
    if back != want:
        diff = {k: (want[k], back[k]) for k in want if want[k] != back[k]}
        raise ValueError(f'record cannot be written exactly: {diff}')
    return out


def record_from_definition(data: bytes) -> dict:
    """The drawing record of a cache definition (what J4's writer must reproduce); refuses transforms."""
    d = decode(data)
    if d['transforms']:
        raise ValueError('definition has transforms (106/118)')
    return {k: d[k] for k in RENDER_FIELDS}


def load(path: Path) -> tuple[dict, dict[int, Path]]:
    """A figure from files. JSON record: model entries may be {"file": path} (relative to the JSON), {"cache": id}
    or a bare id. Raw `.dat`: definition bytes, models by cache id. Returns (record, {position: model file})."""
    path = Path(path)
    if path.suffix.lower() == '.json':
        rec = json.loads(path.read_text(encoding='utf-8'))
    else:
        rec = record_from_definition(path.read_bytes())
    files, models = {}, []
    for i, m in enumerate(rec.get('models', [])):
        if isinstance(m, dict) and 'file' in m:
            f = Path(m['file'])
            files[i] = f if f.is_absolute() else path.parent / f
            models.append(None)
        elif isinstance(m, dict) and 'cache' in m:
            models.append(int(m['cache']))
        else:
            models.append(m)
    rec['models'] = models
    return rec, files
