"""build_blind.py: the sealed 16-card blind calibration pack (UNTESTED).
16 candidates = our 14 owner-graded bosses + 2 real Jagex ringers (Branda 12596, Araxxor 13668), in a seeded random order.
Each card: 'Candidate NN' and three native tiles (550 px hero 3/4 | 600 px head/chest | 1x Fortis gameplay), then the
4-boss real anchor strip (Vorkath, Yama, Tekton, Sol Heredit: hero at 450 px native and a 450 px window of the native
600 px close-up). No file names, labels or metric text on any card. Every tile is pasted 1:1 (no resampling).
Key: blind_pack/SEALED_KEY.json (judges must not open it before their score sheet is saved).
usage: python -I -B build_blind.py [seed]"""
import sys, json, random, hashlib
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import q1lib as Q

N = Q.R / 'native'; OUT = Q.HERE / 'blind_pack'; OUT.mkdir(exist_ok=True)
BG = (24, 24, 26); INK = (236, 236, 236); INK2 = (160, 166, 172)
RINGERS = ['branda', 'araxxor']


def card(key, idx):
    W = 1880; H = 60 + 600 + 34 + 44 + 450 + 8 + 450 + 24
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.text((20, 14), f'Candidate {idx:02d}', fill=INK, font=Q.font(30, True))
    y = 60
    for i, v in enumerate(('hero550', 'head600', 'onex')):
        im.paste(Image.open(N / f'{key}-{v}.png').convert('RGB'), (20 + i * 620, y))
    y += 600 + 6
    for i, t in enumerate(('550 px hero 3/4', '600 px head / chest', '1x Fortis gameplay')):
        d.text((20 + i * 620, y), t, fill=INK2, font=Q.font(18))
    y += 28 + 10
    d.text((20, y), 'Real Jagex anchors (not candidates)', fill=INK2, font=Q.font(20, True))
    y += 34
    for i, a in enumerate(Q.ANCHORS):
        x = 20 + i * 463
        im.paste(Image.open(N / f'{a}-anchor450.png').convert('RGB'), (x, y))
        h = Image.open(N / f'{a}-head600.png').convert('RGB').crop((75, 40, 525, 490))       # a 450 window, not a resample
        im.paste(h, (x, y + 458))
    return im


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 3517
    keys = list(Q.OURS) + RINGERS
    rng = random.Random(seed); rng.shuffle(keys)
    key = {}
    for i, k in enumerate(keys, 1):
        p = OUT / f'candidate-{i:02d}.png'; card(k, i).save(p, optimize=True)
        s = Q.SUBJ[k]
        key[f'candidate-{i:02d}'] = dict(subject=k, label=s['label'], group=s['group'], verdict=s['verdict'], tier=s['tier'],
                                         sitting=s.get('sitting', 'real Jagex (rev 239 cache)'), note=s.get('note', ''),
                                         sha256=hashlib.sha256(p.read_bytes()).hexdigest()[:16])
    (OUT / 'SEALED_KEY.json').write_text(json.dumps(dict(
        seed=seed, tiers='Real/Strong 3, Close 2, Usable 1, Clearly below 0, Rework -1',
        warning='SEALED: open only after your score sheet is saved; score with score_blind.py', key=key), indent=1))
    print('wrote', len(keys), 'cards to', OUT)


if __name__ == '__main__':
    main()
