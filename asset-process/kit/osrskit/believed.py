"""Is a whole encounter BELIEVED: him in his place, as a player stands before him. Six to a sheet, each judged alone, any number of them real (craft/blind.md, "Is the whole of it believed?").

    osrs.py judge believed ROOM LAIR [LAIR@wake ..] [--opus 4] [--fable 4] [--seed 1] [--instead 4130,642]
        LAIR: a folder with an ensemble.json in which he stands ("actors") and a player ("players"); @wake: as the room is after that moment of its "when".
        A sheet: one of ours, or, with --instead, one of these real creatures IN HIS PLACE (never both on one sheet: the place would tell), four real ones hardly anybody names, one real one of the last years.
        ROOM/<code>.png and ROOM/question.txt: nothing else lies there. ROOM-key/believed.json: who stands where, and what to say to each judge
    osrs.py judge believed ROOM --hear FILE      a line "CODE" and under it the judge's reply as it came, one after another; may be done again and again
    osrs.py judge believed ROOM --count          the table: those nobody named, those that were named, by who they are

Read ours against the real ones NOBODY NAMED on the same sheets. A real one that is named gets 80 to 90 and says nothing."""
import json, random, re
from pathlib import Path
from statistics import mean
# middle tile, storey, npc: looked at one by one on 24 December 2026. Named by none, or by few, of the judges
LITTLE = {'Chronozon': (3087, 9937, 0, 4987), 'Bouncer': (2601, 3162, 0, 1224), 'Agrith-Naar': (2723, 4900, 2, 911), 'Deranged archaeologist': (3683, 3707, 0, 7806), 'Thermonuclear smoke devil': (2364, 9448, 0, 499), 'Penance Queen': (1886, 5471, 0, 5775), 'Chaos Elemental': (3266, 3921, 0, 2054)}
NEW = {'Vardorvis': (1129, 3419, 0, 12223), 'Phantom Muspah': (2846, 4255, 0, 12077), 'Ba-Ba': (3808, 5408, 0, 11778), 'Kephri': (3551, 5408, 0, 11719), 'Yama': (1503, 10075, 0, 14176)}
QUESTION = """The picture shows six bosses, numbered 1 to 6, each in his place, from two cameras, a player before him. All six are drawn by the same client of Old School RuneScape in the same light. Some of them are Jagex's own and are, or once were, in the game: famous ones, or ones from some quest or corner that hardly anybody remembers. Some were never in the game: other people made them, body and place, to look as if they were. There may be any number of either, from none to six.

Take each by itself. First say his name if you know it, else "no". Then say how sure you are that this boss in this place is really from the game: 0 (certainly made by others) to 100 (certainly Jagex's), 50 if you cannot tell. Then what decided it, in at most twelve words: something one can see in the picture, not that you know or do not know him.

Answer in exactly this form and nothing else:
1: <name or no> | <0 to 100> | <what decided it>
2: ..
3: ..
4: ..
5: ..
6: ..
Look at the one picture as often as you like; apart from this text and the picture open no file, use no other tool, search nothing.
"""


