"""The game's own files for a machine that has none: a public archive's copy, made fit for the client that draws our pictures.

  osrs.py game DEST                 fetches revision 239 (170 MB, archive.openrs2.org, number 2625) into DEST and names it in config.local.json
  osrs.py game DEST --from ZIP      the same from a disk.zip or a folder you have already

A copy made by `freeze --game` carries the files itself, in game/: then nothing is fetched, DEST is filled from there.

The archive writes the version behind every group in two bytes; the versions are larger than that by now, and the client refuses such a copy ("cache group version mismatch").
It is written anew here with four bytes, taken from the index, as the game's own client does. Nothing else is changed. The files are Jagex's: they stay on your machine and go into no repository, unless its owner has said so (`freeze DEST --light --game`)."""
import bz2, json, os, sys, tempfile, zipfile, zlib
from pathlib import Path

NUMBER = 2625          # of the archive's nine copies of revision 239 the one nearest to what this process was made with (20 of 22 parts the same, 24 December 2026)
URL = 'https://archive.openrs2.org/caches/runescape/{}/disk.zip'


class Store:
    """main_file_cache.dat2 and its .idx files."""
    def __init__(self, folder):
        self.D = Path(folder); self.dat = (self.D / 'main_file_cache.dat2').read_bytes(); self.idx = {int(p.suffix[4:]): p.read_bytes() for p in self.D.glob('main_file_cache.idx*')}

    def group(self, archive, g):
        e = self.idx[archive][g * 6:g * 6 + 6]; left, sec, out, head = int.from_bytes(e[:3], 'big'), int.from_bytes(e[3:], 'big'), [], 10 if g > 0xffff else 8
        if not left or not sec: return b''
        while left > 0:
            s = self.dat[sec * 520:sec * 520 + 520]; n = min(left, 520 - head); out.append(s[head:head + n]); left -= n; sec = int.from_bytes(s[head - 4:head - 1], 'big')
            if left > 0 and not sec: raise SystemExit(f'{self.D}: part {g} of {archive} is cut off')
        return b''.join(out)


def unpack(b):
    n = int.from_bytes(b[1:5], 'big')
    if b[0] == 0: return b[5:5 + n]
    return bz2.decompress(b'BZh1' + b[9:9 + n]) if b[0] == 1 else zlib.decompress(b[9:9 + n], 31)


def long(b): return 5 + int.from_bytes(b[1:5], 'big') + (4 if b[0] else 0)


def versions(b):
    """{group: version} out of an archive's index."""
    b = unpack(b); form, at = b[0], 1 + (4 if b[0] >= 6 else 0); flags = b[at]; at += 1
    def num():
        nonlocal at
        n = 4 if form >= 7 and b[at] & 128 else 2; v = int.from_bytes(b[at:at + n], 'big') & (0x7fffffff if n == 4 else 0xffff); at += n; return v
    ids, last = [], 0
    for _ in range(num()): last += num(); ids.append(last)
    k = len(ids); at += k * (4 * bool(flags & 1) + 4 + 4 * bool(flags & 8) + 64 * bool(flags & 2) + 8 * bool(flags & 4)); return {g: int.from_bytes(b[at + 4 * i:at + 4 * i + 4], 'big') for i, g in enumerate(ids)}


def convert(src, dest):
    S, dest = Store(src), Path(dest); dest.mkdir(parents=True, exist_ok=True); out, n, mended = open(dest / 'main_file_cache.dat2', 'wb'), 1, 0; out.write(bytes(520))
    for a, idx in sorted(S.idx.items()):
        V = {} if a == 255 else versions(S.group(255, a)); new = bytearray(len(idx))
        for g in range(len(idx) // 6):
            b = S.group(a, g)
            if not b: continue
            if a != 255 and g in V: c = b[:long(b)] + V[g].to_bytes(4, 'big'); mended += c != b; b = c
            head = 10 if g > 0xffff else 8; new[g * 6:g * 6 + 6] = len(b).to_bytes(3, 'big') + n.to_bytes(3, 'big')
            for part, i in enumerate(range(0, len(b), 520 - head)):
                s = b[i:i + 520 - head]; more = i + 520 - head < len(b); out.write((g.to_bytes(head - 6, 'big') + part.to_bytes(2, 'big') + (n + 1 if more else 0).to_bytes(3, 'big') + bytes([a]) + s).ljust(520, b'\0')); n += 1
        (dest / f'main_file_cache.idx{a}').write_bytes(new)
    out.close(); return mended


def fetch(to):
    import urllib.request
    u = URL.format(NUMBER); print(f'fetching {u}', flush=True)
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'python-urllib'}), timeout=120) as r, open(to, 'wb') as f:
        n = 0
        while b := r.read(1 << 20): f.write(b); n += len(b); print(f'\r{n / 1e6:.0f} MB', end='', flush=True)
    print()


PART = 45_000_000          # GitHub refuses a file over 100 MB and warns from 50


def carry(src, to):
    """The game's files as numbered pieces of one zip in the folder TO, for a copy that needs no archive."""
    to = Path(to); to.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        convert(src, Path(t) / 'c'); z = Path(t) / 'z'
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
            for p in sorted((Path(t) / 'c').iterdir()): f.write(p, p.name)
        b = z.read_bytes()
    for i in range(0, len(b), PART): (to / f'cache239.zip.{i // PART + 1:03d}').write_bytes(b[i:i + PART])
    return len(b)


def carried(root): return sorted((Path(root) / 'game').glob('cache239.zip.[0-9][0-9][0-9]'))


def main(dest, source=None):
    from . import config
    dest = Path(dest).resolve()
    if (dest / 'main_file_cache.dat2').exists(): raise SystemExit(f'{dest} has a copy of the game already: name another folder, or put this one into config.local.json')
    if dest.is_relative_to(config.HERE.parents[1]): raise SystemExit(f'{dest} lies in the repository. The game\'s files never go in it: name a folder outside')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        src = Path(source) if source else Path(t) / 'disk.zip'
        own = carried(config.HERE.parents[1])
        if not source and own: print('from game/ in this copy'); src.write_bytes(b''.join(p.read_bytes() for p in own))
        elif not source: fetch(src)
        if src.is_file():
            with zipfile.ZipFile(src) as z:
                for i in z.infolist():          # only the game's own names, whatever else the file may hold
                    name = Path(i.filename).name
                    if name == 'main_file_cache.dat2' or name.startswith('main_file_cache.idx') and name[19:].isdigit(): (Path(t) / name).write_bytes(z.read(i))
            src = Path(t)
        if not (src / 'main_file_cache.dat2').exists(): raise SystemExit(f'{source}: no main_file_cache.dat2 in it')
        print('writing it anew ..', flush=True); n = convert(src, dest)
    # nothing is cleared here: the scratch folder may be somebody else's too (by default every copy on a machine draws in the one in your home), and what was drawn from another copy of this same revision is the same
    f = config.HERE / 'config.local.json'; d = json.loads(f.read_text(encoding='utf-8-sig')) if f.exists() else {}; old = d.get('cache239', []); d['cache239'] = [dest.as_posix()] + [p for p in ([old] if isinstance(old, str) else old) if p != dest.as_posix()]
    f.write_text(json.dumps(d, indent=1), encoding='utf8'); print(f'{dest}: ready ({n} groups given their whole version). {f.name} names it. Now: osrs.py doctor')
