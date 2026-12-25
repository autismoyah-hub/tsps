"""The desk work of a blind test (craft/blind.md): copies of the sheets under names that say nothing, the key kept in another folder, the answers in one table. Asking is yours: a fresh agent for every line of tasks.md.

    osrs.py judge deal ROOM SHEET SHEET ... [--models opus,fable] [--what "frozen"]      SHEET: OUT.png of any `lineup` (OUT.key.json beside it), OUT-walk.png, or a folder of them
        ROOM/<code>.png        one copy a judge, nothing else lies there
        ROOM-key/tasks.md      for every judge the model and the words to give it, whole; the same as tasks.json. ROOM-key/book.csv: which code is which sheet. Never show a judge this folder
    osrs.py judge answer ROOM "kfmtw | 3 | 55 | hind knee turns inside out" ...        or a FILE of such lines; or CODE and the judge's whole reply (PICK: .. SURE: .. WHY: ..). A sheet of twelve: "kfmtw | 2,5,7,11 | | .."
    osrs.py judge believed ROOM LAIR ..            another question with sheets of its own: is a whole encounter, him in his place, believed to be from the game (osrskit/believed.py)
    osrs.py judge count ROOM                       found n of m, by model, beside the real one in the same place; whom they picked instead; who has not answered. Writes ROOM-key/judges.csv

Deal again into the same ROOM for the next round: codes are never used twice. An answer to a code nobody dealt, a place that is not on the sheet, a second answer (--again replaces it) are refused, not counted."""
import csv, json, random, re
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image

BOOK = ('code', 'what', 'asked', 'model', 'sheet', 'ours', 'places')
STILL = """The picture you were given shows {n} {things}, numbered 1 to {n}. All but one were made by Jagex for Old School RuneScape, one was not. All are drawn by the same game client in the same light. Which one is not by Jagex, how sure are you, and what gives it away?

Never answer from recognising something or its name. Look at the picture once or as often as you like; apart from this text and the one picture open no file, use no other tool, search nothing.

Answer in exactly this form and nothing else:
PICK: <1 to {n}>
SURE: <0 to 100; {luck} is a pure guess>
WHY: <one or two sentences: the PLACE that gives it away>"""
KEEP = """The picture you were given shows {n} game creatures, numbered 1 to {n}. Which four of them could you still describe to a friend in a week? Describe each in five words. Apart from this text and the one picture open no file, use no other tool, search nothing.

Answer in exactly this form and nothing else:
PICK: <four numbers with commas>
WHY: <the five words for each>"""
THINGS = dict(standing='game creatures', lair='places where a boss is fought', fight='bosses, each in the place where he is fought', pet='pets that follow a player', room='rooms', icon='item icons', worn='people in armour', held='people with something in the hand', head='talking heads', person='people', thing='objects', effect='effects', panel='panels of an interface')


def key_of(sheet):
    """(the picture, its answer file, what is asked)"""
    p = Path(sheet); p = p if p.suffix == '.png' else p.with_name(p.name + '.png'); base = p.with_suffix('').name; k = p.with_name(base + '.key.json'); walk = not k.exists() and base.endswith('-walk')
    if walk: k = p.with_name(base.removesuffix('-walk') + '.key.json')
    if not p.is_file() or not k.is_file(): raise SystemExit(f'{sheet}: ' + ('no such picture' if not p.is_file() else f'no answer file {k.name} beside it: only sheets drawn by `lineup` can be dealt'))
    d = json.loads(k.read_text(encoding='utf8')); asked = 'memory' if isinstance(d['ours'], list) else 'walk' if walk else d.get('kind') or d.get('shown') or 'standing'; return p, d, asked


def question(asked, n):
    from .moments import DOES, question as moving
    if asked == 'memory': return KEEP.format(n=n)
    if asked == 'walk': return STILL.format(n=n, things='creatures, each a strip of one walk from left to right,', luck=round(100 / n)).replace('Which one is not by Jagex', 'Whose WALK is not by Jagex').replace('were made by', 'were animated by')
    if asked in DOES: return moving(asked)
    return STILL.format(n=n, things=THINGS.get(asked, 'game creatures'), luck=round(100 / n))


