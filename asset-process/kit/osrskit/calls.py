"""How to call what a boss is made with, on one page, read out of the code each time, so that it cannot be older than the code.

    osrs.py calls            the page: every call with its arguments as they are written, and the first words of what it says of itself (legs, blows, clips: all of it)
    osrs.py calls motion     a part of it: skin (both ways of making one) | rig | motion | effect | lair | gear | window | film
    osrs.py calls plant      everything one of them says of itself (or all whose name holds the word)"""
import ast, re, textwrap
from pathlib import Path
HERE = Path(__file__).resolve().parent
PAGE = [
    ('THE SKIN   from osrskit.sculpt import Skin; s = Skin()   (x, up, back), minus back is the front. Faces are seen from one side, and the kit turns them: give the points either way round, `finish` turns every connected piece outward. Cloth that is seen from both sides: `sheet`', 'sculpt', 'Skin', 'part v tri quad ring cut between opening bridge limb+ leg+ graft+ knit tube fan cap halve spike blade mass slit crack hole teeth hem shag lock sheet grain paint glow pin finish'),
    ('PULLED OUT OF ONE BLOCK   from osrskit.pull import Skin, ring, rot   (not the Skin above: this one is a single closed skin from the first line to the last, and every step that would tear it is refused with Torn). Half a body on x >= 0, then mirror(); (x, up, back) as above. When this and when the other: craft/sheet.md', 'pull', 'Skin', '__init__+ pull+ limb inset sink tip tuft move add split loop merge weld bridge mirror dye byplane at look pt edge named through save'), ('', 'pull', None, 'ring'),
    ('COLOUR   from osrskit.colour import hsl, lighter', 'colour', None, 'hsl lighter'),
    ('THE SKELETON   from osrskit.rig import Rig; R = Rig("name")   a pose is {joint: (pitch, yaw, roll), "joint.move": (x, up, back)}', 'rig', 'Rig', 'joint pins fade bake plant+ reach+ put aim elbow lay lash hang plumb spare share low follow clip+ longer sampled soften write'),
    ('BETWEEN POSES   from osrskit.rig import key, more, between', 'rig', None, 'key more between'),
    ('WALKS   from osrskit.rig import gait, carriage', 'rig', None, 'gait+ carriage+'),
    ('BLOWS AND DEATHS   from osrskit.rig import strike, blow, fall   (four legs: strike; two: blow)', 'rig', None, 'strike+ blow+ fall+'), ('', 'down', None, 'fall4'),
    ('A REAL BODY\'S OWN MOVEMENT ON OURS   from osrskit.onto import onto, strut', 'onto', None, 'onto+ strut+'),
    ('PETS   from osrskit import pets', 'pets', None, 'cut carry without quicker'),
    ('WHAT COMES BEHIND   R.follow(...) lays springs under a chain of joints over clips that are already made', 'springs', None, 'follow+'),
    ('SPELLS, BREATH, ROARS   from osrskit.casting import cast', 'casting', None, 'cast+'),
    ('EFFECTS   from osrskit.effects import Fx, curve; f = Fx()   (Fx is also a Piece and a Skin)', 'effects', 'Fx', 'disc mark tongue blob glow done'),
    ('', 'effects', None, 'curve'),
    ('THE STOCK OF EFFECTS   from osrskit.fxstock import *   (f an Fx; each adds one piece under the joint and the fade that part and glow have named)', 'fxstock', None, 'ball soft drop chip star shell puff'),
    ('ONE BIG BODY WITH SMALL UNEVEN FACES   from osrskit.mass import Mass; b = Mass(seed=3)   (is a Piece: all of the next line too)', 'mass', 'Mass', 'body lump on patch'),
    ('STONES AND BOARDS   from osrskit.scenery import Piece; p = Piece(); m = p.finish(); m.crisp().save("model.bin")   (crisp: the planes of a painting stay planes)', 'scenery', 'Piece', 'solid board beam turned rope coursed'),
    ('GROUND AND REAL PLACES   from osrskit import ground', 'ground', None, 'real place show paint bank coast yard+'),
    ('THE LAIR   from osrskit.lair import Lair, at, fair, inside', 'lair', 'Lair', '__init__+ piece flow put state scatter save'),
    ('', 'lair', 'Big', 'plate stone skin'), ('', 'lair', None, 'at fair inside'),
    ('THE ROOM IN THE CLIENT   from osrskit.scenery import Room, run; r = Room(folder); s = r.scene(); r.aim(s, "a", "behind", (1,)); run(s)["a"][1]', 'scenery', 'Room', 'scene turns aim'),
    ('A DRAWING IN A WINDOW   from osrskit.drawn import Plate; d = Plate()   x to the right, y down in pixels, z toward you; d.save("arch.bin"), then Drawing("arch.bin", w, h) in the window', 'drawn', 'Plate', 'face block dome ring disc tri save'),
    ('GEAR: A PIECE OF THE GAME CHANGED   from osrskit.gear import Donor; d = Donor(ITEM, "m")   What is painted or moved is chosen by `near`. Its arrays: d.P points (x, up, back) and d.L their labels; d.F faces (three points), d.C their colours, d.pri, d.alpha, d.tag; d.cen middles, d.nrm outward normals', 'gear', 'Donor', '__init__ near paint ramp move scale shave slice band mark hem delete add families save save_inventory'),
    ('GEAR: DRAWN FROM NOTHING   from osrskit.gear import ..   s is a Skin; the outlines of plate and decal are (up, back), not (x, up, back): they lie in the plane x = at', 'gear', None, 'ladder skirt+ plate decal horn grip_of bind_like lay_flat lay'),
    ('A MODEL AS IT IS   from osrskit.model import Model', 'model', 'Model', 'load new save combine recolour scaled even crisp copy'),
]

