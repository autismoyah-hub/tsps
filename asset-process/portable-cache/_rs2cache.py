"""_rs2cache.py - a tiny, dependency-free (Python 3.8+ standard library only) reader/writer for Jagex OSRS
revision-239 style "dat2 + idx" caches, plus exact codecs for the definition types this asset pack ships.

It is bundled next to pack_into_cache.py so the pack is self-contained. Everything here is a port of (or the
inverse of) the decoders of a rev-239 client:

  containers        type 0 (stored), 1 (bzip2), 2 (gzip); 4-byte version trailer after each stored group
  reference tables  archive 255, protocol 5/6/7, flags 1 (names), 4 (sizes), 8 (uncompressed crc); 2 (whirlpool)
                    is read but never written
  sectors           520 bytes; 8-byte header for group ids <= 65535, 10-byte header above
  configs (archive 2)  group 1 underlay, 4 overlay, 6 object (loc), 9 npc, 10 item (obj), 12 sequence, 13 spotanim
  archive 0         classic animation frames: group = frame group, file = frame; first 2 bytes = frame base id
  archive 1         frame bases (skeletons): group = base id, file 0
  archive 5         rev-239 map squares: group = (rx << 8) | ry, file 0 terrain, file 1 locations (unencrypted)
  archive 7         models: group = model id, file 0
  archive 8         sprites (named groups)
  archive 22        skeletal (Maya-weighted) animations: group = a22 id, file 0; byte 0 version, bytes 1-2 = the
                    archive-1 base (skeleton) it drives. A sequence names one with opcode 13 (a22 group << 16 | file).

Every config codec keeps the opcodes in stored order, so encode(decode(b)) == b byte for byte (asserted).
"""
import bz2, gzip, io, json, os, shutil, struct, zlib
from pathlib import Path

# ============================================================================================ containers / files
def unpack_container(raw):
    kind = raw[0]
    n = int.from_bytes(raw[1:5], 'big')
    if kind == 0:
        return raw[5:5 + n]
    payload = raw[9:9 + n]
    if kind == 1:
        return bz2.decompress(b'BZh1' + payload)
    if kind == 2:
        return zlib.decompress(payload, 31)
    raise ValueError(f'unknown container type {kind} (encrypted or unsupported)')


def container_span(raw):
    n = int.from_bytes(raw[1:5], 'big')
    return 5 + n + (0 if raw[0] == 0 else 4)


def pack_container(data, kind=2):
    if kind == 0:
        return bytes([0]) + len(data).to_bytes(4, 'big') + data
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode='wb', mtime=0) as g:
        g.write(data)
    z = buf.getvalue()
    return bytes([2]) + len(z).to_bytes(4, 'big') + len(data).to_bytes(4, 'big') + z


def split_files(data, count):
    if count == 1:
        return [data]
    chunks = data[-1]
    pos = len(data) - 1 - chunks * count * 4
    sizes = [[0] * count for _ in range(chunks)]
    for c in range(chunks):
        size = 0
        for f in range(count):
            size += int.from_bytes(data[pos:pos + 4], 'big', signed=True)
            pos += 4
            sizes[c][f] = size
    out = [bytearray() for _ in range(count)]
    pos = 0
    for c in range(chunks):
        for f in range(count):
            out[f] += data[pos:pos + sizes[c][f]]
            pos += sizes[c][f]
    return [bytes(o) for o in out]


def join_files(files):
    if len(files) == 1:
        return files[0]
    out = bytearray()
    for f in files:
        out += f
    prev = 0
    for f in files:
        out += (len(f) - prev).to_bytes(4, 'big', signed=True)
        prev = len(f)
    out.append(1)
    return bytes(out)


def name_hash(name):
    """Jagex group/file name hash (Java String.hashCode of the lower-cased name), as an unsigned 32-bit value."""
    h = 0
    for ch in name.lower():
        h = (h * 31 + ord(ch)) & 0xffffffff
    return h


# ============================================================================================ byte reader / writer
class Rd:
    def __init__(self, d):
        self.d, self.p = d, 0
    def u8(self):
        v = self.d[self.p]; self.p += 1; return v
    def u16(self):
        v = int.from_bytes(self.d[self.p:self.p + 2], 'big'); self.p += 2; return v
    def u24(self):
        v = int.from_bytes(self.d[self.p:self.p + 3], 'big'); self.p += 3; return v
    def u32(self):
        v = int.from_bytes(self.d[self.p:self.p + 4], 'big'); self.p += 4; return v
    def u64(self):
        v = int.from_bytes(self.d[self.p:self.p + 8], 'big'); self.p += 8; return v
    def take(self, n):
        v = self.d[self.p:self.p + n]; self.p += n; return v
    def string(self):
        e = self.d.index(0, self.p); v = self.d[self.p:e]; self.p = e + 1
        return v.decode('cp1252')
    def bigsmart(self):
        if self.d[self.p] & 128: return self.u32() & 0x7fffffff
        return self.u16()
    def left(self):
        return len(self.d) - self.p


class Wr:
    def __init__(self):
        self.b = bytearray()
    def u8(self, v): self.b.append(v & 255)
    def u16(self, v): self.b += (v & 0xffff).to_bytes(2, 'big')
    def u24(self, v): self.b += (v & 0xffffff).to_bytes(3, 'big')
    def u32(self, v): self.b += (v & 0xffffffff).to_bytes(4, 'big')
    def u64(self, v): self.b += (v & 0xffffffffffffffff).to_bytes(8, 'big')
    def raw(self, v): self.b += v
    def string(self, s): self.b += s.encode('cp1252') + b'\0'
    def bigsmart(self, v):
        if v >= 32768: self.u32(v | 0x80000000)
        else: self.u16(v)
    def bytes(self): return bytes(self.b)


