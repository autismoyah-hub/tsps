"""The desk work of a blind test (craft/blind.md): copies of the sheets under names that say nothing, the key kept in another folder, the answers in one table. Asking is yours: a fresh agent for every line of tasks.md.

    osrs.py judge deal ROOM SHEET SHEET ... [--models opus,fable] [--what "frozen"]      SHEET: OUT.png of any `lineup` (OUT.key.json beside it), OUT-walk.png, or a folder of them
        ROOM/<code>.png        one copy a judge, nothing else lies there
        ROOM-key/tasks.md      for every judge the model and the words to give it, whole; the same as tasks.json. ROOM-key/book.csv: which code is which sheet. Never show a judge this folder
    osrs.py judge answer ROOM "kfmtw | 3 | 55 | hind knee turns inside out" ...        or a FILE of such lines; or CODE and the judge's whole reply (PICK: .. SURE: .. WHY: ..). A sheet of twelve: "kfmtw | 2,5,7,11 | | .."
        PAIRS (OUT of `osrs.py pair`, the way that sees; or OUT-1.png, OUT-2.png): several to a judge, each pair once and one way round, and among them one spoilt CHECK that the kit makes and adds itself.
        --judges 8 for each pair and model; asked of Opus alone unless --models says otherwise. One task is one judge: `code` names him, `pictures` are his
    osrs.py judge believed ROOM LAIR ..            another question with sheets of its own: is a whole encounter, him in his place, believed to be from the game (osrskit/believed.py)
    osrs.py judge count ROOM                       found n of m, by model, beside the real one in the same place; whom they picked instead; who has not answered. Writes ROOM-key/judges.csv
                                                   of pairs: how often A was taken, above and below, and whether the checks were found. Not found: the round is void

Deal again into the same ROOM for the next round: codes are never used twice. An answer to a code nobody dealt, a place that is not on the sheet, a second answer (--again replaces it) are refused, not counted."""
import csv, json, random, re
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image

BOOK = ('code', 'what', 'asked', 'model', 'sheet', 'ours', 'places', 'judge')          # judge: who sees it; of a single sheet the same as its code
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
    if not p.is_file() and not k.is_file() and p.with_name(f'{base}-1.key.json').is_file(): raise SystemExit(f'{sheet} is a pair: name it without .png, or both {base}-1.png and {base}-2.png')
    if not p.is_file() or not k.is_file(): raise SystemExit(f'{sheet}: ' + ('no such picture' if not p.is_file() else f'no answer file {k.name} beside it: only sheets drawn by `lineup` or `pair` can be dealt'))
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


def named(s):
    """The sheets one argument means: a folder of them, both ways round of a pair, or itself."""
    p = Path(s); one = p.name.removesuffix('.png')
    if p.is_dir(): return sorted(x.with_name(x.name.removesuffix('.key.json') + '.png') for x in p.glob('*.key.json'))
    return [p.with_name(f'{one}-{k}.png') for k in (1, 2)] if not p.with_name(one + '.key.json').exists() and p.with_name(one + '-1.key.json').exists() else [s]


