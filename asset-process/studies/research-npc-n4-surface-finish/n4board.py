"""n4board.py: board layout helpers for N4 (PIL). Pictures are pasted at their native size, never enlarged."""
import math, textwrap
from PIL import Image, ImageDraw
import numpy as np
import n4lib as N

BGC = (24, 23, 22); INK = (235, 232, 225); DIM = (160, 156, 150); REAL_C = (150, 150, 150)
OURS_C = {'Strong': (90, 200, 120), 'Close': (230, 200, 80), 'Usable': (230, 150, 60), 'Clearly below': (230, 80, 70),
          'Rework': (200, 60, 200), 'variant': (90, 170, 240)}


class Board:
    def __init__(self, width, height=12000):
        self.W = width; self.im = Image.new('RGB', (width, height), BGC); self.d = ImageDraw.Draw(self.im); self.y = 30

    def text(self, s, size=24, bold=False, color=INK, x=30, width=None, gap=6):
        f = N.font(size, bold)
        width = width or (self.W - x - 30)
        cw = max(8, int(width / (size * 0.5)))
        for para in s.split('\n'):
            for line in (textwrap.wrap(para, cw) or ['']):
                self.d.text((x, self.y), line, fill=color, font=f); self.y += size + gap
        return self.y

    def h1(self, s):
        self.text(s, 44, True); self.y += 6

    def h2(self, s):
        self.y += 14; self.text(s, 32, True, (250, 210, 120)); self.y += 4

    def grid(self, items, cols, cell, label_h=58, label_size=21):
        """items: list of (image, [label lines], color). image pasted native, centred in cell."""
        x0 = 30; cw, ch = cell
        for i, (im, lines, col) in enumerate(items):
            r, c = divmod(i, cols)
            x = x0 + c * (cw + 10); y = self.y + r * (ch + label_h + 10)
            if im is not None:
                self.im.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
            for j, ln in enumerate(lines):
                self.d.text((x + 4, y + ch + 4 + j * (label_size + 3)), ln, fill=col if j == 0 else DIM,
                            font=N.font(label_size, j == 0))
        rows = math.ceil(len(items) / cols)
        self.y += rows * (ch + label_h + 10) + 10

    def strips(self, metrics, data, order, cols=2, w=None, h=122):
        """dot strips: one row per metric, real subjects grey dots (+ median tick), ours coloured with names."""
        w = w or (self.W - 60 - (cols - 1) * 40) // cols
        for i, (key, title, lo, hi, fmt) in enumerate(metrics):
            r, c = divmod(i, cols)
            x = 30 + c * (w + 40); y = self.y + r * (h + 20)
            self.d.text((x, y), title, fill=INK, font=N.font(20, True))
            ax0, ax1, ay = x + 10, x + w - 10, y + 52
            self.d.line((ax0, ay, ax1, ay), fill=(90, 90, 90), width=2)
            for t in np.linspace(lo, hi, 5):
                tx = ax0 + (t - lo) / (hi - lo) * (ax1 - ax0)
                self.d.line((tx, ay - 4, tx, ay + 4), fill=(90, 90, 90))
                self.d.text((tx - 16, ay + 22), fmt.format(t), fill=DIM, font=N.font(15))
            reals = []
            for k in order:
                v = data[k].get(key) if isinstance(data[k], dict) else None
                if v is None or (isinstance(v, float) and math.isnan(v)): continue
                tx = ax0 + (min(max(v, lo), hi) - lo) / (hi - lo) * (ax1 - ax0)
                if data[k].get('_group') == 'real':
                    reals.append(v); self.d.ellipse((tx - 5, ay - 5, tx + 5, ay + 5), fill=REAL_C)
            if reals:
                med = float(np.median(reals)); tx = ax0 + (min(max(med, lo), hi) - lo) / (hi - lo) * (ax1 - ax0)
                self.d.line((tx, ay - 14, tx, ay + 14), fill=(250, 250, 250), width=3)
                self.d.text((tx + 4, ay - 30), 'real median ' + fmt.format(med), fill=(220, 220, 220), font=N.font(14))
            n = 0
            for k in order:
                if data[k].get('_group') == 'real': continue
                v = data[k].get(key)
                if v is None or (isinstance(v, float) and math.isnan(v)): continue
                tx = ax0 + (min(max(v, lo), hi) - lo) / (hi - lo) * (ax1 - ax0)
                col = OURS_C.get(data[k].get('_verdict'), OURS_C['variant'])
                self.d.polygon([(tx, ay - 9), (tx - 7, ay + 5), (tx + 7, ay + 5)], fill=col)
                self.d.text((tx - 20, ay + 6 + 0 * n), '', fill=col, font=N.font(14))
                n += 1
            legend = '  '.join(f"{data[k]['_short']} " + fmt.format(data[k][key]) for k in order
                               if data[k].get('_group') != 'real' and data[k].get(key) is not None and not (isinstance(data[k].get(key), float) and math.isnan(data[k][key])))
            self.d.text((x + 10, y + 100), legend, fill=(150, 200, 240), font=N.font(15))
        self.y += math.ceil(len(metrics) / cols) * (h + 20) + 10

    def table(self, header, rows, widths, size=18, colors=None):
        x0 = 30
        f = N.font(size); fb = N.font(size, True)
        x = x0
        for hd, w in zip(header, widths):
            self.d.text((x, self.y), hd, fill=(250, 210, 120), font=fb); x += w
        self.y += size + 10
        for i, r in enumerate(rows):
            x = x0
            if i % 2 == 0:
                self.d.rectangle((x0 - 4, self.y - 2, x0 + sum(widths), self.y + size + 4), fill=(34, 33, 31))
            for j, (cell, w) in enumerate(zip(r, widths)):
                col = (colors[i] if colors and j == 0 else INK)
                self.d.text((x, self.y), str(cell), fill=col, font=f); x += w
            self.y += size + 7
        self.y += 10

    def save(self, path):
        self.im.crop((0, 0, self.W, self.y + 30)).save(path)
        return self.im.size[0], self.y + 30