# ============================================================================================ reference tables
def parse_reference(d):
    r = Rd(d)
    protocol = r.u8()
    version = r.u32() if protocol >= 6 else 0
    flags = r.u8()
    big = r.bigsmart if protocol >= 7 else r.u16
    n = big()
    ids, last = [], 0
    for _ in range(n):
        last += big(); ids.append(last)
    groups = {g: {} for g in ids}
    if flags & 1:
        for g in ids: groups[g]['name'] = r.u32()
    for g in ids: groups[g]['crc'] = r.u32()
    if flags & 8:
        for g in ids: groups[g]['ucrc'] = r.u32()
    if flags & 2:
        for g in ids: groups[g]['whirlpool'] = r.take(64)
    if flags & 4:
        for g in ids: groups[g]['sizes'] = (r.u32(), r.u32())
    for g in ids: groups[g]['version'] = r.u32()
    counts = [big() for _ in ids]
    for g, c in zip(ids, counts):
        last, fl = 0, []
        for _ in range(c):
            last += big(); fl.append(last)
        groups[g]['files'] = fl
    if flags & 1:
        for g in ids: groups[g]['file_names'] = [r.u32() for _ in groups[g]['files']]
    assert r.p == len(d), 'reference table trailing bytes'
    return dict(protocol=protocol, version=version, flags=flags, groups=groups)


def build_reference(ref):
    w = Wr()
    protocol, flags = ref['protocol'], ref['flags']
    w.u8(protocol)
    if protocol >= 6: w.u32(ref['version'])
    w.u8(flags)
    big = w.bigsmart if protocol >= 7 else w.u16
    ids = sorted(ref['groups']); G = ref['groups']
    big(len(ids))
    last = 0
    for g in ids:
        big(g - last); last = g
    if flags & 1:
        for g in ids: w.u32(G[g].get('name', 0))
    for g in ids: w.u32(G[g]['crc'])
    if flags & 8:
        for g in ids: w.u32(G[g].get('ucrc', 0))
    if flags & 2:
        for g in ids: w.raw(G[g].get('whirlpool', bytes(64)))
    if flags & 4:
        for g in ids:
            a, b = G[g].get('sizes', (0, 0)); w.u32(a); w.u32(b)
    for g in ids: w.u32(G[g]['version'])
    for g in ids: big(len(G[g]['files']))
    for g in ids:
        last = 0
        for f in G[g]['files']:
            big(f - last); last = f
    if flags & 1:
        for g in ids:
            names = G[g].get('file_names') or [0] * len(G[g]['files'])
            for x in names: w.u32(x)
    return w.bytes()


# ============================================================================================ disk cache
class DiskCache:
    """Read-only access to a dat2/idx cache directory."""
    def __init__(self, root):
        self.root = Path(root)
        if not (self.root / 'main_file_cache.dat2').exists():
            raise FileNotFoundError(f'{self.root} has no main_file_cache.dat2')
        self._ref = {}

    def archives(self):
        out = []
        for p in self.root.glob('main_file_cache.idx*'):
            s = p.name[len('main_file_cache.idx'):]
            if s.isdigit() and s != '255': out.append(int(s))
        return sorted(out)

    def raw(self, archive, gid):
        with (self.root / f'main_file_cache.idx{archive}').open('rb') as f:
            f.seek(gid * 6); e = f.read(6)
        if len(e) != 6: raise KeyError((archive, gid))
        length = int.from_bytes(e[:3], 'big'); sector = int.from_bytes(e[3:], 'big')
        if not length or not sector: raise KeyError((archive, gid))
        out = bytearray(); chunk = 0
        with (self.root / 'main_file_cache.dat2').open('rb') as d:
            while len(out) < length:
                d.seek(sector * 520); b = d.read(520)
                h = 10 if gid > 65535 else 8
                if int.from_bytes(b[:h - 6], 'big') != gid or int.from_bytes(b[h - 6:h - 4], 'big') != chunk or b[h - 1] != archive:
                    raise IOError(f'corrupt sector chain archive {archive} group {gid}')
                out += b[h:h + min(length - len(out), 520 - h)]
                sector = int.from_bytes(b[h - 4:h - 1], 'big'); chunk += 1
        return bytes(out)

    def reference(self, archive):
        if archive not in self._ref:
            self._ref[archive] = parse_reference(unpack_container(self.raw(255, archive)))
        return self._ref[archive]

    def has_group(self, archive, gid):
        try: return gid in self.reference(archive)['groups']
        except KeyError: return False

    def files(self, archive, gid):
        info = self.reference(archive)['groups'][gid]
        return dict(zip(info['files'], split_files(unpack_container(self.raw(archive, gid)), len(info['files']))))

    def file(self, archive, gid, fid):
        return self.files(archive, gid)[fid]


