"""A whole encounter for a TSPS server, from a maker's export folder: his fight.json, played by one plugin that knows no boss by name (kit/extra/Encounter.plugin.js).

    osrs.py encounter begin EXPORT           writes the fight.json to start from: his forms, every clip with its number and length, every graphic, read from the exported folders; only the attacks and the place are yours to fill in
    osrs.py encounter check EXPORT [--add ADD.json]           what fight.json does not say, or says only in words. Nothing printed but the summary: it can be played
    osrs.py encounter rehearse EXPORT [--add ADD.json] [--world SERVER]     the fight tried without a server, right and wrong, from everywhere, running and walking; his steps, his clips, the place afterwards: osrskit/rehearse.py
    osrs.py encounter film EXPORT right|wrong [--below half] [--out F.mp4] [--stills 100,250] [--zoom 1.5] [--from 300 --to 1300: a part] [--close .7: nearer] [--turn 100: the camera, 2048 to a circle]     the whole fight as a film, made from fight.json alone: osrskit/fightfilm.py. Two minutes a film, eight when others draw; stills under one
    osrs.py encounter same A B [--add ADD.json: laid over A] [--with ADD.json: over B]     what two fights differ in, in words: the filed one and the played one (a folder, or a server's data/encounters/NAME.json): osrskit/same.py
    osrs.py encounter adopt EXPORT DEST [--add ADD.json] [--npc 50280 --seq 60000 --spot 60000 --model 1195000 --object 64200 --square 90,72]

EXPORT holds fight.json and one folder a piece as `export` wrote them (boss, boss-low, each effect, the lair with room.json). `adopt` gives every id a number that is free in this server
(two makers begin at the same ones), puts the room on squares that are free, moves every place in fight.json with it and writes

    DEST/server/          to be copied over the server's own folder: assets, definitions (one file an exported folder, so two forms with one name do not overwrite each other), map squares,
                          plugins/world/data/encounters/NAME.json for the plugin
    DEST/merge/           rows for custom-definitions.json
    DEST/encounter.json   the same file again

ADD.json fills in what a maker left out: [{"path": "attacks.gather.timeline.3.ahead", "value": 390, "why": ".."}, ..]; every row of it is something the next fight.json should have had.

THE FORM (fight.json, all of it data; a tick is 30 client cycles, places are world tiles of the maker's own map)

 {"name": "..", "where": "..", "idea": "one line for the visitor",
  "boss":  {"size": 4, "hitpoints": 700, "level": 417, "forms": [{"from": 1, "npc": 50200}, {"from": 0.5, "npc": 50201}],       a form is worn from that share of his health down, changed between two attacks
                                                                     a form may draw with graphics of its own: {"from": 0.5, "npc": 50201, "graphics": {"ice": "ice-low"}}: while he wears it, every row that says "ice" draws "ice-low" (both stand in
                                                                     "graphics" below). What is not named is drawn as ever; an attack that has begun ends in the colours it began in. A "stretch" of "ice" goes for "ice-low" too, unless it has its own
            "clips": {"slam": {"seq": 50205, "cycles": 30}, ..}, "death": "death", "block": "block"},          # a form may flinch in its own way: {"from": .5, "npc": 50201, "block": "block_awake"}
  "place": {"spawn": [x, y], "arrive": [x, y], "leave": [x, y], "stands": [[x, y], ..], "floor": {"middle": [x, y], "radius": 9.45} or [[x, y], ..], "sky": "0b0d11", "lift": 0},
            spawn and stands: his south-west tile; stands: lair.fair; leave: where the way out stands; floor: where a visitor may fight; lift: how high marks lie over a modelled floor; "plane": 1: the fight stands a storey up, on a roof (left out: on the ground); whoever walks below is not in it; "walks": true: he goes to whoever he fights, on the stands; "turns": true beside it: after a step he takes two ticks to turn to them before he begins (without it a blow that follows a step at once goes the way he walked); "looks": "south" (west, north, east): he never turns, for he has his back to something (a door he holds shut); an outline lies that way, too
  "graphics": {"ring": {"id": 50220}, "shadow": {"id": 50230, "turned": [50230, 50231, 50232, 50233]}, ..},      turned: the same lying south, west, north and east of him (`export --turned mark` makes the four; `begin` writes them)
  "order": ["gather", "cullet", ..], "rest": 2, "late": {"from": 0.5, "rest": 1},                                               ticks between two attacks, and from what share of his health down fewer
            "chance": true: "order" is then no round but a bag: each attack by lot, as often as it is named in it, never the same special twice running (an attack no prayer answers, or one that says "special": true). The game's own bosses choose so. Not for a fight whose attacks belong together in turn
  "attacks": {"gather": {"style": "ranged" | "magic" | "melee" | "typeless", "max": 38, "pray": "missiles" | "magic" | "melee" | null, "answered": 0, "ticks": 4, "who": "turn" | "one" | "each", "reach": 1, "above": .5, "below": .5, "eighths": true,            above, below: an attack of one form only, by the share of his health he has left. eighths: an attack along an outline "of": "boss" may lie along the corners too, not only south, west, north, east; its pictures then sit on him ("at": "boss"), or have eight in "turned". reach: left out when the visitor is more tiles from his body
                         "tell": "what the visitor reads when it begins", "timeline": [ROW, ..]}},
                         "tell" goes to the chat only the first time a visitor meets it (their choice: ::tells on, off, first), "right" and "It misses you." only with "on": the game's own do neither. So the clip, the mark or the sound must say it alone
            "afar": true on an attack: a "walks" boss begins it from where he stands (a throw, a mark under you); without it he first comes up beside you. Read by the plugin and the stand-in; not yet played live
  "asleep": {"npc": 50202, "ticks": 9, "clear": 2, "timeline": [ROW, ..]},                                                      a boss who is part of the place until somebody has come `clear` tiles past him: what stands there meanwhile (a body of empty faces), and his getting up; "face": [x, y]: which way he lies, else toward "arrive"; "near": 1 beside it: he sleeps on until they are as near as that; "act": {"seq": 893, "ticks": 5, "tell": "..", "then": ".."}: what the visitor then does to him (a motion of the game, by its number) for so many ticks before he gets up, and what they read before and after. Played live on 23 December
            with "on": 63400 (the number of an object of ours in the room), "verb": "Shear" beside them in "act": he sleeps on, whoever stands beside him, until somebody does that to it by a click. "needs": {"item": 1735, "say": "You need a set of shears to do this."}, "sound": [761, 10] (the game's, and after how many
            cycles), "at": [x, y] and "face": [x, y] the tile it is done from and what they look at, or the film does it from the middle of the floor. `adopt` gives the object the verb and makes it solid. "flock": [[npc, x, y], ..] in "asleep": creatures of the game that are about while he sleeps and gone when he stands up (sheep the server lets one shear). Played live
  "others": {"dabb": {"npc": 50210, "name": "Old Dabb", "at": [x, y], "face": [x, y], "clips": {"wide": {"seq": 50260, "cycles": 90}, ..}}, ..}       people of ours who are about all the while and strike nobody: a row "say" gives one of them a line over the head, and a movement
            "talk": {"with": "dabb", "lines": [{"by": "dabb", "text": "As long as my arm, it was.", "mood": 589, "scene": "arm", "clip": "small"}, {"by": "you", "text": "Is that all?"}, ..]} in "asleep": he is not there until somebody has heard it to the end, a click a line;
            "scene" (a moment of "when") and "clip" (the teller's) happen as that line is said; mood: a chat head's sequence (588 happy, 589 calm, 605 laughing, 614 angry). Who walks off has heard nothing and the room goes back. Played live
            "opens": "wake", "wait": 1 in "act" with "on": a moment of "when" that plays so many ticks after they have begun, before he gets up: a live client needs up to a second to show it (else in his own timeline)
            "wears": 7 in "asleep": he gets up as what he slept as (his own mesh and skeleton under another number) and is himself so many ticks later, when he stands. For whoever can be SEEN asleep: a client shows a body it draws for the first time for a second or two as it was built, bolt upright, before it moves,
            and he who had lain there stood up straight, lay down again and then got up. For the same reason let "wears" of "half" fall at the END of its clip. Played live on 24 December
            "peace": {"ticks": 12, "say": "Let him finish his tea."} in "asleep": so long after he is woken nobody can strike him, and whoever tries reads that (he has his first drink, he says what he has to say)
  "half": {"clip": "bristle", "ticks": 4, "tell": "..", "timeline": [ROW, ..]},                                                 the change to his second form: between two attacks he takes it on, plays this clip once and strikes nobody meanwhile. Without
                                                                                                                               it he is simply the other from one attack to the next. "wears": 2: he is seen in it so many ticks after the clip has begun (flames hide the change). "turns": true: he looks round at whom he fights for one tick first, else he does it all with his side to whoever has just stepped out of a mark. tell and timeline may be left out. Played live on 24 December
            "hand": {"on": 63407, "verb": "Open", "at": [x, y], "seq": 2140, "ticks": 2, "tell": "Your blade goes in, and the dough closes behind it.", "again": "..", "early": "..", "then": "..", "sound": [id, cycles]} in "half": his health stops just above the half until a visitor
            does that to an object of ours in the room ("at": the tile they do it from, for the film; "face": what they look at); it takes him in the middle of whatever he is at. tell: read as his health stops; again: every fifteen ticks; early: by whoever tries it too soon; then: by whoever does it.
            "scene": a moment of "when" that plays as he closes: the thing glows and jerks, the doors rattle (what it turns into there is used like the thing itself). "opens": the moment that plays as it is done, "ticks" before he changes, because a client needs half a second to two to show it. "arrow": 115: the game's own yellow arrow hangs over it until it is done, so high (64 is a tile). Name the thing in "tell" itself, in
            another colour than the red of his signs (<col=0000ff>Turn the wheel, open the oven!</col>). Till then every blow on him shows a nought, and nothing kills him; as it is done he leaves what he is at and turns round to whoever does it. Played live on 24 December
  "death": {"ticks": 7, "tell": "..", "timeline": [ROW, ..]}, "respawn": 50,                                                                 his death clip is played by itself; respawn counts from his death; tell: what is read instead of "NAME falls." (one who gets away does not fall)
  "when": {"roar": [[cycle, object there, object it becomes, x, y, shape, rotation, false], ..]}}                               left out: the lair's own "when" in ensemble.json holds, which `export` puts into room.json. Only a moment that shall be another than the lair's stands here

  "sounds": {"slam": [[10, 7951, 15, 5]], ..}                                          optional: sounds of the game put into the clip or graphic of that name: cycle, sound, tiles it is heard, tiles in full (a clip
                                                                                       made with `R.clip(.., sound=[..])` has them already). They are laid after `stretch`, so the cycles are those of the slowed clip
  "stretch": {"slam_warn": 120, "square": 120}                                         optional, for a warning that proves too short: the clip or graphic of that name is played slower, over so many cycles; the rows after it must be moved too. For the live client; in the piece itself: R.longer
  "stretch": {"swipe": {"before": 36, "to": 120}}                                      or only what comes before that cycle: one clip that is sign and blow in one gets a sign one can answer, and strikes as quickly as it did

  "bar": {..}, "reward": {..}                                                          interfaces of our own in the fight: his bar with a drawing that counts his round, and a window for what he leaves; the fields are at the top of kit/extra/EncounterScreens.plugin.js

 All of this has been played in a live client: with the Gaffer, and with four bosses in open pens (basic blows, "walks", "reach", "beside", "ahead", "turned", "before", "within", an outline).
 And with the Toothwalker: "afar", "of": "boss", the projectile of a boss that walks; with the Ferryman on his second landing: a "field". Not yet: a piece laid on a mark.
 "afar": true: he begins it from where he stands, however far; without it he first walks up to whoever he fights.

 ROW, at a tick from the beginning of the attack:
  {"tick": 0, "do": "anim", "clip": "slam_warn"}
  {"tick": 0, "do": "mark", "as": "T"}                                                  remember the tile the target stands on ("each": one for every visitor)
  {"tick": 0, "do": "mark", "as": "T", "ahead": 3}                                      or the tile so far before his own middle, the way he faces; a graphic at it may be "turned": [id south, west, north, east]
                                                                                        an attack with "before": 4 first brings them there: he steps (six at most) until they stand so many tiles straight before his middle, breaks off their own attack, turns, and begins
                                                                                        two ticks later; when it cannot be, he leaves the attack out. For hands that reach only so far. Let its clip begin at tick 1
  {"tick": 0, "do": "graphic", "graphic": "ring", "at": "boss" | {"boss": [2, 2]} | {"before": 3} (so many tiles before his middle, toward whom he fights: earth under a paw) | "target" | "T" | "struck", "delay": 3, "height": 0}
        "boss": on him, so in his true middle whatever his size; {"boss": [x, y]}: on the ground, so many tiles from his south-west one; a mark: on the ground; "target" and "struck": on the visitor. ONE graphic an actor: a second one on him takes the first away (`check` says LOST): warnings on him, bursts on the ground
  {"tick": 2, "do": "projectile", "graphic": "gob", "up": 515, "to_up": 100, "ahead": 390, "delay": 4, "flight": 32, "slope": 6}      units of the model, cycles. It flies at the VISITOR and follows them; for what lands on a marked tile use a "graphic" at the mark whose picture brings its own flight
  {"tick": 2, "do": "pray"}                                                             the moment the prayer is looked at (else when the blow lands)
  {"tick": 3, "do": "damage", "where": "target" | {"beside": 1} | {"square": "T", "tiles": 1} | {"within": 4.69} | {"beyond": 4.69} | {"beyond": 4.3, "within": 8.4}: a ring, for a mark that ends somewhere | {"outline": [[x, y], ..], "of": "T" | "boss"}}      (corners counter-clockwise, no dents) tiles from his middle to a tile's middle
  {"tick": 1, "do": "graphic", "graphic": ["seep", "seep2"], "at": {"field": "fall", "of": "T"}}     with "fields": {"fall": [[-1, 0], [0, 0], ..]} in the file: single tiles from the tile of a mark, for him facing south, turned as he
                                                                                        is: one graphic on each (of several, by turns), none under his body ("under": true: there too, drawn and struck); and {"field": "fall", "of": "T"} is a "where" too, so what is drawn and what is struck are one list
  {"tick": 0, "do": "say", "who": "dabb" | "boss", "text": "Then it jumped.", "clip": "wide"}      over the head of one of the "others" (or his); text or clip may be left out
  {"tick": 0, "do": "scene", "scene": "roar"}                                           a moment of "when"

TWO WHO KNOW OF EACH OTHER ("pair": each has a fight.json of his own with "key": "emrys", both in one place, and names the other; played by two encounters, so each keeps his own health, death and drop)
  "pair": {"with": "nerys",                                      the other's "key"
           "duel": {"ticks": 74, "timeline": [ROW, ..]},         what they do to each other for ever while nobody fights either. ONE of the two files has it. Only pictures: no row of it may strike a visitor
           "first": "arrow",                                     whoever strikes him while they are at each other is answered with this at once, whatever his turn
           "help": "aid",                                        the attack he makes on his friend for the visitor's sake, by turns, as long as that one is fought alone: {"max": 0, "who": "turn", timeline with a projectile "to": "friend" and {"do": "damage", "where": "friend", "share": .04 of the friend's health, "least": .2: never under that share of it}}
           "enough": {"from": .25, "ticks": 4, "say": "..", "clip": ".."},      from that share of the friend's health down he helps no more
           "alone": {"order": [..], "ticks": 5, "say": "..", "clip": ".."},     both were fought and the other has fallen: he takes that long, says that, and from then on uses this order (the friend's moves among them)
           "kneels": "kneels", "out": "He has laid down his bow.",              the clip of one who is out of it while the other still stands, and what whoever strikes him reads
           "apart": [3.9, 12],                                   how far apart their middles must be for a "joint" attack
           "again": 25,                                          ticks before a joint attack may come again, whoever has it in his round (25 when it is not said)
           "says": {"first": "..", "other": "..", "both": "..", "fallen": ".."}}      over his head: as he is struck first; as the OTHER is struck first; as the visitor turns on him too; as the friend has fallen alone
  An attack may say "joint": true (both must be free: the other waits up to seven ticks for it, or it is left out) and "stays": true (he takes no step while it runs). Rows may say "by": "friend" (he plays the clip, says the line, throws the thing), "to": "friend" on a projectile, {"tick": 39, "do": "step", "to": [x, y]}: walks there (duel),
  "at"/"where": {"between": 1.6}: every tile so near to the line between the two; "wave": 6: laid from him to the other, so many cycles a tile; "else": {"share": .05, "least": .1} beside such a "where": if nobody stood there both lose that share, never under that much of it. As one falls the plugin tells the server "encounter:pair" {key, both, last, players}: "both" and "last" together are the harder way, for whatever only that shall give.
  Tried without a server by `node kit/extra/pair.cjs A.json B.json test` (every mode, right and wrong), drawn by osrskit/pairfilm.py. `rehearse` plays one alone and knows nothing of a friend: give it a copy without "pair", "joint" attacks and "help".
"""
import hashlib, json, re, shutil, sys
from collections import Counter
from pathlib import Path
FIRST = dict(npc=50280, animation=60000, graphic=60000, model=1195000, loc=64200); SQUARE = (90, 72)
DO = dict(anim=('clip',), mark=('as',), graphic=('graphic', 'at'), projectile=('graphic', 'up', 'to_up', 'ahead', 'flight'), pray=(), damage=('where',), scene=('scene',), say=('who',), step=('to',))
STYLE, PRAY, WHO = ('ranged', 'magic', 'melee', 'typeless'), ('missiles', 'magic', 'melee', None), ('turn', 'one', 'each')