def folders(room):
    r = Path(room).resolve(); k = r.with_name(r.name + '-key'); return r, k


def table(p): return list(csv.DictReader(p.open(encoding='utf8', newline=''))) if p.exists() else []


def write(p, rows, names):
    with p.open('w', encoding='utf8', newline='') as f: w = csv.DictWriter(f, names, extrasaction='ignore'); w.writeheader(); w.writerows(rows)


def deal(room, sheets, models=('opus', 'fable'), what=''):
    r, k = folders(room); S = [q for s in sheets for q in (sorted(x.with_name(x.name.removesuffix('.key.json') + '.png') for x in Path(s).glob('*.key.json')) if Path(s).is_dir() else [s])]; L = [key_of(s) for s in S]          # all of them looked at before one is dealt
    if not L: raise SystemExit('no sheets: `osrs.py lineup FOLDER OUT --seed 1` draws one')
    if r.exists() and any(p.suffix != '.png' for p in r.iterdir()): raise SystemExit(f'{r} holds more than pictures: a judge would see it. Name a new folder')
    r.mkdir(parents=True, exist_ok=True); k.mkdir(exist_ok=True); book = table(k / 'book.csv'); used = {b['code'] for b in book}; new, R = [], random.SystemRandom(); jobs = [(q, m) for q in L for m in models]; R.shuffle(jobs)
    for (p, d, asked), m in jobs:
        while (c := ''.join(R.choice('bcdfghjkmnpqrstvwxz') for _ in range(5))) in used: pass
        used.add(c); im = Image.open(p).convert('RGB'); bare = Image.new('RGB', im.size); bare.paste(im); bare.save(r / f'{c}.png')          # its own copy, and nothing written into the file
        name = d['asset'] if isinstance(d['asset'], str) else ', '.join(d['asset']); control = any(str(q).startswith('CONTROL') for q in d['places']); nobody = d['ours'] is None
        new.append(dict(code=c, what=' '.join(filter(None, (name, what))) + (', a real one in its place' if control else ', only real ones' if nobody else ''), asked=asked, model=m, sheet=p.as_posix(), ours=json.dumps(d['ours']), places=json.dumps(d['places'])))
    write(k / 'book.csv', book + new, BOOK); tasks = [dict(code=b['code'], model=b['model'], picture=(r / f'{b["code"]}.png').as_posix(), ask=f'Read the picture {(r / (b["code"] + ".png")).as_posix()} and nothing else.\n\n' + question(b['asked'], len(json.loads(b['places'])))) for b in new]
    (k / 'tasks.json').write_text(json.dumps(tasks, indent=1), encoding='utf8'); (k / 'tasks.md').write_text('\n\n'.join(f'## {t["code"]}, {t["model"]}\n\n{t["ask"]}' for t in tasks) + '\n', encoding='utf8')
    lost = [t['picture'] for t in tasks if not Path(t['picture']).stat().st_size]; print(f'{len(tasks)} judges, {len(L)} sheets: {k / "tasks.md"}' + (f'; EMPTY {lost}' if lost else '')); return tasks


def heard(text, codes):
    """[(code, [places], sure, why)] out of lines "code | 3 | 55 | why", or a code followed by a reply in the form that was asked for."""
    out = []; parts = re.split(r'(?m)^[#\s"\'`*]*([a-z]{5})\b(?=\s*(?:[|,:]|$))', text)
    for c, t in zip(parts[1::2], parts[2::2]):
        f = lambda n: (re.search(rf'(?mi)^\W*{n}\W*[:=]\s*(.+?)\s*$', t) or [None, ''])[1]
        if f('PICK'): pick, sure, why = f('PICK'), f('SURE'), f('WHY')
        else: pick, sure, why = ([q.strip(' "\n') for q in t.strip().lstrip('|,:').split('|', 2)] + ['', ''])[:3]
        s = re.search(r'\d+', sure); out.append((c, [int(q) for q in re.findall(r'\d+', pick)], int(s[0]) if s else '', re.sub(r'\s+', ' ', why)))
    return out


