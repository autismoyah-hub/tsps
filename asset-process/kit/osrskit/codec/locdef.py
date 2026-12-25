"""Object (scenery) definitions: archive 2, group 6. Reader from research-rooms/rlib.py; lighting, recolour, merge-normals
and contour fields kept as well. `ambient` and `contrast` are the stored signed bytes (the client uses 64 + ambient and
768 + 25 * contrast, light from the side)."""


class Rd:
    def __init__(self, d): self.d, self.p = d, 0
    def u8(self): self.p += 1; return self.d[self.p - 1]
    def i8(self): v = self.u8(); return v - 256 if v > 127 else v
    def u16(self): self.p += 2; return int.from_bytes(self.d[self.p - 2:self.p], 'big')
    def s16(self): v = self.u16(); return v - 65536 if v > 32767 else v
    def u24(self): self.p += 3; return int.from_bytes(self.d[self.p - 3:self.p], 'big')
    def u32(self): self.p += 4; return int.from_bytes(self.d[self.p - 4:self.p], 'big')
    def string(self):
        n = self.d.index(0, self.p); v = self.d[self.p:n].decode('cp1252', 'replace'); self.p = n + 1; return v


def decode(data):
    d = dict(name='null', models=[], shapes=None, size=[1, 1], interact=2, solid=False, interactive=255, ops=[],
             scale=[128, 128, 128], offset=[0, 0, 0], anim=None, transforms=None, decor=16, map_scene=None, ambient=0, contrast=0, recolor=[], retexture=[], merge_normals=False, contour=-1, mirror=False)
    r = Rd(data)
    while True:
        op = r.u8()
        if op == 0: break
        elif op == 2: d['name'] = r.string()
        elif op in (1, 5):
            n = r.u8(); ms = []; sh = [] if op == 1 else None
            for _ in range(n):
                ms.append(r.u16())
                if sh is not None: sh.append(r.u8())
            if n and not d['models']: d['models'], d['shapes'] = ms, sh
        elif op in (6, 7):
            n = r.u8(); ms = []; sh = [] if op == 6 else None
            for _ in range(n):
                ms.append(r.u32())
                if sh is not None: sh.append(r.u8())
            if n and not d['models']: d['models'], d['shapes'] = ms, sh
        elif op == 14: d['size'][0] = r.u8()
        elif op == 15: d['size'][1] = r.u8()
        elif op == 17: d['interact'] = 0
        elif op == 18: pass
        elif op == 19: d['interactive'] = r.u8()
        elif op in (21, 22, 23, 27, 62, 64, 73, 74, 89, 90):
            if op == 27: d['interact'] = 1
            if op == 74: d['solid'] = True
            if op == 22: d['merge_normals'] = True
            if op == 21: d['contour'] = 0
            if op == 62: d['mirror'] = True
        elif op == 24:
            v = r.u16(); d['anim'] = None if v == 65535 else v
        elif op == 28: d['decor'] = r.u8()
        elif op == 29: d['ambient'] = r.i8()
        elif op == 39: d['contrast'] = r.i8()
        elif 30 <= op <= 34:
            t = r.string()
            if t.lower() != 'hidden': d['ops'].append(t)
        elif op == 100:
            r.u8(); r.u8(); d['ops'].append(r.string())
        elif op in (101, 102):
            r.u8(); r.u16(); r.u16()
            if op == 102: r.u16()
            r.u32(); r.u32(); d['ops'].append(r.string())
        elif op in (40, 41):
            d['recolor' if op == 40 else 'retexture'] = [[r.u16(), r.u16()] for _ in range(r.u8())]
        elif op == 61: r.u16()
        elif 65 <= op <= 67: d['scale'][op - 65] = r.u16()
        elif op == 68: d['map_scene'] = r.u16()
        elif op == 69: r.u8()
        elif 70 <= op <= 72: d['offset'][op - 70] = r.s16()
        elif op == 75: r.u8()
        elif op in (77, 92):
            r.u16(); r.u16()
            if op == 92: r.u16()
            n = r.u8(); d['transforms'] = [r.u16() for _ in range(n + 1)]
        elif op == 78: r.u16(); r.u8(); r.u8()
        elif op == 79:
            r.u16(); r.u16(); r.u8(); r.u8(); n = r.u8(); r.p += 2 * n
        elif op == 81: d['contour'] = r.u8() * 256
        elif op == 82: r.u16()
        elif op == 91: r.u8()
        elif op == 93: r.u8(); r.u16(); r.u8(); r.u16()
        elif op in (95, 96): r.u8()
        elif op == 249:
            for _ in range(r.u8()):
                k = r.u8(); r.u24()
                if k == 1: r.string()
                elif k == 2: r.p += 8
                else: r.u32()
        else:
            pass
    return d