def rounds(pairs, n, spoilt, R):
    """Who sees what. pairs: [{1: sheet with A above, 2: with A below}], each (picture, its answer file, asked); n judges for each pair; spoilt: the same for the checks. -> [[sheet ..] a judge].
    At most four pairs before one judge and none of them with the same creature or clip in it, each pair above and below equally often, and one check each whose creature is in none of them."""
    marks = lambda q: set(q[1][1].get('marks') or []); groups, out = [], []
    for q in R.sample(pairs, len(pairs)):
        g = next((g for g in groups if len(g) < 4 and not any(marks(q) & marks(o) for o in g)), None); g is None and groups.append(g := []); g.append(q)
    for g in groups:
        fit = [c for c in spoilt if not any(marks(c) & marks(q) for q in g)]
        if not fit: raise SystemExit('every spoilt check of the kit shows a creature that is in these pairs too: ' + ', '.join(sorted({q[1][1]['asset'] for q in g})))
        first = [R.randrange(2) for _ in g]; R.shuffle(fit)          # judge by judge: the pairs A B B A .., the checks above, below, above ..; so neither tells of the other
        for j in range(n): out.append(R.sample(s := [q[1 + ((j + 1) // 2 + f) % 2] for q, f in zip(g, first)] + [fit[j // 2 % len(fit)][1 + j % 2]], len(s)))
    return out


def deal(room, sheets, models=None, what='', judges=8, spoilt=None):
    """spoilt: files of checks instead of the kit's own, [[real one above, below] ..]."""
    r, k = folders(room); S = [q for s in sheets for q in named(s)]; L = [key_of(s) for s in S]          # all of them looked at before one is dealt
    if not L: raise SystemExit('no sheets: `osrs.py lineup FOLDER OUT --seed 1` draws one, `osrs.py pair A B OUT` a pair')
    if r.exists() and any(p.suffix != '.png' for p in r.iterdir()): raise SystemExit(f'{r} holds more than pictures: a judge would see it. Name a new folder')
    two = defaultdict(dict)
    for q in L:
        if q[2].startswith('pair '): two[q[0].with_suffix('').name[:-2], q[0].parent, q[2]][q[1]['ours']] = q
    half = [f'{n}-{3 - next(iter(q))}.png' for (n, _, _), q in two.items() if len(q) < 2]
    if half: raise SystemExit(f'a pair is asked both ways round, or the habit of a place is counted as an answer: {", ".join(half)} is missing')
    if two and (judges < 2 or judges % 2): raise SystemExit('--judges: an even number, so that each stands above as often as below')
    seats = []; R = random.SystemRandom()
    for asked in dict.fromkeys(a for _, _, a in two):
        from . import pair
        C = [{i + 1: key_of(f) for i, f in enumerate(c)} for c in (spoilt or pair.checks(asked))]; [seats.extend((m, s) for s in rounds([q for (_, _, a), q in two.items() if a == asked], judges, C, R)) for m in models or ('opus',)]
    seats += [(m, [q]) for q in L if not q[2].startswith('pair ') for m in models or ('opus', 'fable')]; R.shuffle(seats)
    r.mkdir(parents=True, exist_ok=True); k.mkdir(exist_ok=True); book = table(k / 'book.csv'); used = {b['code'] for b in book} | {b.get('judge') for b in book}; new, tasks = [], []
    def code():
        while (c := ''.join(R.choice('bcdfghjkmnpqrstvwxz') for _ in range(5))) in used: pass
        used.add(c); return c
    for m, s in seats:
        mine = []; two_ = s[0][2].startswith('pair '); who = code() if two_ else ''
        for p, d, asked in s:
            c = code(); im = Image.open(p).convert('RGB'); bare = Image.new('RGB', im.size); bare.paste(im); bare.save(r / f'{c}.png')          # its own copy, and nothing written into the file
            name = d['asset'] if isinstance(d['asset'], str) else ', '.join(d['asset']); control = any(str(q).startswith('CONTROL') for q in d['places']); nobody = d['ours'] is None
            mine.append(dict(code=c, what=(name if name.startswith('CHECK ') else what) if two_ else ' '.join(filter(None, (name, what))) + (', a real one in its place' if control else ', only real ones' if nobody else ''), asked=asked, model=m, sheet=p.as_posix(), ours=json.dumps(d['ours']), places=json.dumps(d['places']), judge=who or c))
        new += mine; files = [(r / f'{b["code"]}.png').as_posix() for b in mine]
        if two_: tasks.append(dict(code=who, model=m, pictures=files, ask=pair.question(mine[0]['asked'], files)))
        else: tasks.append(dict(code=mine[0]['code'], model=m, picture=files[0], ask=f'Read the picture {files[0]} and nothing else.\n\n' + question(mine[0]['asked'], len(json.loads(mine[0]['places'])))))
    write(k / 'book.csv', book + new, BOOK)
    (k / 'tasks.json').write_text(json.dumps(tasks, indent=1), encoding='utf8'); (k / 'tasks.md').write_text('\n\n'.join(f'## {t["code"]}, {t["model"]}\n\n{t["ask"]}' for t in tasks) + '\n', encoding='utf8')
    lost = [b['code'] for b in new if not (r / f'{b["code"]}.png').stat().st_size]; print(f'{len(tasks)} judges, {len(L)} sheets: {k / "tasks.md"}' + (f'; one spoilt check before each judge of a pair' if two else '') + (f'; EMPTY {lost}' if lost else '')); return tasks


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


def coin(n, m):
    """How often a coin thrown m times lies as far from the half as n of m, or farther, on either side."""
    from math import comb
    return sum(comb(m, i) for i in range(m + 1) if abs(2 * i - m) >= abs(2 * n - m)) / 2 ** m if m else 1.


def seen(n, m):
    """What the checks say of the judges: (may the round be believed; None: too few to know, in words)."""
    from math import comb
    luck = sum(comb(m, i) for i in range(n, m + 1)) / 2 ** m if m else 1.
    if not m: return False, 'NO CHECK ANSWERED: nobody knows whether these judges see. Their answers mean nothing yet'
    if luck <= .05: return True, f'the spoilt checks were found {n} of {m} times: these judges see'
    if n == m: return None, f'the spoilt checks were found {n} of {m} times: good, but {m} are too few to know (five at least)'
    return False, f'THE SPOILT CHECKS WERE FOUND ONLY {n} OF {m} TIMES: THESE JUDGES DID NOT SEE. Throw the round away, "no difference" as well as any difference'


def paired(k, book, A):
    """The table of the pairs, and before it whether the judges saw at all."""
    rows = []
    for b in book:
        a = A.get(b['code']); P = json.loads(b['places']); q = int(a['picked']) if a else 0; rows.append(dict(b, places=' / '.join(P), picked=q or '', found=int(q == int(b['ours'])) if a else '', sure=a['sure'] if a else '', who=P[q - 1] if a else '', why=a['why'] if a else '', first=P[int(b['ours']) - 1], other=P[2 - int(b['ours'])]))
    write(k / 'pairs.csv', rows, ('code', 'judge', 'what', 'asked', 'model', 'sheet', 'ours', 'places', 'picked', 'found', 'sure', 'who', 'why')); done = [x for x in rows if said(x)]; o = []; n = lambda X: sum(x['found'] for x in X); good = {}
    for q, m in dict.fromkeys((x['asked'], x['model']) for x in rows):
        C = [x for x in done if x['asked'] == q and x['model'] == m and x['what'].startswith('CHECK ')]; good[q, m], say = seen(n(C), len(C)); o.append(f'{q}, {m}: {say}' + (f'. Overlooked: {", ".join(sorted(x["what"][6:] for x in C if not x["found"]))}' if n(C) < len(C) else ''))
    o += ['', '| A | B | Asked | By | A taken | A above | A below | A coin does that | Read |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']; T = defaultdict(list); [T[x['first'], x['other'], x['what'], x['asked'], x['model'], x['sheet'].removesuffix('.png')[:-2]].append(x) for x in rows if not x['what'].startswith('CHECK ')]
    for (a, b, w, q, m, _), L in T.items():
        D = [x for x in L if said(x)]; up, down = ([x for x in D if int(x['ours']) == s] for s in (1, 2)); c = coin(n(D), len(D)); more = 2 * n(D) > len(D); side = all(X and (2 * n(X) >= len(X) if more else 2 * n(X) <= len(X)) for X in (up, down))
        read = 'too few checks to know' if good[q, m] is None else 'void, the checks' if not good[q, m] else 'no difference seen' if c > .05 else f'{a if more else b} looks more like the game' if side else 'only in one place: a habit, no answer'; read += ' (or is only liked better: a real one in its place?)' if ' two ' in q and 'looks more' in read else ''
        o.append(f'| {a}{f" ({w})" if w else ""} | {b} | {q[5:]} | {m} | **{n(D)} of {len(D)}** | {n(up)} of {len(up)} | {n(down)} of {len(down)} | {f"1 in {1 / c:.0f}" if c < .4 else "mostly"} | {read} |')
    wait = list(dict.fromkeys(x['judge'] for x in rows if not said(x))); o += [''] + ([f'NOT ANSWERED: {", ".join(wait)} ({sum(not said(x) for x in rows)} pictures)'] if wait else [])
    o.append('The reasons are in pairs.csv. "No difference seen" is not "as good as the game\'s"; under six answers nothing is said.' + (' Of two DIFFERENT bodies judges see paint and surface, not shape and proportion.' if any(' two ' in x['asked'] for x in rows) else '')); t = '\n'.join(o); (k / 'pairs.md').write_text(t + '\n', encoding='utf8'); return t


def said(x): return x['picked'] != ''


def count(room):
    r, k = folders(room); book = table(k / 'book.csv'); A = {a['code']: a for a in table(k / 'answers.csv')}; T = defaultdict(list); rows = []
    pairs = [b for b in book if b['asked'].startswith('pair ')]; pairs and print(paired(k, pairs, A) + '\n'); book = [b for b in book if b not in pairs]
    if not book: return []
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
    a, o = split(a, ('models', 'what', 'judges'), ('again',))
    if len(a) < 2 or a[0] not in ('deal', 'answer', 'count'): print(__doc__); return
    if a[0] == 'deal': deal(a[1], a[2:], tuple(o['models'].split(',')) if 'models' in o else None, o.get('what', ''), int(o.get('judges', 8)))
    elif a[0] == 'answer': return int(bool(answer(a[1], a[2:], 'again' in o)))
    else: count(a[1])