def scene(lair, npc=None):
    """The ensemble.json to draw: of LAIR, or LAIR@MOMENT with the room as it is after that moment; npc: a real creature where he stands. Every path in it made whole."""
    import fnmatch
    from . import config
    from .asset import Asset, game
    folder, _, moment = str(lair).partition('@'); D = Path(folder).resolve(); e = json.loads((D / 'ensemble.json').read_text(encoding='utf8')); last = {}
    if moment and moment not in e.get('when', {}): raise SystemExit(f'{folder}: "when" has no {moment!r}, only {", ".join(e.get("when", {})) or "nothing"}')
    for row in sorted(e.get('when', {}).get(moment, []), key=lambda r: r[0]): last[row[1]] = row[2]
    for p in e['pieces']:
        if isinstance(p['use'], int): continue
        for what, s in last.items():
            if fnmatch.fnmatch(p['use'], what) or fnmatch.fnmatch(Path(p['use']).name, what): p.pop('state', None); p.update({'state': s} if s else {})
        p['use'] = str((D / p['use']).resolve())
    if not e.get('actors') or not e.get('players'): raise SystemExit(f'{folder}: nobody stands in it: "actors" and "players" in ensemble.json')
    a = e['actors'][0]; a['use'] = a['use'] if isinstance(a['use'], int) else str((D / a['use']).resolve())
    if npc:
        n = game().npc(npc); own = Asset(a['use']).d['size'] if isinstance(a['use'], str) else game().npc(a['use'])['size']; a.update(use=npc, at=[q + (own - n['size']) // 2 for q in a['at']], clip=n['animations'][0])
    e.update(actors=[a], players=e['players'][:1], effects=[], when={}, land=str((D / e['land']).resolve()) if e.get('land') else None); e = {k: v for k, v in e.items() if v is not None}
    f = config.path('scratch') / 'believed' / re.sub(r'\W+', '-', f'{D.parent.name}-{D.name}-{moment}-{npc or "own"}'); f.mkdir(parents=True, exist_ok=True); (f / 'ensemble.json').write_text(json.dumps(e), encoding='utf8'); return str(f)


def deal(room, lairs, opus=4, fable=4, seed=1, instead=()):
    from PIL import Image, ImageDraw, ImageFont
    from . import kinds
    r = Path(room).resolve(); k = r.with_name(r.name + '-key'); r.mkdir(parents=True, exist_ok=True); k.mkdir(parents=True, exist_ok=True); book = k / 'believed.json'; B = json.loads(book.read_text(encoding='utf8')) if book.exists() else {}; N = random.Random(f'{seed} {len(B)}'); (r / 'question.txt').write_text(QUESTION, encoding='utf8')
    mine = {f'ours: {q}': scene(q) for q in lairs} if not instead else {f'instead: {n} in {q}': scene(q, n) for q in lairs for n in instead}; every = {**{n: list(v) for n, v in {**LITTLE, **NEW}.items()}, **mine}; pics = {}
    def pic(n):
        if n not in pics: a, b = kinds.fight(every[n]); w, h = a.size; c = Image.new('RGB', (w, 2 * h + 4)); c.paste(a, (0, 0)); c.paste(b, (0, h + 4)); pics[n] = c.resize((540, round(540 / w * (2 * h + 4))), Image.LANCZOS)
        return pics[n]
    def bag(names):          # every one of them comes before any comes again
        pool = []
        def take(n):
            out = []
            while len(out) < n:
                if not any(x not in out for x in pool): pool.extend(N.sample(list(names), len(names)))
                x = next(x for x in pool if x not in out); pool.remove(x); out.append(x)
            return out
        return take
    a, b, c = bag(mine), bag(LITTLE), bag(NEW); font = ImageFont.load_default(24)
    for model in ['opus'] * opus + ['fable'] * fable:
        L = a(1) + b(4) + c(1); N.shuffle(L); w, h = pic(L[0]).size; im = Image.new('RGB', (3 * w + 12, 2 * (h + 36)), (24, 25, 29)); d = ImageDraw.Draw(im)
        for i, n in enumerate(L): x, y = i % 3 * (w + 6), i // 3 * (h + 36); im.paste(pic(n), (x, y + 34)); d.text((x + w // 2, y + 3), str(i + 1), font=font, fill=(255, 255, 255))
        while (code := ''.join(N.choice('bcdfghjklmnpqrstvwxyz') for _ in range(5))) in B: pass
        im.save(r / f'{code}.png'); B[code] = dict(model=model, places=L, say=f'Read {(r / "question.txt").as_posix()} and do what it says for this picture: {(r / (code + ".png")).as_posix()}'); print(code, model)
    book.write_text(json.dumps(B, indent=1), encoding='utf8'); print(f'{book}: who stands where, and the words for every judge ("say"). Never show a judge that folder, nor a room whose path says anything')


LINE = re.compile(r'^\W*(\d)\W*:\W*(.*?)\s*\|\s*(\d+)\s*\|\s*(.*)$', re.M)


def hear(room, file):
    k = Path(room).resolve(); k = k.with_name(k.name + '-key') / 'believed.json'; B = json.loads(k.read_text(encoding='utf8')); text = Path(file).read_text(encoding='utf8'); at = [m for m in re.finditer(r'^\s*([a-z]{5})\s*$', text, re.M)]; bad = 0
    for m, n in zip(at, at[1:] + [None]):
        c = m[1]; rows = LINE.findall(text[m.end():n.start() if n else None])
        if c not in B: print(c, 'was never dealt'); bad = 1; continue
        if sorted(int(q[0]) for q in rows) != list(range(1, len(B[c]['places']) + 1)) or any(int(q[2]) > 100 for q in rows): print(c, f'not counted: {len(rows)} lines that can be read, six are needed'); bad = 1; continue
        B[c]['answer'] = [[int(i), '' if name.strip('*" ').lower() in ('no', '') else name, int(s), why.strip()] for i, name, s, why in rows]
    k.write_text(json.dumps(B, indent=1), encoding='utf8'); print(sum('answer' in b for b in B.values()), 'of', len(B), 'have answered'); return bad


def count(room):
    k = Path(room).resolve(); B = json.loads((k.with_name(k.name + '-key') / 'believed.json').read_text(encoding='utf8')); D = {}
    for b in B.values():
        for i, name, s, why in b.get('answer', []): D.setdefault(b['places'][i - 1], []).append((name, s, why, b['model']))
    kind = lambda n: 'ours' if n.startswith('ours: ') else 'a real one in his place' if n.startswith('instead: ') else 'real, hardly known' if n in LITTLE else 'real, of the last years'; f = lambda L: f'{mean(L):.0f}' if L else '-'
    print(f'{"who":46}{"judged":>7}{"named":>7}{"when named":>12}{"when not":>10}{"opus":>6}{"fable":>6}   50 or more, of those not named')
    def line(n, L): u = [q for q in L if not q[0]]; print(f'{n[-46:]:46}{len(L):7}{len(L) - len(u):7}{f([q[1] for q in L if q[0]]):>12}{f([q[1] for q in u]):>10}{f([q[1] for q in u if q[3] == "opus"]):>6}{f([q[1] for q in u if q[3] == "fable"]):>6}   {sum(q[1] >= 50 for q in u)} of {len(u)}')
    for g in ('ours', 'a real one in his place', 'real, hardly known', 'real, of the last years'):
        N = sorted(n for n in D if kind(n) == g); [line(n, D[n]) for n in N]
        if N: line('ALL ' + g, [q for n in N for q in D[n]]); print()
    for n in sorted(D):
        if kind(n) in ('ours', 'a real one in his place'): print(n); [print(f'   {m} {s}{" (" + name + ")" if name else ""}: {why}') for name, s, why, m in D[n]]


def main(a):
    from .options import split
    a, o = split(a, ('opus', 'fable', 'seed', 'instead', 'hear'), ('count',))
    if not a: print(__doc__); return
    if 'hear' in o: return hear(a[0], o['hear'])
    if 'count' in o: return count(a[0])
    if len(a) < 2: print(__doc__); return
    deal(a[0], a[1:], int(o.get('opus', 4)), int(o.get('fable', 4)), int(o.get('seed', 1)), [int(n) for n in str(o.get('instead', '')).split(',') if n])