def answer(room, said, again=False):
    r, k = folders(room); book = {b['code']: b for b in table(k / 'book.csv')}; A = {a['code']: a for a in table(k / 'answers.csv')}; no = []; n = 0
    text = '\n'.join(Path(s).read_text(encoding='utf8') if len(s) < 260 and '|' not in s and '\n' not in s and Path(s).is_file() else s for s in said); got = heard(text, book)
    if not got: raise SystemExit('no answer in that: "CODE | place | sure | why"')
    for c, pick, sure, why in got:
        b = book.get(c); most = len(json.loads(b['places'])) if b else 0; many = b and b['asked'] == 'memory'
        if b is None: no.append(f'{c}: nobody was given that')
        elif c in A and not again: no.append(f'{c} has answered already (--again replaces it)')
        elif not pick or any(not 1 <= q <= most for q in pick) or len(pick) != 1 and not many: no.append(f'{c}: "{pick}" is not {"some" if many else "one"} of 1 to {most}')
        else: A[c] = dict(code=c, picked=','.join(map(str, pick)), sure=sure, why=why); n += 1
    write(k / 'answers.csv', A.values(), ('code', 'picked', 'sure', 'why')); print(f'{n} taken down, {len(A)} of {len(book)} in all'); [print('NOT TAKEN  ' + q) for q in no]; return no


def count(room):
    r, k = folders(room); book = table(k / 'book.csv'); A = {a['code']: a for a in table(k / 'answers.csv')}; T = defaultdict(list); rows = []
    for b in book:
        a = A.get(b['code']); ours = json.loads(b['ours']); P = json.loads(b['places']); ours = ours if isinstance(ours, list) else [ours]; pick = [int(q) for q in a['picked'].split(',')] if a else []; hit = len(set(ours) & set(pick)) if a else ''
        rows.append(dict(b, places=' / '.join(map(str, P)), ours=','.join(map(str, ours)), picked=a['picked'] if a else '', found=hit, sure=a['sure'] if a else '', who=' / '.join(str(P[q - 1]) for q in pick), why=a['why'] if a else '')); a and T[b['what'], b['asked']].append(rows[-1])
    write(k / 'judges.csv', rows, ('code', 'what', 'asked', 'model', 'sheet', 'ours', 'places', 'picked', 'found', 'sure', 'who', 'why')); o = ['| What | Asked | Found | By model | Sure when right | Picked instead |', '| --- | --- | --- | --- | --- | --- |']
    for (w, q), L in sorted(T.items()):
        many = q == 'memory'; none = w.endswith(', only real ones'); by = {m: [x for x in L if x['model'] == m] for m in dict.fromkeys(x['model'] for x in L)}; n = lambda X: sum(bool(x['found']) for x in X); S = [int(x['sure']) for x in L if x['found'] and str(x['sure']).isdigit()]; other = Counter(v for x in L for v in x['who'].split(' / ') if not v.startswith(('OURS', 'CONTROL')))
        o.append(f'| {w} | {q} | ' + ('nobody to find' if none else f'**{n(L)} of {len(L)}**' + (' kept in mind' if many else '')) + ' | ' + ', '.join(f'{m} {n(X)} of {len(X)}' for m, X in by.items()) + f' | {round(sum(S) / len(S)) if S else ""} | ' + ', '.join(f'{v} {c}' for v, c in other.most_common(5)) + ' |')
    wait = [b['code'] for b in book if b['code'] not in A]; o += [''] + ([f'NOT ANSWERED ({len(wait)}): {", ".join(wait)}'] if wait else []) + ['Chance is 1 in 4. Under eight sheets only "none" or "all" says anything; read the difference to the real one in the same places (craft/blind.md).']; t = '\n'.join(o); (k / 'count.md').write_text(t + '\n', encoding='utf8'); print(t); return rows


def main(a):
    from .options import split
    if a and a[0] == 'believed': from . import believed; return believed.main(a[1:])
    a, o = split(a, ('models', 'what'), ('again',))
    if len(a) < 2 or a[0] not in ('deal', 'answer', 'count'): print(__doc__); return
    if a[0] == 'deal': deal(a[1], a[2:], tuple(o.get('models', 'opus,fable').split(',')), o.get('what', ''))
    elif a[0] == 'answer': return int(bool(answer(a[1], a[2:], 'again' in o)))
    else: count(a[1])