PARTS = dict(thing=('ONE BIG BODY', 'STONES', 'A MODEL', 'COLOUR'), skin=('THE SKIN', 'PULLED', 'COLOUR'), rig=('THE SKELETON', 'BETWEEN'), motion=('BETWEEN', 'PETS', 'WALKS', 'BLOWS', 'A REAL', 'WHAT COMES', 'SPELLS'), effect=('EFFECTS', 'THE STOCK'), lair=('STONES', 'GROUND', 'THE LAIR', 'THE ROOM'), gear=('GEAR',), window=('A DRAWING', 'A MODEL'), film=())


def tree(mod): return ast.parse((HERE / f'{mod}.py').read_text(encoding='utf8'))


def functions(mod, cls=None):
    """{name: (arguments as written, docstring)} of a module or of one class of it."""
    t = tree(mod); body = t.body if cls is None else next(n for n in t.body if isinstance(n, ast.ClassDef) and n.name == cls).body
    return {n.name: (re.sub(r'^(self|cls)(, )?', '', ast.unparse(n.args)), ast.get_docstring(n) or '') for n in body if isinstance(n, ast.FunctionDef)}


def of_the_class(mod, cls):
    """Those that are called on the class, not on a thing of it: Model.load(path)."""
    return {n.name for c in tree(mod).body if isinstance(c, ast.ClassDef) and c.name == cls for n in c.body if isinstance(n, ast.FunctionDef) and any(getattr(d, 'id', '') in ('classmethod', 'staticmethod') for d in n.decorator_list)}


def first(doc, most=230):
    """The first sentences of a docstring, as many as fit."""
    out = ''
    for s in re.split(r'(?<=[.)]\.|[a-z0-9`\'")][.]) +(?=[A-Zb-z`{-])', re.sub(r'\s+', ' ', doc).strip()):
        if out and len(out) + len(s) > most: break
        out += (' ' if out else '') + s
    return out if len(out) <= 1.6 * most else out[:most].rsplit(' ', 1)[0] + ' ..'


def page(part=None):
    o = [] if part else ['', 'In parts: osrs.py calls ' + ' | '.join(PARTS)]; on = False
    for head, mod, cls, names in PAGE:
        on = not part or (head.startswith(PARTS[part]) if head else on)
        if not on: continue
        F = functions(mod, cls); whose = of_the_class(mod, cls)
        if head: o += ['', *textwrap.wrap(head, 200, subsequent_indent='      ')]
        for n in names.split():
            whole = n.endswith('+'); n = n.rstrip('+')
            a, d = F[n]; pre = ({'Skin': 's.', 'Rig': 'R.', 'Fx': 'f.', 'Lair': 'L.', 'Room': 'r.', 'Piece': 'p.', 'Mass': 'b.', 'Big': 'p.', 'Plate': 'd.', 'Model': 'm.', 'Donor': 'd.'} if n not in whose else {cls: cls + '.'}).get(cls, ''); call = f'{cls}({a})' if n == '__init__' else f'{pre}{n}({a})'
            o += textwrap.wrap(call, 200, initial_indent='  ', subsequent_indent='        ', break_long_words=False); o += [q for l in d.splitlines() for q in textwrap.wrap(l.strip(), 190, initial_indent='      ', subsequent_indent='      ')] if whole else textwrap.wrap(first(d), 190, initial_indent='      ', subsequent_indent='      ')
    from .stage import LINES
    if part not in (None, 'film'): return '\n'.join(o[1:])
    return '\n'.join(o[1:] + ['', 'THE LINES OF A FILM   s.add("...") on a Scene or Room.scene(); a whole fight films itself: osrs.py encounter film EXPORT right|wrong', *('  ' + l for l in LINES.strip('\n').splitlines()), '', 'osrs.py calls NAME: all that one of them says of itself'])


def main(word=None):
    if not word or word in PARTS: print(page(word)); return
    n = 0
    for mod, cls in dict.fromkeys((m, c) for _, m, c, _ in PAGE):
        for k, (a, d) in functions(mod, cls).items():
            if word.lower() in k.lower() and not (k.startswith('_') and k != '__init__'): n += 1; print(f'{mod}.{cls + "." if cls else ""}{k}({a})\n{textwrap.indent(textwrap.dedent("    " + d), "    ")}\n')
    if not n: raise SystemExit(f'nothing called {word} on the page: osrs.py calls')