def fill(d, rows):
    """Put {"path": "a.b.3.c", "value": ..} into d; a value of null takes the thing away."""
    for r in rows:
        *way, last = [int(k) if k.lstrip('-').isdigit() else k for k in r['path'].split('.')]; q = d
        for k in way: q = q[k] if isinstance(q, list) else q.setdefault(k, {})
        if r['value'] is None and not r.get('null'): q.pop(last, None) if isinstance(q, dict) else q.pop(last)
        elif isinstance(q, list) and last == len(q): q.append(r['value'])
        else: q[last] = r['value']
    return d


def here(f, npc, size, clips, graphics, place):
    """A fight written without numbers (attacks, order, hitpoints, clips and graphics by their names, as in a maker's folder) with those of one server. clips {name: [sequence, cycles]}; graphics {name: id | [south, west, north, east]};
    place as in the form. Its "stretch" and "scale" ({graphic: 1.4}: drawn so much wider) are for whoever installs the clips. Refuses what cannot be played."""
    f = json.loads(json.dumps(f)); b = f['boss']; b.update(size=size, forms=[{'from': 1, 'npc': npc}], clips={n: dict(seq=s, cycles=_long(f.get('stretch', {}).get(n, c), c)) for n, (s, c) in clips.items()}); b.setdefault('death', 'death')
    f['graphics'] = {n: dict(id=g[0], turned=list(g)) if isinstance(g, (list, tuple)) else dict(id=g) for n, g in graphics.items()}; f['place'] = place; bad = lacks(f)
    if bad: raise SystemExit(f"{f.get('name', 'a fight')} cannot be played: " + '; '.join(f'{q}: {w}' for q, w in bad))
    return f


