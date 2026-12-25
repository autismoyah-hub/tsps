"""Item definitions (config archive 2, group 10): a complete decoder, a port of the client's rust-client/src/item.rs
`Definition::decode_mode(local)`. Field names are itemcodec's, so decode() -> edit -> itemcodec.encode() works.

resolve(records) follows notes, bought and placeholder links the way the client does (derive)."""
import copy
from .itemcodec import DEFAULT


class _R:
    def __init__(self, b): self.b, self.p = bytes(b), 0
    def u(self, n):
        if self.p + n > len(self.b): raise ValueError('item record truncated')
        v = int.from_bytes(self.b[self.p:self.p + n], 'big'); self.p += n; return v
    def i(self, n):
        v = self.u(n); return v - (1 << 8 * n) if v >> (8 * n - 1) else v
    def s(self):
        e = self.b.index(b'\0', self.p); t = self.b[self.p:e].decode('cp1252', 'replace'); self.p = e + 1; return t


def decode(data):
    d = copy.deepcopy(DEFAULT); d['counts'] = [[0, 0] for _ in range(10)]; r = _R(data)
    while True:
        op = r.u(1)
        if op == 0: break
        elif op == 1: d['model'] = r.u(2)
        elif op == 2: d['name'] = r.s()
        elif op == 3: d['examine'] = r.s()
        elif op == 4: d['zoom'] = r.u(2)
        elif op in (5, 6): d['angles'][op - 5] = r.u(2)
        elif op in (7, 8): d['offset'][op - 7] = r.i(2)
        elif op == 9: r.s()
        elif op == 11: d['stackable'] = 1
        elif op == 12: d['price'] = r.i(4)
        elif op in (13, 14): d['wear_positions'][op - 13] = r.u(1)
        elif op == 15: d['tradeable'] = False
        elif op == 16: d['members'] = True
        elif op in (23, 25, 45, 48):
            g = int(op in (25, 48)); d['wear_models'][g][0] = r.i(4) if op > 40 else r.u(2); d['wear_offset'][g] = r.u(1)
        elif op in (24, 26, 78, 79): g, n = {24: (0, 1), 26: (1, 1), 78: (0, 2), 79: (1, 2)}[op]; d['wear_models'][g][n] = r.u(2)
        elif op in (46, 47, 49, 50): g, n = {46: (0, 1), 47: (0, 2), 49: (1, 1), 50: (1, 2)}[op]; d['wear_models'][g][n] = r.i(4)
        elif op == 27: d['wear_positions'][2] = r.u(1)
        elif 30 <= op <= 34:
            t = r.s()
            if t.lower() != 'hidden':
                d['ground_operations'] = [g for g in d['ground_operations'] if g['index'] != op - 30] + [dict(index=op - 30, sub=None, condition=None, text=t)]
        elif 35 <= op <= 39: d['inventory_operations'][op - 35] = r.s()
        elif op in (40, 41): d['recolor' if op == 40 else 'retexture'] = [[r.u(2), r.u(2)] for _ in range(r.u(1))]
        elif op == 42: d['shift_click'] = r.i(1)
        elif op == 43:
            p = r.u(1)
            if p < 5 and d['sub_operations'][p] is None: d['sub_operations'][p] = [None] * 20
            while True:
                n = r.u(1)
                if n == 0: break
                t = r.s()
                if p < 5 and n <= 20: d['sub_operations'][p][n - 1] = t
        elif op == 44: d['model'] = r.i(4)
        elif 51 <= op <= 54: d['head_models'][(op - 51) // 2][(op - 51) % 2] = r.i(4)
        elif op == 65: d['stockmarket'] = d['searchable'] = True
        elif op == 75: d['weight'] = r.i(2)
        elif 90 <= op <= 93: g, n = {90: (0, 0), 91: (1, 0), 92: (0, 1), 93: (1, 1)}[op]; d['head_models'][g][n] = r.u(2)
        elif op == 94: d['category'] = r.u(2)
        elif op == 95: d['angles'][2] = r.u(2)
        elif op in (97, 98): d['note'][op - 97] = r.u(2)
        elif 100 <= op <= 109: d['counts'][op - 100] = [r.u(2), r.u(2)]
        elif 110 <= op <= 112: d['scale'][op - 110] = r.u(2)
        elif op == 113: d['ambient'] = r.i(1)
        elif op == 114: d['contrast'] = r.i(1) * 5
        elif op == 115: d['team'] = r.u(1)
        elif op in (139, 140): d['bought'][op - 139] = r.u(2)
        elif op in (148, 149): d['placeholder'][op - 148] = r.u(2)
        elif op == 160: d['stackable'] = 2
        elif op == 200:
            for _ in range(r.u(1)): r.u(2)
        elif 201 <= op <= 203: r.u(4)
        elif op in (204, 205, 207, 209, 210, 211): r.u(2)
        elif op == 206: d['tradeable'] = False
        elif op in (208, 212): r.u(1)
        elif op == 249:
            have = {k for k, _, _ in d['params']}
            for _ in range(r.u(1)):
                kind, key = r.u(1), r.u(3); v = ('string', r.s()) if kind == 1 else ('long', r.i(8)) if kind == 2 else ('int', r.i(4))
                if key not in have: have.add(key); d['params'].append([key, *v])
        # any other code carries no data for this client (item.rs: `_ => {}`)
    if d['stackable'] == 1: d['weight'] = 0
    d['trailing'] = r.b[r.p:].hex()
    return d


def resolve(raw, i, _seen=()):
    """raw: {id: record bytes}. The definition the client ends up with: notes, bought items and placeholders filled in."""
    d = decode(raw[i])
    kind = next((k for k in ('note', 'bought', 'placeholder') if d[k][1] != -1), None)
    if kind is None or i in _seen: return d
    base, tpl = (resolve(raw, d[kind][n], _seen + (i,)) for n in (0, 1))
    for k in ('model', 'zoom', 'angles', 'offset'): d[k] = tpl[k]
    for k in ('recolor', 'retexture'): d[k] = (base if kind == 'bought' else tpl)[k]
    d['name'] = base['name']
    if kind == 'bought':
        for k in ('examine', 'members', 'stackable', 'category', 'wear_positions', 'wear_models', 'head_models', 'team', 'weight'): d[k] = base[k]
    return d