class CacheWriter:
    """Copies SOURCE (never modified) to OUT, then appends groups to OUT. Reference tables are rewritten on commit().
    Groups of archive 2 (configs) are merged: existing files are kept and new file ids added."""
    def __init__(self, source, out):
        self.src = DiskCache(source)
        self.out = Path(out)
        if self.out.exists():
            raise FileExistsError(f'{self.out} exists; give a new directory (never overwritten)')
        if self.out.resolve() == self.src.root.resolve():
            raise ValueError('OUT is the source cache')
        self.out.mkdir(parents=True)
        for p in self.src.root.iterdir():
            if p.name.startswith('main_file_cache.'):
                shutil.copyfile(p, self.out / p.name)
        self.refs, self.raws = {}, {}

    def ref(self, a):
        if a not in self.refs:
            raw = self.src.raw(255, a)
            r = parse_reference(unpack_container(raw))
            if build_reference(r) != unpack_container(raw):
                raise ValueError(f'reference table {a} does not re-encode exactly; refusing to write')
            if r['flags'] & 2:
                raise ValueError(f'reference table {a} carries whirlpool digests; not supported by this writer')
            self.refs[a] = r; self.raws[a] = raw
        return self.refs[a]

    def _write_raw(self, archive, gid, stored):
        dat = self.out / 'main_file_cache.dat2'; idx = self.out / f'main_file_cache.idx{archive}'
        if not idx.exists(): idx.write_bytes(b'')
        big = gid > 65535; room = 510 if big else 512
        with dat.open('r+b') as d:
            d.seek(0, 2)
            sector = max(1, (d.tell() + 519) // 520)
            d.seek(sector * 520); first = sector; pos = 0; chunk = 0
            while pos < len(stored):
                part = stored[pos:pos + room]; pos += len(part)
                nxt = sector + 1 if pos < len(stored) else 0
                head = (gid.to_bytes(4, 'big') if big else gid.to_bytes(2, 'big')) + chunk.to_bytes(2, 'big') + nxt.to_bytes(3, 'big') + bytes([archive])
                d.write(head + part.ljust(room, b'\0'))
                sector += 1; chunk += 1
            if sector >= 1 << 24: raise ValueError('dat2 is full (16M sectors)')
        with idx.open('r+b') as f:
            f.seek(0, 2)
            if f.tell() < gid * 6: f.write(bytes(gid * 6 - f.tell()))
            f.seek(gid * 6)
            f.write(len(stored).to_bytes(3, 'big') + first.to_bytes(3, 'big'))

    def put_group(self, archive, gid, files, name=None, merge=False):
        """files: {file id: bytes}. merge=True keeps the group's existing files (configs)."""
        ref = self.ref(archive)
        old = ref['groups'].get(gid)
        if old is not None and merge:
            cur = dict(zip(old['files'], split_files(unpack_container(self._read_current(archive, gid)), len(old['files']))))
            cur.update(files); files = cur
        ids = sorted(files)
        data = join_files([files[i] for i in ids])
        container = pack_container(data)
        version = (old['version'] + 1) if old else 1
        entry = dict(old or {}, crc=zlib.crc32(container) & 0xffffffff, version=version, files=ids)
        if ref['flags'] & 4: entry['sizes'] = (len(container), len(data))
        if ref['flags'] & 8: entry['ucrc'] = zlib.crc32(data) & 0xffffffff
        if ref['flags'] & 1:
            if old is None: entry['name'] = name_hash(name) if name else 0
            if len(entry.get('file_names') or []) != len(ids):
                prev = dict(zip(old['files'], old.get('file_names') or [])) if old else {}
                entry['file_names'] = [prev.get(i, 0) for i in ids]
        ref['groups'][gid] = entry
        self._write_raw(archive, gid, container + (version & 0xffffffff).to_bytes(4, 'big'))

    def _read_current(self, archive, gid):
        return DiskCache(self.out).raw(archive, gid)

    def commit(self):
        for a in sorted(self.refs):
            r = self.refs[a]; r['version'] += 1
            container = pack_container(build_reference(r))
            raw = self.raws[a]
            self._write_raw(255, a, container + raw[container_span(raw):])


# ============================================================================================ config codecs
# Field types: 'u8' 'u16' 'u24' 'u32' 'u64' 'str'; ('L8', t) u8 count then items; ('LP1', t) u8 n then n+1 items;
# a tuple of types is one composite item (a list). Specials: 'params', 'trans', 'trans_fb', 'subops', 'headicons'.
U16_SEQ_NONE = 65535
P = lambda *t: tuple(t)

OBJECT_OPS = {
    1: ('models_shaped16', [('L8', P('u16', 'u8'))]), 5: ('models16', [('L8', 'u16')]),
    6: ('models_shaped', [('L8', P('u32', 'u8'))]), 7: ('models', [('L8', 'u32')]),
    2: ('name', ['str']), 3: ('description', ['str']), 14: ('size_x', ['u8']), 15: ('size_y', ['u8']),
    17: ('not_solid', []), 18: ('not_block_projectiles', []), 19: ('interactive', ['u8']), 21: ('contour_ground', []),
    22: ('merge_normals', []), 23: ('model_clipped', []), 24: ('animation', ['u16']), 27: ('interact_type_1', []),
    28: ('decor_displacement', ['u8']), 29: ('ambient', ['u8']), 39: ('contrast', ['u8']),
    30: ('op1', ['str']), 31: ('op2', ['str']), 32: ('op3', ['str']), 33: ('op4', ['str']), 34: ('op5', ['str']),
    100: ('sub_op', ['u8', 'u8', 'str']), 101: ('cond_op', ['u8', 'u16', 'u16', 'u32', 'u32', 'str']),
    102: ('cond_op3', ['u8', 'u16', 'u16', 'u16', 'u32', 'u32', 'str']),
    40: ('recolor', [('L8', P('u16', 'u16'))]), 41: ('retexture', [('L8', P('u16', 'u16'))]),
    61: ('category', ['u16']), 62: ('rotated', []), 64: ('not_clipped', []), 65: ('scale_x', ['u16']), 66: ('scale_y', ['u16']),
    67: ('scale_z', ['u16']), 68: ('map_scene', ['u16']), 69: ('blocking_mask', ['u8']), 70: ('offset_x', ['u16']),
    71: ('offset_y', ['u16']), 72: ('offset_z', ['u16']), 73: ('obstructs_ground', []), 74: ('hollow', []),
    75: ('support_items', ['u8']), 77: ('transforms', ['trans']), 92: ('transforms_fallback', ['trans_fb']),
    78: ('ambient_sound', ['u16', 'u8', 'u8']), 79: ('random_sounds', ['u16', 'u16', 'u8', 'u8', ('L8', 'u16')]),
    81: ('contour_height', ['u8']), 82: ('map_icon', ['u16']), 89: ('no_random_anim_start', []), 90: ('flag90', []),
    91: ('sound_easing', ['u8']), 93: ('sound_fade', ['u8', 'u16', 'u8', 'u16']), 95: ('sound_category', ['u8']),
    96: ('extra', ['u8']), 249: ('params', ['params']), 200: ('content_group', ['u16']),
}
OBJECT_REFS = {1: [((0, '*', 0), 'model')], 5: [((0, '*'), 'model')], 6: [((0, '*', 0), 'model')], 7: [((0, '*'), 'model')],
               24: [((0,), 'seq')], 77: [((0, 2, '*'), 'object')], 92: [((0, 3, '*'), 'object'), ((0, 2), 'object')]}

NPC_OPS = {
    1: ('models16', [('L8', 'u16')]), 60: ('chathead_models16', [('L8', 'u16')]),
    61: ('models', [('L8', 'u32')]), 62: ('chathead_models', [('L8', 'u32')]),
    2: ('name', ['str']), 3: ('description', ['str']), 12: ('size', ['u8']), 13: ('stand_seq', ['u16']), 14: ('walk_seq', ['u16']),
    15: ('turn_left_seq', ['u16']), 16: ('turn_right_seq', ['u16']), 17: ('walk_seqs', ['u16', 'u16', 'u16', 'u16']),
    18: ('category', ['u16']), 30: ('op1', ['str']), 31: ('op2', ['str']), 32: ('op3', ['str']), 33: ('op4', ['str']), 34: ('op5', ['str']),
    40: ('recolor', [('L8', P('u16', 'u16'))]), 41: ('retexture', [('L8', P('u16', 'u16'))]),
    74: ('stat_attack', ['u16']), 75: ('stat_defence', ['u16']), 76: ('stat_strength', ['u16']), 77: ('stat_hitpoints', ['u16']),
    78: ('stat_ranged', ['u16']), 79: ('stat_magic', ['u16']), 93: ('no_minimap_dot', []), 95: ('combat_level', ['u16']),
    97: ('scale_xz', ['u16']), 98: ('scale_y', ['u16']), 99: ('priority_1', []), 100: ('ambient', ['u8']), 101: ('contrast', ['u8']),
    102: ('head_icons', ['headicons']), 103: ('turn_speed', ['u16']), 106: ('transforms', ['trans']), 118: ('transforms_fallback', ['trans_fb']),
    107: ('not_interactable', []), 109: ('no_rotation', []), 111: ('priority_2', []), 114: ('run_seq', ['u16']),
    115: ('run_seqs', ['u16', 'u16', 'u16', 'u16']), 116: ('crawl_seq', ['u16']), 117: ('crawl_seqs', ['u16', 'u16', 'u16', 'u16']),
    122: ('follower', []), 123: ('low_priority', []), 124: ('overlay_height', ['u16']), 126: ('footprint', ['u16']), 130: ('restart_idle', []),
    145: ('hide_overlap', []), 146: ('overlap', ['u16']), 147: ('no_zbuffer', []), 148: ('ambient_sound', ['u16', 'u8', 'u8']),
    149: ('sound_easing', ['u8']), 150: ('sound_fade', ['u8', 'u16', 'u8', 'u16']), 151: ('sound_category', ['u8']),
    152: ('random_sounds', ['u16', 'u16', 'u8', 'u8', ('L8', 'u16')]), 249: ('params', ['params']),
    251: ('sub_op', ['u8', 'u8', 'str']), 252: ('cond_op', ['u8', 'u16', 'u16', 'u32', 'u32', 'str']),
    253: ('cond_op3', ['u8', 'u16', 'u16', 'u16', 'u32', 'u32', 'str']),
    129: ('ext129', []), 210: ('ext210', []), 203: ('ext203', [('LP1', P('u32', 'u8'))]),
}
for _op in list(range(200, 203)) + list(range(205, 210)) + [212]: NPC_OPS[_op] = (f'ext{_op}', ['u8'])
for _op in [204, 211] + list(range(213, 217)): NPC_OPS[_op] = (f'ext{_op}', ['u16'])
NPC_REFS = {1: [((0, '*'), 'model')], 60: [((0, '*'), 'model')], 61: [((0, '*'), 'model')], 62: [((0, '*'), 'model')],
            13: [((0,), 'seq')], 14: [((0,), 'seq')], 15: [((0,), 'seq')], 16: [((0,), 'seq')], 114: [((0,), 'seq')], 116: [((0,), 'seq')],
            17: [((i,), 'seq') for i in range(4)], 115: [((i,), 'seq') for i in range(4)], 117: [((i,), 'seq') for i in range(4)],
            106: [((0, 2, '*'), 'npc')], 118: [((0, 3, '*'), 'npc'), ((0, 2), 'npc')]}

ITEM_OPS = {
    1: ('model16', ['u16']), 2: ('name', ['str']), 3: ('examine', ['str']), 4: ('zoom', ['u16']), 5: ('xan', ['u16']), 6: ('yan', ['u16']),
    7: ('offset_x', ['u16']), 8: ('offset_y', ['u16']), 9: ('unused9', ['str']), 11: ('stackable', []), 12: ('price', ['u32']),
    13: ('wear_pos1', ['u8']), 14: ('wear_pos2', ['u8']), 15: ('not_tradeable', []), 16: ('members', []),
    23: ('male_model0_16', ['u16', 'u8']), 24: ('male_model1_16', ['u16']), 25: ('female_model0_16', ['u16', 'u8']), 26: ('female_model1_16', ['u16']),
    27: ('wear_pos3', ['u8']), 30: ('ground_op1', ['str']), 31: ('ground_op2', ['str']), 32: ('ground_op3', ['str']), 33: ('ground_op4', ['str']),
    34: ('ground_op5', ['str']), 35: ('inv_op1', ['str']), 36: ('inv_op2', ['str']), 37: ('inv_op3', ['str']), 38: ('inv_op4', ['str']),
    39: ('inv_op5', ['str']), 40: ('recolor', [('L8', P('u16', 'u16'))]), 41: ('retexture', [('L8', P('u16', 'u16'))]),
    42: ('shift_click', ['u8']), 43: ('sub_ops', ['subops']), 44: ('model', ['u32']), 45: ('male_model0', ['u32', 'u8']),
    46: ('male_model1', ['u32']), 47: ('male_model2', ['u32']), 48: ('female_model0', ['u32', 'u8']), 49: ('female_model1', ['u32']),
    50: ('female_model2', ['u32']), 51: ('male_head0', ['u32']), 52: ('female_head0', ['u32']), 53: ('male_head1', ['u32']),
    54: ('female_head1', ['u32']), 65: ('stockmarket', []), 75: ('weight', ['u16']), 78: ('male_model2_16', ['u16']),
    79: ('female_model2_16', ['u16']), 90: ('male_head0_16', ['u16']), 91: ('female_head0_16', ['u16']), 92: ('male_head1_16', ['u16']),
    93: ('female_head1_16', ['u16']), 94: ('category', ['u16']), 95: ('zan', ['u16']), 97: ('note_link', ['u16']), 98: ('note_template', ['u16']),
    110: ('scale_x', ['u16']), 111: ('scale_y', ['u16']), 112: ('scale_z', ['u16']), 113: ('ambient', ['u8']), 114: ('contrast', ['u8']),
    115: ('team', ['u8']), 139: ('bought_link', ['u16']), 140: ('bought_template', ['u16']), 148: ('placeholder_link', ['u16']),
    149: ('placeholder_template', ['u16']), 160: ('always_stackable', []), 249: ('params', ['params']),
    200: ('ext200', [('L8', 'u16')]), 206: ('ext206_not_tradeable', []),
}
for _i in range(10): ITEM_OPS[100 + _i] = (f'count_obj{_i}', ['u16', 'u16'])
for _op in (201, 202, 203): ITEM_OPS[_op] = (f'ext{_op}', ['u32'])
for _op in (204, 205, 207, 209, 210, 211): ITEM_OPS[_op] = (f'ext{_op}', ['u16'])
for _op in (208, 212): ITEM_OPS[_op] = (f'ext{_op}', ['u8'])
ITEM_REFS = {o: [((0,), 'model')] for o in (1, 23, 24, 25, 26, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 78, 79, 90, 91, 92, 93)}
ITEM_REFS.update({o: [((0,), 'item')] for o in (97, 98, 139, 140, 148, 149)})
ITEM_REFS.update({100 + i: [((0,), 'item')] for i in range(10)})
ITEM_WIDE = {1: 44, 23: 45, 24: 46, 78: 47, 25: 48, 26: 49, 79: 50, 90: 51, 91: 52, 92: 53, 93: 54}   # 16-bit -> 32-bit model opcode

UNDERLAY_OPS = {1: ('rgb', ['u24'])}
OVERLAY_OPS = {1: ('rgb', ['u24']), 2: ('texture', ['u8']), 5: ('show_underlay', []), 7: ('secondary_rgb', ['u24']),
               3: ('op3', []), 4: ('op4', []), 6: ('op6', []), 8: ('op8', []), 9: ('op9', ['u8'])}

SPOT_OPS = {1: ('model16', ['u16']), 3: ('model', ['u32']), 2: ('sequence', ['u16']), 4: ('scale_xz', ['u16']), 5: ('scale_y', ['u16']),
            6: ('rotation', ['u16']), 7: ('ambient', ['u8']), 8: ('contrast', ['u8']), 10: ('flag10', []),
            40: ('recolor', [('L8', P('u16', 'u16'))]), 41: ('retexture', [('L8', P('u16', 'u16'))])}
SPOT_REFS = {1: [((0,), 'model')], 3: [((0,), 'model')], 2: [((0,), 'seq')]}

SEQ_OPS = {1: ('frames', ['seqframes']), 2: ('loop_frames', ['u16']), 3: ('interleave', [('L8', 'u8')]), 4: ('stretch', []),
           5: ('priority', ['u8']), 6: ('left_hand_item', ['u16']), 7: ('right_hand_item', ['u16']), 8: ('max_loops', ['u8']),
           9: ('precedence_animating', ['u8']), 10: ('priority_moving', ['u8']), 11: ('reply_mode', ['u8']),
           12: ('chat_frames', ['chatframes']), 13: ('cached_animation', ['u32']),
           14: ('sounds', [('L16', P('u16', 'u16', 'u8', 'u8', 'u8', 'u8'))]), 15: ('cached_range', ['u16', 'u16']),
           16: ('extra', ['u8']), 17: ('bone_mask', [('L8', 'u8')]), 19: ('flag19', [])}

KINDS = {
    'underlay': dict(group=1, ops=UNDERLAY_OPS, refs={}, strict=True),
    'overlay': dict(group=4, ops=OVERLAY_OPS, refs={}, strict=True),
    'object': dict(group=6, ops=OBJECT_OPS, refs=OBJECT_REFS, strict=False),
    'npc': dict(group=9, ops=NPC_OPS, refs=NPC_REFS, strict=True),
    'item': dict(group=10, ops=ITEM_OPS, refs=ITEM_REFS, strict=True),
    'sequence': dict(group=12, ops=SEQ_OPS, refs={}, strict=True),
    'spotanim': dict(group=13, ops=SPOT_OPS, refs=SPOT_REFS, strict=True),
}
GROUP_KIND = {v['group']: k for k, v in KINDS.items()}


def _read(r, t):
    if isinstance(t, tuple):
        if len(t) == 2 and t[0] in ('L8', 'L16', 'LP1'):
            kind, sub = t
            n = r.u8() if kind in ('L8', 'LP1') else r.u16()
            if kind == 'LP1': n += 1
            return [_read(r, sub) for _ in range(n)]
        return [_read(r, s) for s in t]
    if t == 'u8': return r.u8()
    if t == 'u16': return r.u16()
    if t == 'u24': return r.u24()
    if t == 'u32': return r.u32()
    if t == 'u64': return r.u64()
    if t == 'str': return r.string()
    if t in ('trans', 'trans_fb'):
        vb, vp = r.u16(), r.u16()
        fb = r.u16() if t == 'trans_fb' else None
        n = r.u8()
        ids = [r.u16() for _ in range(n + 1)]
        return [vb, vp, ids] if fb is None else [vb, vp, fb, ids]
    if t == 'params':
        out = []
        for _ in range(r.u8()):
            kind = r.u8(); key = r.u24()
            out.append([kind, key, r.string() if kind == 1 else (r.u64() if kind == 2 else r.u32())])
        return out
    if t == 'subops':
        parent = r.u8(); subs = []
        while True:
            s = r.u8()
            if s == 0: break
            subs.append([s, r.string()])
        return [parent, subs]
    if t == 'seqframes':
        n = r.u16()
        lengths = [r.u16() for _ in range(n)]; lo = [r.u16() for _ in range(n)]; hi = [r.u16() for _ in range(n)]
        return [lengths, [[h, l] for h, l in zip(hi, lo)]]
    if t == 'chatframes':
        n = r.u8()
        lo = [r.u16() for _ in range(n)]; hi = [r.u16() for _ in range(n)]
        return [[h, l] for h, l in zip(hi, lo)]
    if t == 'headicons':
        raise ValueError('npc head icon opcode 102 is not supported by this codec')
    raise ValueError(t)


def _write(w, t, v):
    if isinstance(t, tuple):
        if len(t) == 2 and t[0] in ('L8', 'L16', 'LP1'):
            kind, sub = t
            n = len(v) - (1 if kind == 'LP1' else 0)
            (w.u8 if kind in ('L8', 'LP1') else w.u16)(n)
            for x in v: _write(w, sub, x)
            return
        for s, x in zip(t, v): _write(w, s, x)
        return
    if t == 'u8': w.u8(v)
    elif t == 'u16': w.u16(v)
    elif t == 'u24': w.u24(v)
    elif t == 'u32': w.u32(v)
    elif t == 'u64': w.u64(v)
    elif t == 'str': w.string(v)
    elif t in ('trans', 'trans_fb'):
        w.u16(v[0]); w.u16(v[1])
        if t == 'trans_fb': w.u16(v[2])
        ids = v[-1]; w.u8(len(ids) - 1)
        for i in ids: w.u16(i)
    elif t == 'params':
        w.u8(len(v))
        for kind, key, val in v:
            w.u8(kind); w.u24(key)
            if kind == 1: w.string(val)
            elif kind == 2: w.u64(val)
            else: w.u32(val)
    elif t == 'subops':
        w.u8(v[0])
        for s, text in v[1]: w.u8(s); w.string(text)
        w.u8(0)
    elif t == 'seqframes':
        lengths, frames = v
        w.u16(len(frames))
        for x in lengths: w.u16(x)
        for h, l in frames: w.u16(l)
        for h, l in frames: w.u16(h)
    elif t == 'chatframes':
        w.u8(len(v))
        for h, l in v: w.u16(l)
        for h, l in v: w.u16(h)
    else:
        raise ValueError(t)


def decode_config(kind, data):
    """-> list of [opcode, field name, [values...]] in stored order (terminating 0 not included)."""
    spec = KINDS[kind]; ops = spec['ops']
    r = Rd(data); out = []
    while True:
        op = r.u8()
        if op == 0: break
        if op not in ops:
            if spec['strict']: raise ValueError(f'{kind}: unknown opcode {op}')
            out.append([op, f'op{op}', []]); continue           # the client treats it as a no-op without data
        name, types = ops[op]
        out.append([op, name, [_read(r, t) for t in types]])
    if r.left():
        raise ValueError(f'{kind}: {r.left()} trailing bytes')
    return out


def encode_config(kind, ops_list):
    spec = KINDS[kind]['ops']; w = Wr()
    for op, _name, vals in ops_list:
        w.u8(op)
        if op in spec:
            for t, v in zip(spec[op][1], vals): _write(w, t, v)
    w.u8(0)
    return w.bytes()


def _walk(vals, path, fn):
    """Apply fn(value) -> new value at every location matched by path ('*' = every list element)."""
    if not path: return fn(vals)
    k, rest = path[0], path[1:]
    if k == '*':
        for i in range(len(vals)): vals[i] = _walk(vals[i], rest, fn)
    else:
        vals[k] = _walk(vals[k], rest, fn)
    return vals


def config_refs(kind, ops_list):
    """-> list of (ref kind, id) the definition names (65535 / -1 = none are skipped)."""
    out = []
    for op, _n, vals in ops_list:
        if kind == 'sequence':
            if op == 1: out += [('framegroup', h) for h, l in vals[0][1]]
            if op == 12: out += [('framegroup', h) for h, l in vals[0]]
            if op == 13: out.append(('a22', vals[0] >> 16))
            continue
        for path, rk in KINDS[kind]['refs'].get(op, []):
            def grab(v, rk=rk):
                if v not in (65535, 0xffffffff, -1): out.append((rk, v))
                return v
            _walk(vals, path, grab)
    return out


def remap_config(kind, ops_list, maps):
    """maps: {ref kind: {old id: new id}}. Returns a NEW ops list. 16-bit model opcodes of items/spots are widened
    to their 32-bit forms if a remapped model id no longer fits (the client reads both)."""
    import copy
    ops_list = copy.deepcopy(ops_list)
    for entry in ops_list:
        op, _n, vals = entry
        if kind == 'sequence':
            m = maps.get('framegroup', {})
            if op == 1: vals[0][1] = [[m.get(h, h), l] for h, l in vals[0][1]]
            if op == 12: vals[0] = [[m.get(h, h), l] for h, l in vals[0]]
            if op == 13:
                g = vals[0] >> 16; ng = maps.get('a22', {}).get(g, g)
                if ng > 65535: raise ValueError(f'a22 group {ng} does not fit 16 bits')
                vals[0] = (ng << 16) | (vals[0] & 0xffff)
            continue
        for path, rk in KINDS[kind]['refs'].get(op, []):
            m = maps.get(rk, {})
            _walk(vals, path, lambda v, m=m: m.get(v, v))
        if kind == 'item' and op in ITEM_WIDE and vals[0] > 65535:
            entry[0] = ITEM_WIDE[op]; entry[1] = ITEM_OPS[entry[0]][0]
        if kind == 'spotanim' and op == 1 and vals[0] > 65535:
            entry[0] = 3; entry[1] = 'model'
        if kind == 'npc' and op in (1, 60) and any(v > 65535 for v in vals[0]):
            entry[0] = 61 if op == 1 else 62; entry[1] = NPC_OPS[entry[0]][0]
        if kind == 'object' and op in (1, 5) and any((v[0] if isinstance(v, list) else v) > 65535 for v in vals[0]):
            entry[0] = 6 if op == 1 else 7; entry[1] = OBJECT_OPS[entry[0]][0]
    for entry in ops_list:                                          # 16-bit id fields must still fit
        op, _n, vals = entry
        for path, rk in (KINDS[kind]['refs'].get(op, []) if kind != 'sequence' else []):
            def chk(v, rk=rk):
                if rk != 'model' and v > 65535: raise ValueError(f'{kind}: {rk} id {v} no longer fits 16 bits')
                return v
            _walk(vals, path, chk)
    return ops_list


def config_json(kind, cid, data):
    ops = decode_config(kind, data)
    fields = {}
    for op, name, vals in ops:
        v = vals[0] if len(vals) == 1 else (vals if vals else True)
        fields[name] = v
    return dict(kind=kind, id=cid, archive=2, group=KINDS[kind]['group'], size=len(data),
                fields=fields, opcodes=[dict(op=o, name=n, values=v) for o, n, v in ops])


def config_from_json(doc):
    return encode_config(doc['kind'], [[o['op'], o['name'], o['values']] for o in doc['opcodes']])


# ============================================================================================ frames / bases
def frame_base_id(frame):
    return int.from_bytes(frame[:2], 'big')


def set_frame_base(frame, base):
    return base.to_bytes(2, 'big') + frame[2:]


def a22_base_id(anim):
    """archive-22 skeletal animation: byte 0 version, bytes 1-2 the archive-1 base id."""
    return int.from_bytes(anim[1:3], 'big')


def set_a22_base(anim, base):
    return anim[:1] + base.to_bytes(2, 'big') + anim[3:]


# ============================================================================================ map squares
def decode_terrain(b):
    out = {}; i = 0
    for plane in range(4):
        for x in range(64):
            for y in range(64):
                ops = []
                while True:
                    op = int.from_bytes(b[i:i + 2], 'big'); i += 2
                    if op == 0: ops.append(('proc',)); break
                    if op == 1: ops.append(('h', b[i])); i += 1; break
                    if op <= 49: ops.append(('ov', op, int.from_bytes(b[i:i + 2], 'big'))); i += 2
                    elif op <= 81: ops.append(('fl', op - 49))
                    else: ops.append(('ul', op - 81))
                out[(plane, x, y)] = ops
    out['tail'] = bytes(b[i:])          # rev-239 optional extension plane (stock squares); carried, not interpreted
    return out


def encode_terrain(tiles):
    b = bytearray()
    for plane in range(4):
        for x in range(64):
            for y in range(64):
                for o in tiles[(plane, x, y)]:
                    if o[0] == 'proc': b += (0).to_bytes(2, 'big')
                    elif o[0] == 'h': b += (1).to_bytes(2, 'big') + bytes([o[1]])
                    elif o[0] == 'ov': b += o[1].to_bytes(2, 'big') + o[2].to_bytes(2, 'big')
                    elif o[0] == 'fl': b += (49 + o[1]).to_bytes(2, 'big')
                    elif o[0] == 'ul': b += (81 + o[1]).to_bytes(2, 'big')
    return bytes(b) + tiles.get('tail', b'')


def terrain_refs(b):
    """-> {('underlay'|'overlay', definition id)}. The terrain stores definition id + 1 (0 = none)."""
    out = set()
    t = decode_terrain(b)
    if t['tail']: raise ValueError('terrain extension planes are not supported for custom squares')
    for k, ops in t.items():
        if k == 'tail': continue
        for o in ops:
            if o[0] == 'ov' and o[2]: out.add(('overlay', o[2] - 1))
            elif o[0] == 'ul' and o[1]: out.add(('underlay', o[1] - 1))
    return out


def remap_terrain(b, maps):
    t = decode_terrain(b)
    ul = maps.get('underlay', {}); ov = maps.get('overlay', {})
    f = lambda m, v: (m.get(v - 1, v - 1) + 1) if v else 0
    if t['tail']: raise ValueError('terrain extension planes are not supported for custom squares')
    for k, ops in list(t.items()):
        if k == 'tail': continue
        t[k] = [('ov', o[1], f(ov, o[2])) if o[0] == 'ov' else (('ul', f(ul, o[1])) if o[0] == 'ul' else o) for o in ops]
    out = encode_terrain(t)
    if not ul and not ov: assert out == b
    return out


def _smart_rd(b, i):
    if b[i] < 128: return b[i], i + 1
    return int.from_bytes(b[i:i + 2], 'big') - 32768, i + 2


def _smart_wr(v):
    if v < 128: return bytes([v])
    if v >= 32768: raise ValueError('smart overflow')
    return (v + 32768).to_bytes(2, 'big')


def decode_locations(b):
    """-> [(object id, plane, x, y, shape, rotation)]"""
    rows = []; i = 0; oid = -1
    while True:
        d, i = _smart_rd(b, i)
        while d == 32767:
            oid += d; d, i = _smart_rd(b, i)
        if d == 0: break
        oid += d; pos = 0
        while True:
            dp, i = _smart_rd(b, i)
            if dp == 0: break
            pos += dp - 1; attr = b[i]; i += 1
            rows.append((oid, pos >> 12, (pos >> 6) & 63, pos & 63, attr >> 2, attr & 3))
    if i != len(b): raise ValueError('locations trailing bytes')
    return rows


def encode_locations(rows):
    by = {}
    for oid, plane, x, y, shape, rot in rows:
        by.setdefault(oid, []).append(((plane << 12) | (x << 6) | y, (shape << 2) | rot))
    b = bytearray(); last = -1
    for oid in sorted(by):
        d = oid - last; last = oid
        while d >= 32767:
            b += _smart_wr(32767); d -= 32767
        b += _smart_wr(d)
        prev = 0
        for pos, attr in sorted(by[oid]):
            b += _smart_wr(pos - prev + 1) + bytes([attr]); prev = pos
        b += _smart_wr(0)
    b += _smart_wr(0)
    return bytes(b)


def remap_locations(b, objmap):
    rows = decode_locations(b)
    return encode_locations([(objmap.get(r[0], r[0]),) + tuple(r[1:]) for r in rows])


# ============================================================================================ sprites (archive 8)
def decode_sprite(data):
    """-> dict(width, height, frames=[dict(x, y, w, h, rgba=bytes)])  (palette index 0 = transparent)."""
    n = int.from_bytes(data[-2:], 'big')
    p = len(data) - 7 - n * 8
    mw = int.from_bytes(data[p:p + 2], 'big'); mh = int.from_bytes(data[p + 2:p + 4], 'big'); pal_n = data[p + 4] + 1
    q = p + 5
    xs = [int.from_bytes(data[q + 2 * i:q + 2 * i + 2], 'big') for i in range(n)]; q += 2 * n
    ys = [int.from_bytes(data[q + 2 * i:q + 2 * i + 2], 'big') for i in range(n)]; q += 2 * n
    ws = [int.from_bytes(data[q + 2 * i:q + 2 * i + 2], 'big') for i in range(n)]; q += 2 * n
    hs = [int.from_bytes(data[q + 2 * i:q + 2 * i + 2], 'big') for i in range(n)]
    pp = p - (pal_n - 1) * 3
    pal = [(0, 0, 0)] + [tuple(data[pp + 3 * i:pp + 3 * i + 3]) for i in range(pal_n - 1)]
    for i, c in enumerate(pal):
        if i and c == (0, 0, 0): pal[i] = (0, 0, 1)
    frames = []; i = 0
    for f in range(n):
        w, h = ws[f], hs[f]; flags = data[i]; i += 1
        idx = [0] * (w * h)
        if flags & 1:
            for x in range(w):
                for y in range(h): idx[y * w + x] = data[i]; i += 1
        else:
            for k in range(w * h): idx[k] = data[i]; i += 1
        alpha = [255 if v else 0 for v in idx]
        if flags & 2:
            if flags & 1:
                for x in range(w):
                    for y in range(h): alpha[y * w + x] = data[i]; i += 1
            else:
                for k in range(w * h): alpha[k] = data[i]; i += 1
        rgba = bytearray()
        for k in range(w * h):
            r_, g_, b_ = pal[idx[k]]; rgba += bytes([r_, g_, b_, alpha[k] if idx[k] else 0])
        frames.append(dict(x=xs[f], y=ys[f], w=w, h=h, rgba=bytes(rgba)))
    return dict(width=mw, height=mh, frames=frames)


def encode_sprite(width, height, rgba):
    """One-frame sprite from RGBA bytes (alpha < 128 = transparent; no partial alpha). <= 255 colours."""
    pal = []; ix = {}; idx = bytearray()
    for k in range(width * height):
        r_, g_, b_, a = rgba[4 * k:4 * k + 4]
        if a < 128: idx.append(0); continue
        c = (r_, g_, b_) if (r_, g_, b_) != (0, 0, 0) else (0, 0, 1)
        if c not in ix:
            if len(pal) >= 255: raise ValueError('sprite has more than 255 colours')
            ix[c] = len(pal) + 1; pal.append(c)
        idx.append(ix[c])
    out = bytearray([0]) + idx
    for c in pal: out += bytes(c)
    out += width.to_bytes(2, 'big') + height.to_bytes(2, 'big') + bytes([len(pal)])
    out += (0).to_bytes(2, 'big') + (0).to_bytes(2, 'big') + width.to_bytes(2, 'big') + height.to_bytes(2, 'big')
    out += (1).to_bytes(2, 'big')
    return bytes(out)


# ============================================================================================ tiny PNG reader (for sprites)
def read_png_rgba(path):
    """Minimal non-interlaced 8-bit PNG reader (colour types 2, 6, 3 and 0/4) -> (w, h, rgba bytes)."""
    data = Path(path).read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    i = 8; idat = b''; plte = b''; trns = b''
    while i < len(data):
        n = int.from_bytes(data[i:i + 4], 'big'); t = data[i + 4:i + 8]; c = data[i + 8:i + 8 + n]; i += 12 + n
        if t == b'IHDR': w, h, depth, ctype, _, _, inter = struct.unpack('>IIBBBBB', c)
        elif t == b'IDAT': idat += c
        elif t == b'PLTE': plte = c
        elif t == b'tRNS': trns = c
    if depth != 8 or inter: raise ValueError('only 8-bit non-interlaced PNGs are supported')
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(idat); stride = w * bpp; out = bytearray(); prev = bytearray(stride); p = 0
    for _ in range(h):
        f = raw[p]; line = bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b_ = prev[x]; c_ = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b_) & 255
            elif f == 3: line[x] = (line[x] + ((a + b_) >> 1)) & 255
            elif f == 4:
                pa, pb, pc = abs(b_ - c_), abs(a - c_), abs(a + b_ - 2 * c_)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else (b_ if pb <= pc else c_))) & 255
        out += line; prev = line
    rgba = bytearray()
    for k in range(w * h):
        if ctype == 6: rgba += out[4 * k:4 * k + 4]
        elif ctype == 2: rgba += out[3 * k:3 * k + 3] + b'\xff'
        elif ctype == 0: rgba += bytes([out[k]] * 3) + b'\xff'
        elif ctype == 4: rgba += bytes([out[2 * k]] * 3) + bytes([out[2 * k + 1]])
        else:
            j = out[k]; rgba += plte[3 * j:3 * j + 3] + bytes([trns[j] if j < len(trns) else 255])
    return w, h, bytes(rgba)