def clash(export, f):
    """[line]: two exported pieces that took the same number and are not the same thing. `adopt` refuses them; said here already, before the films are made."""
    seen, bad = {}, []
    for p in sorted(Path(export).glob('*/tsps/merge/custom-definitions.json'), key=lambda q: q.parents[2].name != _wears(Path(export), f['boss']['forms'][0]['npc'])):
        for a in json.loads(p.read_text(encoding='utf8'))['assets']:
            k, n = (a['kind'], a['id']), p.parents[2].name; b = seen.setdefault(k, (a['hash'], n))
            if b[0] != a['hash'] and not (k[0] == 'animation' and _wears(Path(export), None, n)): bad.append(f"{k[0]} {k[1]} is two different things: {b[1]} and {n} both took it. Export one of them again with other numbers (--{dict(animation='seq', graphic='spot', loc='object').get(k[0], k[0])}), and write them into fight.json")
    return bad


def lacks(f):
    """What keeps this fight.json from being played: [(path, what is wrong)]."""
    bad = []; say = lambda p, w: bad.append((p, w)); num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    spot = lambda v: isinstance(v, list) and len(v) == 2 and all(num(q) for q in v); b, p = f.get('boss', {}), f.get('place', {})
    for k in ('size', 'hitpoints'): num(b.get(k)) or say(f'boss.{k}', 'a number is needed')
    F = b.get('forms'); isinstance(F, list) and F and all(num(q.get('from')) and num(q.get('npc')) for q in F) or say('boss.forms', 'which npc he is, from which share of his health down: [{"from": 1, "npc": ..}]'); [say('boss.forms', f'"block": he has no clip "{q["block"]}"') for q in F or [] if isinstance(q, dict) and q.get('block') and q['block'] not in b.get('clips', {})]
    clips = b.get('clips', {}); [num(c.get('seq')) and num(c.get('cycles')) or say(f'boss.clips.{n}', 'seq and cycles') for n, c in clips.items()]; b.get('death') in clips or say('boss.death', 'the name of his death clip')
    for k in ('spawn', 'arrive', 'leave'): spot(p.get(k)) or say(f'place.{k}', 'a tile [x, y]')
    isinstance(p.get('stands'), list) and p['stands'] and all(map(spot, p['stands'])) or say('place.stands', 'the south-west tiles he may stand on (lair.fair)')
    spot(p.get('spawn')) and p['spawn'] in (p.get('stands') or []) or say('place.spawn', 'he may not stand where he begins')
    fl = p.get('floor'); isinstance(fl, dict) and spot(fl.get('middle')) and num(fl.get('radius')) or isinstance(fl, list) and fl and all(map(spot, fl)) or say('place.floor', 'where a visitor may fight: middle and radius, or tiles')
    G = f.get('graphics', {}); [num(g.get('id')) or say(f'graphics.{n}', 'an id') for n, g in G.items()]
    for i, q in enumerate(F if isinstance(F, list) else []):
        own = q.get('graphics', {}); isinstance(own, dict) or say(f'boss.forms.{i}.graphics', 'which graphic stands for which while he wears this form: {"ice": "ice-low"}'); [k in G or say(f'boss.forms.{i}.graphics.{n}', f'no graphic {k!r}') for n, v in (own.items() if isinstance(own, dict) else ()) for k in (n, v)]
    A = f.get('attacks', {}); A or say('attacks', 'none')
    order = f.get('order'); isinstance(order, list) and order and all(n in A for n in order) or say('order', 'the order of the attacks, by name'); f.get('chance') and isinstance(order, list) and len({n for n in order if n in A}) < 2 and say('chance', 'by lot among one attack: leave it out'); f.get('chance') and isinstance(f.get('bar'), dict) and f['bar'].get('count') and say('bar.count', 'it counts the steps of his round, and with "chance" he has no round: a fixed order, or a bar without count'); num(f.get('rest')) or say('rest', 'ticks between two attacks')
    num(f.get('respawn')) or say('respawn', 'ticks until he stands again'); num(f.get('death', {}).get('ticks')) or say('death.ticks', 'how long he lies')
    def rows(at, L, marks=()):
        marks = set(marks)
        for i, r in enumerate(L if isinstance(L, list) else []):
            w = f'{at}.{i}'; d = r.get('do')
            if not num(r.get('tick')): say(w, 'no tick')
            if d not in DO: say(w, f'"do": {d!r} is not one of {", ".join(DO)}'); continue
            for k in DO[d]: k in r or say(f'{w}.{k}', f'{d} needs it')
            if d == 'mark': marks.add(r.get('as'))
            if r.get('by') == 'friend' and not f.get('pair'): say(w, '"by": "friend" and no "pair"')
            if d == 'anim' and r.get('by') != 'friend' and r.get('clip') not in clips: say(f'{w}.clip', f'no clip {r.get("clip")!r}')
            many = r.get('graphic') if isinstance(r.get('graphic'), list) else [r.get('graphic')]; spread = lambda v: isinstance(v, dict) and v.get('of') in marks and (all(map(spot, v['field'])) if isinstance(v.get('field'), list) else v.get('field') in f.get('fields', {}))
            q = r.get('where'); O = q.get('outline') if d == 'damage' and isinstance(q, dict) else None; O = O if isinstance(O, list) and len(O) > 2 and all(isinstance(z, (list, tuple)) and len(z) == 2 and all(isinstance(v, (int, float)) for v in z) for z in O) else None; K = [(b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) for a, b, c in zip(O, O[1:] + O[:1], O[2:] + O[:2])] if O else []
            if K and min(K) < 0: say(f'{w}.where.outline', 'its corners run clockwise: so it strikes nobody. Write them the other way round (x to the east, y to the north)' if max(K) <= 0 else 'it has a dent: only a shape without one is struck as it is written. Two rows, one a part')
            if d in ('graphic', 'projectile') and any(q not in G for q in many): say(f'{w}.graphic', f'no graphic {r.get("graphic")!r}')
            if d == 'graphic' and 'at' in r and not (isinstance(r['at'], dict) and (f.get('pair') and num(r['at'].get('between')) or spot(r['at'].get('boss')) or num(r['at'].get('before'))) or spread(r['at']) or isinstance(r['at'], str) and r['at'] in {'boss', 'target', 'struck', *marks}): say(f'{w}.at', f'{r["at"]!r}: boss, {{"before": tiles}}, target, struck or a mark made before')
            if d == 'say': cast = {**f.get('others', {}), 'boss': b}; r.get('who') in cast or say(f'{w}.who', f'nobody called {r.get("who")!r} in "others"'); r.get('who') in cast and 'clip' in r and r['clip'] not in cast.get(r.get('who'), {}).get('clips', {}) and say(f'{w}.clip', f'{r.get("who")} has no clip {r["clip"]!r}'); 'text' in r or 'clip' in r or say(w, 'neither text nor clip')
            if d == 'scene' and r.get('scene') not in f.get('when', {}): say(f'{w}.scene', f'"when" has no {r.get("scene")!r}')
            if d == 'damage' and 'where' in r:
                q = r['where']; q == 'target' or f.get('pair') and q == 'friend' or isinstance(q, dict) and (f.get('pair') and num(q.get('between')) or num(q.get('beside')) or num(q.get('within')) or num(q.get('beyond')) or q.get('square') in marks and num(q.get('tiles')) or spread(q) or isinstance(q.get('outline'), list) and q.get('of') in {'boss', *marks}) or say(f'{w}.where', f'not data: {q!r}')
        return bool(L)
    for n, a in A.items():
        a.get('style') in STYLE or say(f'attacks.{n}.style', ' | '.join(STYLE)); 'pray' in a and a['pray'] in PRAY or say(f'attacks.{n}.pray', 'which prayer answers it, or null'); a.get('who') in WHO or say(f'attacks.{n}.who', ' | '.join(WHO))
        for k in ('max', 'ticks'): num(a.get(k)) or say(f'attacks.{n}.{k}', 'a number is needed')
        isinstance(a.get('tell'), str) or n == (f.get('pair') or {}).get('help') or say(f'attacks.{n}.tell', 'the line a visitor reads when it begins'); rows(f'attacks.{n}.timeline', a.get('timeline')) or say(f'attacks.{n}.timeline', 'empty')
        if num(a.get('ticks')) and any(num(r.get('tick')) and r['tick'] > a['ticks'] for r in a.get('timeline', [])): say(f'attacks.{n}.ticks', 'something happens after its end')
    O = f.get('others', {}); [(num(q.get('npc')) or say(f'others.{n}.npc', 'a number is needed'), spot(q.get('at')) or say(f'others.{n}.at', 'a tile [x, y]'), isinstance(q.get('name'), str) or say(f'others.{n}.name', 'what stands over the chat box')) for n, q in O.items()]
    k = (f.get('asleep') or {}).get('talk')
    if k is not None:
        k.get('with') in O or say('asleep.talk.with', 'one of the "others"'); k.get('lines') or say('asleep.talk.lines', 'none')
        for i, q in enumerate(k.get('lines', [])):
            q.get('by') in ('you', k.get('with')) and isinstance(q.get('text'), str) or say(f'asleep.talk.lines.{i}', f'by: "you" or {k.get("with")!r}, and a text'); 'scene' in q and q['scene'] not in f.get('when', {}) and say(f'asleep.talk.lines.{i}.scene', f'"when" has no {q["scene"]!r}'); 'clip' in q and q['clip'] not in O.get(k.get('with'), {}).get('clips', {}) and say(f'asleep.talk.lines.{i}.clip', f'no clip {q["clip"]!r}')
    k = f.get('pair')
    if k is not None:
        isinstance(f.get('key'), str) or say('key', 'the name his friend calls him by in "pair"'); isinstance(k.get('with'), str) or say('pair.with', "the friend's key"); [k.get(n) in A or say(f'pair.{n}', f'no attack {k.get(n)!r}') for n in ('first', 'help') if n in k]; k.get('kneels') in clips or say('pair.kneels', f'no clip {k.get("kneels")!r}')
        for n in ('enough', 'alone'): q = k.get(n); q is None or (num(q.get('ticks')) or say(f'pair.{n}.ticks', 'a number is needed'), q.get('clip') in clips or say(f'pair.{n}.clip', f'no clip {q.get("clip")!r}'))
        q = (k.get('alone') or {}).get('order'); q is None or all(n in A and not A[n].get('joint') for n in q) or say('pair.alone.order', 'attacks of his own file, none of them joint'); 'duel' in k and (num(k['duel'].get('ticks')) or say('pair.duel.ticks', 'how long the round is'), rows('pair.duel.timeline', k['duel'].get('timeline')) or say('pair.duel.timeline', 'empty'), any(r.get('do') == 'damage' for r in k['duel'].get('timeline', [])) and say('pair.duel', 'it strikes: a duel is only pictures'))
    [n for n, a in A.items() if a.get('joint') and not k and say(f'attacks.{n}.joint', 'and no "pair"')]
    f.get('asleep') and rows('asleep.timeline', f['asleep'].get('timeline', [])); 'wears' in (f.get('asleep') or {}) and (num(f['asleep']['wears']) and f['asleep']['wears'] <= (f['asleep'].get('ticks') or 0) or say('asleep.wears', 'no later than "ticks": then he strikes')); 'peace' in (f.get('asleep') or {}) and (num(f['asleep']['peace'].get('ticks')) and isinstance(f['asleep']['peace'].get('say'), str) or say('asleep.peace', '{"ticks": so many after he is woken, "say": what whoever strikes him then reads}'))
    h = f.get('half')
    if h is not None:
        num(h.get('ticks')) or say('half.ticks', 'how long the change takes'); h.get('clip') in clips or say('half.clip', f'no clip {h.get("clip")!r}'); len(F or []) > 1 or num(h.get('from')) or say('half', 'he has no second form to change to (boss.forms)'); rows('half.timeline', h.get('timeline', []))
        k = h.get('hand'); k is None or (num(k.get('on')) or say('half.hand.on', 'the number of an object of ours in the room'), num(k.get('seq')) or say('half.hand.seq', 'what the visitor plays: a motion of the game'), spot(k.get('at')) or say('half.hand.at', 'the tile [x, y] from which it is done'), isinstance(k.get('tell'), str) or say('half.hand.tell', 'the line that says why his health stops'), [say(f'half.hand.{q}', f'"when" has no {k[q]!r}') for q in ('scene', 'opens') if q in k and k[q] not in f.get('when', {})], 'arrow' not in k or num(k['arrow']) or say('half.hand.arrow', 'how high the arrow hangs, 64 to a tile'))
        if num(h.get('ticks')) and num(clips.get(h.get('clip'), {}).get('cycles')) and clips[h['clip']]['cycles'] > 30 * h['ticks']: say('half.ticks', f'the clip is {clips[h["clip"]]["cycles"]} cycles long, and an attack would cut it off after {30 * h["ticks"]}')
    rows('death.timeline', f.get('death', {}).get('timeline', [])); return bad


def begin(export):
    """What a maker would otherwise read out of six files: the numbers. An existing fight.json is left alone and the rows are only printed."""
    export = Path(export); P = {f.parent.name: json.loads(f.read_text(encoding='utf8')) for f in sorted(export.glob('*/made_from.json'))}; big = max((q['size'] for q in P.values() if 'npc' in q), default=0)
    forms = sorted((q for q in P.values() if q.get('npc') and q['size'] == big and 'death' in q['clips']), key=lambda q: q['npc']); G = {(f'{n}_{k}' if len(q['graphics']) > 1 else n): dict(id=i, **({'turned': q['turned'][k]} if k in q.get('turned', {}) else {})) for n, q in P.items() for k, i in q.get('graphics', {}).items()}
    if not forms: raise SystemExit(f'no exported creature with a death clip in {export} says its numbers: export the boss (again) with this kit')
    C = forms[0]['clips']; blows = {n: n + '_warn' if n + '_warn' in C else None for n in C if n not in ('idle', 'walk', 'turn', 'death', 'block') and not n.endswith('_warn')}; t = lambda n: -(-C[n]['cycles'] // 30)
    f = dict(name='', where='', idea='', boss=dict(size=big, hitpoints=500, level=200, forms=[{'from': round(1 - i / len(forms), 2), 'npc': q['npc']} for i, q in enumerate(forms)], clips=C, death='death', **(dict(block='block') if 'block' in C else {})),
             place=dict(spawn=None, arrive=None, leave=None, stands=[], floor=dict(middle=None, radius=9)), graphics=G, order=list(blows), rest=2, late={'from': .5, 'rest': 1},
             attacks={n: dict(style='melee', max=20, pray='melee', answered=0, ticks=(t(w) if w else 0) + t(n), who='one', tell='', timeline=[*([dict(tick=0, do='anim', clip=w)] if w else []), dict(tick=t(w) if w else 0, do='anim', clip=n), dict(tick=(t(w) if w else 0) + 1, do='damage', where='target')]) for n, w in blows.items()},
             death=dict(ticks=t('death'), timeline=[]), respawn=50)
    named = lambda n, k: f'{n}_{k}' if len(P[n]['graphics']) > 1 else n; own = {named(n[:-4], k): named(n, k) for n, q in P.items() if n.endswith('-low') and n[:-4] in P for k in q.get('graphics', {}) if k in P[n[:-4]].get('graphics', {})}          # a folder ice-low beside ice: the second form's own
    if own and len(forms) > 1: f['boss']['forms'][-1]['graphics'] = own
    twice = [q['npc'] for q in forms[1:] if {n: c['cycles'] for n, c in q['clips'].items()} != {n: c['cycles'] for n, c in C.items()}]; to = export / 'fight.json'
    if to.exists(): print(json.dumps(dict(forms=f['boss']['forms'], clips=C, graphics=G), indent=1)); print(f'{to} is there already and was left alone')
    else: to.write_text(json.dumps(f, indent=1), encoding='utf8'); print(f'{to}: {len(forms)} form(s), clips {", ".join(C)}; graphics {", ".join(G) or "none"}. Yours to fill in: place, the attacks (guessed from the names of the clips), the rows of the graphics. Then encounter check')
    ids = [q['id'] for q in G.values()]; len(set(ids)) < len(ids) and print('two graphics have ONE number: export those effects again, each with its own --spot, --seq and --model')
    if twice: print(f'the clips of {twice} are not as long as those of the first form: the fight plays the clips of the FIRST form on both')


def failed(export):
    """Pieces whose last build failed after they were exported: [(folder, why)]."""
    from .asset import stale_build
    out = []
    for q in sorted(Path(export).glob('*/made_from.json')):
        d = json.loads(q.read_text(encoding='utf8')).get('folder'); p = (q.parent / d).resolve() if d else None; why = stale_build(p) if p and p.exists() else None
        if why: out.append((q.parent.name, why))
    return out


def lasts(export):
    """{graphic: cycles} as the exported pieces have them, by name and by number."""
    from .asset import read_clip
    L = {}
    for q in sorted(Path(export).glob('*/game/clips')):
        if not list(q.parent.glob('*.spot')): continue
        P = [c for c in sorted(q.iterdir()) if (c / 'seq.dat').exists()]
        m = q.parents[1] / 'made_from.json'; ids = json.loads(m.read_text(encoding='utf8')).get('graphics', {}) if m.exists() else {}
        for c in P: L[f'{q.parent.parent.name}_{c.name}' if len(P) > 1 else q.parent.parent.name] = L[ids.get(c.name, c.name)] = int(sum(read_clip(c)['lengths']))
    return L


def hurried(export, f):
    """[(moment, cycle, pieces)]: pieces with a clip of their own that a live client may never show: it builds a square anew at every change, two seconds with a dozen of them, and the next change of that moment throws the build away."""
    moving = {d['id'] for q in Path(export).glob('**/plugins/world/data/unified/*.json') for d in json.loads(q.read_text(encoding='utf8'))['definitions'] if d['kind'] == 'loc' and (d['fields'].get('seqId') or -1) >= 0}; out = []
    for k, L in f.get('when', {}).items():
        T = sorted({r[0] for r in L})
        for a, b in zip(T, T[1:]):
            n = sum(r[0] == a and r[2] in moving for r in L)
            if n > 3 and b - a < 90: out.append((k, a, n))
    return out


def wipes(f, export=None):
    """An actor carries ONE graphic: a second one cast on him takes the first away. [(where, what is lost)] for every attack in which that happens more than half a tick before the first is over."""
    L = lasts(export) if export else {}; L = {**{n: L[g['id']] for n, g in f.get('graphics', {}).items() if g.get('id') in L}, **L}; out = []
    for n, a in [*f.get('attacks', {}).items(), *((k, f[k]) for k in ('half', 'death', 'asleep') if isinstance(f.get(k), dict))]:
        on = {}
        for i, r in sorted(enumerate(a.get('timeline', [])), key=lambda q: (q[1].get('tick', 0), q[0])):
            if r.get('do') != 'graphic' or r.get('at') not in ('boss', 'target', 'struck'): continue
            who = 'boss' if r['at'] == 'boss' else 'visitor'; t = r.get('tick', 0) * 30 + r.get('delay', 0); g = r.get('graphic')
            if who in on:
                h, t0 = on[who]; end = t0 + L.get(h, 10 ** 6)
                if t < end - 15: out.append((f'{"attacks." if n in f.get("attacks", {}) else ""}{n}.timeline.{i}', f'{g!r} on the {who} at cycle {t} takes {h!r} away, ' + (f'which lasts until {end}' if h in L else f'cast there at {t0}, if that is not over') + ': one actor carries one graphic. ' + ('Lay one of them on the ground: "at": {"boss": [x, y]}' if who == 'boss' else 'Lay one of them on the ground at a mark')))
            on[who] = (g, t)
    return out


def idle_clips(f):
    """His clips that nothing in the fight plays."""
    b = f['boss']; T = [r for a in f['attacks'].values() for r in a['timeline']] + [r for k in ('half', 'asleep', 'death') for r in f.get(k, {}).get('timeline', [])]; used = {r.get('clip') for r in T} | {b.get('death'), b.get('block'), *(q.get('block') for q in b.get('forms', [])), f.get('half', {}).get('clip')}
    return [n for n in b['clips'] if n not in used and n not in ('idle', 'walk', 'run')]


def soon(f):
    """[(attack, ticks, needed)]: blows that come too soon after their sign for a middling visitor: four ticks for a prayer, five for one to be left on foot (craft/encounter.md), six when two steps are needed: a square of a tile round one, a lane three wide."""
    out = []
    for n, a in f.get('attacks', {}).items():
        T = a.get('timeline', []); D = [r for r in T if r.get('do') == 'damage']; S = [r['tick'] for r in T if r.get('do') in ('anim', 'graphic')]
        if not D or not S or not a.get('tell') and not any(isinstance(r['where'], dict) and 'beside' not in r['where'] for r in D): continue          # a plain blow without a line is prayed against by habit
        W = [r['where'] for r in D if isinstance(r['where'], dict) and 'beside' not in r['where']]; feet = bool(W) and not a.get('pray')
        deep = any(w.get('tiles', 0) >= 1 for w in W) or any('outline' in w and min(max(q[i] for q in w['outline']) - min(q[i] for q in w['outline']) for i in (0, 1)) >= 3 for w in W)
        need, got = (6 if deep else 5) if feet else 4, min(r['tick'] for r in D) - min(S)
        if (feet or a.get('pray')) and got < need: out.append((n, got, need))
    return out


def goes_by(f):
    """Attacks along a lane from him that is narrower than he is, when he does not step before the visitor first ("before"): whoever strikes him from his corner is never in it."""
    n = f.get('boss', {}).get('size', 1); out = []
    for k, a in f.get('attacks', {}).items():
        L = [r['where']['outline'] for r in a.get('timeline', []) if r.get('do') == 'damage' and isinstance(r.get('where'), dict) and 'outline' in r['where'] and r['where'].get('of') == 'boss']
        if L and 'before' not in a and max(x for o in L for x, _ in o) - min(x for o in L for x, _ in o) < n: out.append(k)
    return out


def shut(export, f):
    """The tiles of the fight's floor on which something of the place stands that lets nobody through: pieces of the game (their own definition says so) and `solid` ones of ours. A visitor cannot step there, whatever
    fight.json counts as floor; ways reckoned over them are none."""
    from .asset import game
    p = next(iter(sorted(Path(export).glob('*/room.json'))), None)
    if p is None: return set()
    r = json.loads(p.read_text(encoding='utf8')); F = f['place']['floor']; own = {}
    F = {tuple(q) for q in F} if isinstance(F, list) else {(x, y) for x in range(int(F['middle'][0] - F['radius']) - 1, int(F['middle'][0] + F['radius']) + 2) for y in range(int(F['middle'][1] - F['radius']) - 1, int(F['middle'][1] + F['radius']) + 2) if (x - F['middle'][0]) ** 2 + (y - F['middle'][1]) ** 2 < F['radius'] ** 2}          # the plugin's own measure
    for q in p.parent.glob('tsps/server/plugins/world/data/unified/*.json'): own.update({d['id']: d['fields'] for d in json.loads(q.read_text(encoding='utf8'))['definitions'] if d['kind'] == 'loc'})
    asleep = {(q[1], q[3], q[4]) for m in (f.get('when', {}), r.get('when', {})) for q in m.get('wake', [])} if f.get('asleep') else set()          # what gives way when he gets up is in nobody's way in the fight
    out = {(t[0], t[1]) for t in r.get('tiles', []) if t[2].get('block') and not any(t[3:])} & F
    for i, x, y, shape, turn, *plane in r['rows']:
        if shape not in (10, 11) or plane and plane[0] or (i, x, y) in asleep: continue
        if i in own: w, h, stops = own[i].get('sizeX', 1), own[i].get('sizeY', 1), own[i].get('clipType', 2)
        else: d = game().obj(i); (w, h), stops = d['size'], d.get('interact', 2)
        if turn % 2: w, h = h, w
        if stops: out |= {(x + a, y + b) for a in range(w) for b in range(h)} & F
    return out


def old_form(f):
    """The first fight.json there was (the Gaffer's, 22 December 2026) said the same under other names. What is data in it is moved to its place; what is words stays and `lacks` names it."""
    if 'rotation' not in f: return f
    b, p, o = f['boss'], f['place'], {}; R = f['rotation']; st = f.get('room_states', {}); sets = dict(st.get('sets', {})); when = {}
    def turn(s, cycle): return [[cycle, st['objects'][k]['idle'], st['objects'][k][v], *st['where'][k]['tile'], st['where'][k]['shape'], st['where'][k]['rotation'], False] for k, v in s.items()]
    for n, s in sets.items(): when[n] = turn(s, 0)
    if f.get('death', {}).get('room'): when['death'] = [r for q in f['death']['room'] for r in turn(q['set'], 30 * q['tick'])]
    def row(r):
        r = {k: v for k, v in r.items() if k != 'note'}; d = r.get('do')
        if d == 'room': return dict(tick=r['tick'], do='scene', scene=r['set'])
        if d == 'check_prayer': return dict(tick=r['tick'], do='pray')
        for a, z in (('delay_cycles', 'delay'), ('flight_cycles', 'flight'), ('start_height_units', 'up'), ('end_height_units', 'to_up'), ('on', 'at'), ('tile', 'at'), ('to', 'where')):
            if a in r: r[z] = r.pop(a)
        return r
    o = dict(name=f['name'], where=f.get('where'), boss=dict(size=b['size'], forms=[dict(npc=b['npc'])] + ([dict(npc=b['npc_below_half'])] if 'npc_below_half' in b else []), clips={k: dict(seq=c['seq'], cycles=c['cycles']) for k, c in b['clips'].items()}, death=f['death'].get('clip')),
             place=dict(spawn=p['boss_spawn_south_west'], arrive=p['player_arrives'], leave=p.get('way_in'), stands=p['boss_may_stand_south_west'], floor=dict(middle=p['floor']['middle'], radius=p['floor']['radius'])),
             graphics=f['graphics'], order=R['order'], rest=R['rest_ticks_between'], attacks={}, death=dict(ticks=f['death']['ticks'], timeline=[dict(tick=0, do='scene', scene='death')] if 'death' in when else []), respawn=f['respawn']['after_ticks'], when=when)
    for n, a in f['attacks'].items(): o['attacks'][n] = dict(style=a['kind'], max=a['max_hit'], ticks=a['takes_ticks'], answer=a['answer'], two_players=a.get('two_players'), timeline=[row(r) for r in a['timeline']])
    return o


def load(export, add=None):
    f = old_form(json.loads((Path(export) / 'fight.json').read_text(encoding='utf8'))); room = next(iter(sorted(Path(export).glob('*/room.json'))), None)
    if room: own = json.loads(room.read_text(encoding='utf8')).get('when', {}); f['when'] = {**{k: [[*r[:7], bool(r[7])] for r in L] for k, L in own.items()}, **f.get('when', {})}          # what the lair says of a moment holds as long as the fight says nothing else of it: nobody has to copy it
    return fill(f, json.loads(Path(add).read_text(encoding='utf8'))) if add else f


def _long(v, cycles):
    """How long a clip is after "stretch": the number, or for {"before": 36, "to": 120} what comes before cycle 36 made 120 long and the rest as it was."""
    return cycles - v['before'] + v['to'] if isinstance(v, dict) else v


def _slow(b, long):
    """The same keys over `long` cycles; or only those before a cycle: a warning made longer, the blow as quick as it was."""
    from .codec import animlib as A
    from .rig import longer
    q = A.decode_sequence(b); q['lengths'] = longer(q['lengths'], long); return A.encode_sequence(q)


def _sound(b, L):
    """seq.dat with these sounds: the key that shows at that cycle is cut in two there, so that the sound begins on the cycle."""
    from .codec import animlib as A
    q = A.decode_sequence(b); loops = q.get('loop_frames', -1) not in (-1, None); new = list(q.get('sounds') or [])
    if q.get('cached_animation') is not None: raise SystemExit('sounds: a sampled clip carries none; the server has to send it')
    for t, n, far, near in sorted(L):
        t = max(t, 1)                                                                # this client never asks for a sound that lies on a clip's first key
        if not 0 <= t < sum(q['lengths']): raise SystemExit(f'sounds: {n} at cycle {t} lies outside the clip ({sum(q["lengths"])})')
        i = at = 0
        while at + q['lengths'][i] <= t: at += q['lengths'][i]; i += 1
        if t > at and not loops: q['lengths'][i:i + 1] = [t - at, at + q['lengths'][i] - t]; q['frames'].insert(i, q['frames'][i]); i += 1; new = [(r[0] + (r[0] >= i), *r[1:]) for r in new]
        new.append((i, n, 100, 1, far, near))
    q['sounds'] = sorted(new); q.pop('ops', None); return A.encode_sequence(q)


def _change(store, a, how):
    """A clip in the asset store with its seq.dat changed: it gets a new name, made of its bytes."""
    old = store / a['file']; files = {p.relative_to(old).as_posix(): p.read_bytes() for p in old.rglob('*') if p.is_file()}; b = how(files['seq.dat'])
    if b == files['seq.dat']: return
    files['seq.dat'] = b; h = hashlib.sha256(); [h.update(n.encode() + bytes(1) + str(len(files[n])).encode() + bytes(1) + files[n]) for n in sorted(files)]; h = h.hexdigest()[:32]; new = store / 'animation' / h
    for n, q in files.items(): (new / n).parent.mkdir(parents=True, exist_ok=True); (new / n).write_bytes(q)
    a.update(file=f'animation/{h}', hash=h, size=sum(map(len, files.values())))


def _wears(export, npc, folder=None):
    """The folder that holds the npc of one of his forms; or, for a folder, whether it holds one of them."""
    f = json.loads((Path(export) / 'fight.json').read_text(encoding='utf8')); of = {d['id']: p.parents[6].name for p in Path(export).glob('*/tsps/server/plugins/world/data/unified/*.json') for d in json.loads(p.read_text(encoding='utf8'))['definitions'] if d['kind'] == 'npc'}
    return of.get(npc) if folder is None else folder in {of.get(q['npc']) for q in f['boss']['forms']}


def adopt(export, dest, add=None, first=None, square=SQUARE, put=()):
    """-> the encounter, moved. put: [(object id, 'arrive' | 'leave' | (x, y) beside it is not moved)]: objects of the server's own to stand in the room (a way out)."""
    from . import mapout
    from .export import ending
    export, dest, first = Path(export), Path(dest), {**FIRST, **(first or {})}; f = load(export, add); bad = lacks(f)
    if bad: raise SystemExit('fight.json cannot be played yet:\n' + '\n'.join(f'  {p}: {w}' for p, w in bad))
    if dest.exists() and any(dest.iterdir()) and not (dest / 'encounter.json').exists(): raise SystemExit(f'{dest} is not empty and holds no encounter of ours: choose a new folder')
    parts = sorted(p.parents[2] for p in export.glob('*/tsps/merge/custom-definitions.json')); shutil.rmtree(dest, ignore_errors=True); S = dest / 'server'; D = S / 'plugins/world/data'; (D / 'unified').mkdir(parents=True); (D / 'encounters').mkdir(); (dest / 'merge').mkdir()
    assets, defs, slug = [], {}, re.sub(r'\W+', '_', f['name'].lower()).strip('_')
    for p in parts:
        assets += [(p, a) for a in json.loads((p / 'tsps/merge/custom-definitions.json').read_text(encoding='utf8'))['assets']]
        for q in sorted((p / 'tsps/server/plugins/world/data/unified').glob('*.json')): defs[f'{slug}__{p.name}__{q.stem}'.replace('-', '_')] = json.loads(q.read_text(encoding='utf8'))
    old = {k: sorted({a['id'] for _, a in assets if a['kind'] == k}) for k in ('model', 'animation', 'graphic')}
    for k in ('npc', 'loc'): old[k] = sorted({d['id'] for j in defs.values() for d in j['definitions'] if d['kind'] == k})
    sampled = [r for j in defs.values() for L in j.get('sampled', []) for r in (L if isinstance(L, list) else [L])]; old['animation'] = sorted({*old['animation'], *(int(r['id']) for r in sampled)})
    N = {k: {v: first[k] + i for i, v in enumerate(L)} for k, L in old.items()}; to = lambda k, v: N[k].get(v, v) if isinstance(v, int) else v                # an id that is not ours is the game's and stays
    seen = {}; assets.sort(key=lambda q: q[0].name != _wears(export, f['boss']['forms'][0]['npc']))          # his first form first
    for p, a in assets:
        k = a['kind'], a['id']
        if k in seen and seen[k]['hash'] != a['hash'] and k[0] == 'animation' and _wears(export, None, p.name): continue          # a second form exported with the same numbers: a hand's breadth here and there, because it is larger. He has one set of clips, that of his first form
        if k in seen and seen[k]['hash'] != a['hash']: raise SystemExit(f'{a["kind"]} {a["id"]} is two different things: {seen[k]["name"]} and {a["name"]}')
        if k in seen: continue
        seen[k] = a; src, dst = p / 'tsps/server/data/assets' / a['file'], S / 'data/assets' / a['file']; dst.parent.mkdir(parents=True, exist_ok=True); shutil.copytree(src, dst, dirs_exist_ok=True) if src.is_dir() else shutil.copy(src, dst)
    of = {**{n: c['seq'] for n, c in f['boss']['clips'].items()}, **{n: next(a['animation'] for a in seen.values() if a['kind'] == 'graphic' and a['id'] == g['id']) for n, g in f['graphics'].items()}}
    def all_(n): g = f['graphics'].get(n, {}).get('turned') if n not in f['boss']['clips'] else None; return {of[n], *(a['animation'] for a in seen.values() if a['kind'] == 'graphic' and a['id'] in (g or []))}          # a graphic that points four ways is four: only the one to the south was slowed
    def twins(k): L = f.get(k, {}); return {**{q['graphics'][n]: v for q in f['boss']['forms'] for n, v in L.items() if n in q.get('graphics', {})}, **L}          # what is said of a graphic goes for the one that stands for it in another form
    for n, long in twins('stretch').items():
        if n not in of: raise SystemExit(f'stretch: no clip or graphic {n}')
        for a in seen.values():
            if a['kind'] == 'animation' and a['id'] in all_(n): _change(S / 'data/assets', a, lambda b, long=long: _slow(b, long))
        if n in f['boss']['clips']: f['boss']['clips'][n]['cycles'] = _long(long, f['boss']['clips'][n]['cycles'])
    for n, L in twins('sounds').items():
        if n not in of: raise SystemExit(f'sounds: no clip or graphic {n}')
        for a in seen.values():
            if a['kind'] == 'animation' and a['id'] == of[n]: _change(S / 'data/assets', a, lambda b, L=L: _sound(b, L))
    late = {a['animation'] for a in seen.values() if a['kind'] == 'graphic'}; dead = f['boss']['clips'][f['boss']['death']]['seq']                # clips exported before `export` saw to their ends
    for a in seen.values():
        if a['kind'] == 'animation' and (a['id'] in late or a['id'] == dead): _change(S / 'data/assets', a, lambda b, a=a: ending(b, a['id'] in late, a['id'] == dead))
    from .codec import animlib as A
    f['heard'] = sorted({q[1] for a in seen.values() if a['kind'] == 'animation' for q in A.decode_sequence((S / 'data/assets' / a['file'] / 'seq.dat').read_bytes()).get('sounds') or []})            # fetched before the fight, or the first time each is late
    many = Counter((a['kind'], a['name']) for a in seen.values()); called = lambda a: (a['name'] if a['name'].startswith(slug) else f'{slug}_{a["name"]}') + (f'_{to(a["kind"], a["id"])}' if many[a['kind'], a['name']] > 1 else '')          # two effects called alike ("full length" in both forms): the server would throw all its custom animations away
    rows = [{**a, 'id': to(a['kind'], a['id']), 'name': called(a), **{q: to(q, a[q]) for q in ('model', 'animation') if q in a}} for a in seen.values()]; (dest / 'merge/custom-definitions.json').write_text(json.dumps(dict(assets=rows)), encoding='utf8')
    deep = lambda v, k: [deep(q, k) for q in v] if isinstance(v, list) else to(k, v)
    for n, j in defs.items():
        for d in j['definitions']:
            if d['kind'] == 'npc' and d['id'] in [q['npc'] for q in f['boss']['forms']]: d['fields'].update(name=f['name'], combatLevel=f['boss'].get('level', 100))                                # not "The Old Crossing below half"; and "(level-168)" in the menu, as every creature of the game has. Above the visitor's own level "Attack" then lies behind the right button, unless their setting says otherwise (varp 1306)
            if d['kind'] == 'npc' and d['id'] == f.get('asleep', {}).get('npc'): d['fields'].update(actions=[None] * 5, name='null')          # or the mouse says "Attack Old bridge" over a bridge
            d['id'] = to(d['kind'], d['id'])
            for q, v in d['fields'].items():
                if q in ('models', 'modelIds', 'chatheadModelIds'): d['fields'][q] = deep(v, 'model')
                elif q == 'seqId' or q.endswith('SeqId'): d['fields'][q] = to('animation', v)
        for L in j.get('sampled', []):
            for r in L if isinstance(L, list) else [L]: r['id'] = to('animation', r['id']); r['modelId'] = to('model', r['modelId'])
        j.pop('pets', None)          # a pet's row names an item, and items are not adopted: with its maker's numbers it would claim somebody else's
        j['combat'] = {str(to('npc', int(i))): {q: to('animation', v) if q.endswith('Anim') else v for q, v in c.items()} for i, c in (j.get('combat') or {}).items()}
        (D / 'unified' / f'{n}.json').write_text(json.dumps(j), encoding='utf8')
    # the room, and every place with it
    move = (0, 0); room = next((p / 'room.json' for p in parts if (p / 'room.json').exists()), None)
    if room:
        j = json.loads(room.read_text(encoding='utf8')); was = json.loads((export / 'map.json').read_text(encoding='utf8'))['origin'] if (export / 'map.json').exists() else [0, 0]
        for r in j['rows']: r[0] = to('loc', r[0])
        j['own'] = {k: to('loc', v) for k, v in j['own'].items()}; j['actors'] = [[to('npc', r[0]), *r[1:]] for r in j.get('actors', [])]; j['when'] = {k: [[r[0], to('loc', r[1]), to('loc', r[2]), *r[3:]] for r in L] for k, L in j.get('when', {}).items()}
        (dest / 'room.json').write_text(json.dumps(j), encoding='utf8'); X, Y = mapout.one_square(dest / 'room.json', square); move = X - was[0], Y - was[1]; m = mapout.Map(); m.stamp(dest / 'room.json', (X, Y)); go = lambda t: [t[0] + move[0], t[1] + move[1]]
        for lid, where in put: m.put(lid, *go(f['place'][where] if isinstance(where, str) else where))
        f['squares'] = m.write(S / 'data/regions'); f['stills'] = [[a, X + x, Y + y, r, z] for a, x, y, r, z in j['actors']]; own = mapout.swaps(dest / 'room.json', (X, Y)); f['when'] = {**own, **{k: [[r[0], to('loc', r[1]), to('loc', r[2]), *(go(r[3:5]) if not r[7] else r[3:5]), *r[5:]] for r in L] for k, L in f.get('when', {}).items()}}          # what the fight says of a moment goes before what the lair says of it: it may have added the ground
        P = f['place']; [P.update({k: go(P[k])}) for k in ('spawn', 'arrive', 'leave')]; P['stands'] = [go(q) for q in P['stands']]; P['floor'] = {**P['floor'], 'middle': go(P['floor']['middle'])} if isinstance(P['floor'], dict) else [go(q) for q in P['floor']]
    if f.get('asleep', {}).get('npc') is not None: f['asleep']['npc'] = to('npc', f['asleep']['npc'])          # whole4: what stands there while he sleeps
    Z = f.get('asleep') or {}
    if room and Z.get('face'): Z['face'] = go(Z['face'])          # left on the maker's own map he lay looking at a corner of the world, and jumped round when he got up
    if room and Z.get('flock'): Z['flock'] = [[q[0], *go(q[1:3])] for q in Z['flock']]
    for n, q in f.get('others', {}).items():
        q['npc'] = to('npc', q['npc']); q['clips'] = {k: {**c, 'seq': to('animation', c['seq'])} for k, c in q.get('clips', {}).items()}
        if room: q.update({k: go(q[k]) for k in ('at', 'face') if q.get(k)})
        for m, j in defs.items():
            for d in j['definitions']:
                if d['kind'] == 'npc' and d['id'] == q['npc']: d['fields'].update(name=q['name'], actions=['Talk-to' if (Z.get('talk') or {}).get('with') == n else None, None, None, None, None]); (D / 'unified' / f'{m}.json').write_text(json.dumps(j), encoding='utf8')
    if room and Z.get('act'): Z['act'].update({k: go(Z['act'][k]) for k in ('at', 'face') if Z['act'].get(k)})
    if (Z.get('act') or {}).get('on') is not None:
        hill = Z['act']['on'] = to('loc', Z['act']['on']); d = [(n, j, d) for n, j in defs.items() for d in j['definitions'] if d['kind'] == 'loc' and d['id'] == hill]
        if not d: raise SystemExit('asleep.act.on: no object of ours in the room has this number')
        for n, j, q in d: q['fields'].update(actions=[Z['act'].get('verb', 'Touch'), None, None, None, None]); q['fields'].pop('clipType', None); (D / 'unified' / f'{n}.json').write_text(json.dumps(j), encoding='utf8')          # and solid: one walked through the hill
    if (h := (f.get('half') or {}).get('hand')):
        h['on'] = to('loc', h['on']); like = {h['on'], *(r[2] for r in f.get('when', {}).get(h.get('scene'), []) if r[1] == h['on'])}; d = [(n, j, d) for n, j in defs.items() for d in j['definitions'] if d['kind'] == 'loc' and d['id'] in like];          # what it turns into as he closes is used the same way
        h.update({k: go(h[k]) for k in ('at', 'face') if room and h.get(k)})
        if not d: raise SystemExit('half.hand.on: no object of ours in the room has this number')
        for n, j, q in d: q['fields'].update(actions=[h.get('verb', 'Open'), None, None, None, None]); q['fields'].pop('clipType', None); (D / 'unified' / f'{n}.json').write_text(json.dumps(j), encoding='utf8')
    B = f['boss']; B['forms'] = [{**q, 'npc': to('npc', q['npc'])} for q in B['forms']]; B['clips'] = {n: {**c, 'seq': to('animation', c['seq'])} for n, c in B['clips'].items()}; f['graphics'] = {n: {**g, 'id': to('graphic', g['id']), **({'turned': [to('graphic', q) for q in g['turned']]} if 'turned' in g else {})} for n, g in f['graphics'].items()}; f['key'] = slug
    f['ids'] = {k: [min(q.values()), max(q.values())] for k, q in N.items() if q}; t = json.dumps(f, indent=1); (dest / 'encounter.json').write_text(t, encoding='utf8'); (D / 'encounters' / f'{slug}.json').write_text(t, encoding='utf8'); return f


def main(a):
    from .options import split
    a, o = split(a, ('add', 'with', 'npc', 'seq', 'spot', 'model', 'object', 'square', 'below', 'out', 'stills', 'zoom', 'from', 'to', 'close', 'turn', 'world', 'plugin', 'json'))
    if len(a) < 2 or a[0] not in ('begin', 'check', 'rehearse', 'adopt', 'film', 'same'): print(__doc__); return
    if a[0] == 'same': from . import same; return same.main(a, o)
    if a[0] == 'rehearse': from . import rehearse; rehearse.main(a, o); return
    if a[0] == 'begin': begin(a[1]); return
    if a[0] in ('film', 'adopt', 'check'): [print(f'OLD: the last build of {n} FAILED ({w}); what lies here was made by an earlier one') for n, w in failed(a[1])]
    if a[0] == 'film':
        from . import fightfilm
        if a[2:] and a[2] not in ('right', 'wrong'): raise SystemExit('encounter film EXPORT right|wrong')
        fightfilm.film(a[1], a[2] if a[2:] else 'right', o.get('below') == 'half', o.get('out'), [int(q) for q in o['stills'].split(',')] if 'stills' in o else None, float(o.get('zoom', 1.5)), add=o.get('add'), span=(int(o['from']), int(o['to'])) if 'from' in o else None, close=float(o.get('close', 1)), view=(int(o.get('turn', 100)), 270)); return
    if a[0] == 'check':
        bad = lacks(load(a[1], o.get('add'))); [print(f'{p}: {w}') for p, w in bad]; bad or Path(a[1]).is_dir() and [print(w) for w in clash(a[1], load(a[1], o.get('add')))]; q = [] if bad else idle_clips(load(a[1], o.get('add'))); T = set() if bad else shut(a[1], load(a[1], o.get('add'))); T and print(f'{len(T)} tiles of the floor are under something solid, or the map lets nobody in there: {sorted(T)[:8]}{" .." if len(T) > 8 else ""}. Take them out of place.floor (encounter.shut) and reckon place.stands again'); F = load(a[1], o.get('add')); bad or [print(f'HURRY when.{k}: {n} pieces with a clip change at cycle {c} and the next change follows in under 90: a live client shows none of it (craft/server.md, "A room that comes down")') for k, c, n in hurried(a[1], F)]; bad or [print(f'{n}: the blow comes {g} ticks after its sign; whoever has to answer it needs {w}') for n, g, w in soon(F)]; bad or [print(f'{n}: its lane is narrower than he is and he does not step before them first ("before"): it goes by whoever stands at his corner') for n in goes_by(F)]; F.get('place', {}).get('walks') and not F['place'].get('turns') and print('he walks without "turns": true: a blow that follows a step may begin while he still turns round. rehearse says whether it does (LOOKS AWAY)'); q and print(f'nothing in the fight plays: {", ".join(q)}' + (' (a clip for the change to his second form goes into "half")' if len(load(a[1], o.get('add'))['boss']['forms']) > 1 and 'half' not in load(a[1], o.get('add')) else '')); from .export import stale; old = stale(a[1]); [print(f'{n}: its model or clips were changed after this export: export it again') for n in old]; lost = [] if bad else wipes(load(a[1], o.get('add')), a[1]); [print(f'LOST {p}: {w}') for p, w in lost]; print(f'{len(bad)} things missing' if bad else f'it can be played, but {len(lost)} graphics are wiped out before they are over' if lost else 'it can be played'); return int(bool(bad or old or lost or failed(a[1])))
    f = adopt(a[1], a[2], o.get('add'), {k: int(o[q]) for q, k in (('npc', 'npc'), ('seq', 'animation'), ('spot', 'graphic'), ('model', 'model'), ('object', 'loc')) if q in o}, tuple(int(q) for q in o['square'].split(',')) if 'square' in o else SQUARE)
    print(f"{f['name']}: ids {f['ids']}, squares {f.get('squares')}, he begins at {f['place']['spawn']}, a visitor at {f['place']['arrive']}")
