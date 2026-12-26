# Skeletons and motion

Read `METHOD.md` and the chapter of your creature first. One client cycle is 20 ms, 30 cycles a game tick, 128 units a tile. A clip is a list of keys (poses), each held for some cycles. Measured: 94 real creatures of two tiles and up, 148 attacks; on two legs 78 blows, 37 deaths; on four 45 deaths, 15 casts. "Found 3 of 8" is explained in `START.md`.


> **26 December: every "found N of M" in this chapter has fallen** (`craft/blind.md`, top): the line-up it came from does not see movement. The rules that rest on MEASURING real clips stand (step, bend, holds, turns, what hangs), the choices that rest on counts (which strike, springs, vaults, deaths) are open again. What the way that sees says so far (`archaeology/W11-construction/motion2`): **four hand-made attacks of 22 to 24 December were found 16 times of 16 on any body.** Why, was first told wrongly here (from twelve clips: "too long, too much rest, half the speed"). Beside 205 real attacks since 2019 length, longest rest and speed of our old ones are ordinary. What stands out is two things TOGETHER: at rest for most of the clip, and most of the way done in its fastest tenth. `check` calls it IN JERKS: 8 of 100 real attacks, a third of all our hand-made ones, all those four. It is a sign, not the cause. The cure is below, "Mending an old attack". Clips made in the evening of the 25th, sixty cycles given and every key looked at from two sides, were not found (6 and 4 of 16). A new movement: one sentence, 60 to 65 cycles, two makers five minutes each, the pair decides. **A sound clip does not save a body:** with the same real clip on both, four bodies of ours were found 14 of 16.

## The order of work

1. **Which skeleton** (table below), and `osrs.py joints X`: turn every joint alone and look before you animate.
2. **Idle and walk:** `carriage` and `gait`, then `strut` for the upper body. `osrs.py walk X`.
3. **The attack, whole from a real one:** `strike` on four legs, `blow` on two. It is the clip that gives ours away.
4. **For a boss** the warnings and specials, with `onto` laid under your own keys; `cast` for what he lets go.
5. **Being hit** (clip `block`) and **death** (`fall`, or `lay` for an odd body).
6. `osrs.py motion X attack PEER SEQ` for each clip beside a real one, `osrs.py check X`, then the new clip against the old one: `osrs.py pair OLD NEW OUT --clip attack` (`craft/blind.md`).

`R` is the skeleton, `s` the skin; `idle(0)` is your own function that returns the idle pose at a cycle. At work: `examples/ferryman/clips.py`, `examples/cairnback/build.py`.

## The rules

**No idle stands like a doll (26 December).** "Perfectly symmetrical rest stance, the others look posed" was said most often against four sound animals of ours. One foot of each pair a little ahead, the weight on one side, the head a few degrees aside: one line a leg in the idle, and even plates and quills made uneven (`trials/2026-12-26-holdfast/CREATURES.md`). *Said by judges in so many words, and right to the eye; that it helps is NOT shown: the counts behind it (12 of 16, then 7 of 17) came from the blind line-up.* For a movement that must TELL something (wind, a weight, sleep) try three crude idles on five judges, "what is happening here?", before you make one well.

1. **Walk: leave the footfalls to `gait`.** Give every leg the phase `None`. A real fore foot follows the hind foot of its own side by 0.42 of a stride: they meet under the belly and part again.
2. **A walk is not done without `strut`:** with `gait` alone the hips bob, sway and turn as real ones do, but neck, head, tail, load and lifted feet move too little (a moment changes .12, real .17), and that is called "a rigid block, only the legs go". `strut` (`osrskit.onto`) lays a real walker's hips, chest and head under yours, the standing feet stay: `strut(R, s, 'walk', 'lynx', back, ...)`, the rest as in `onto`; or `bear`, `drake`, `jaguar`; two legs `giant`, `minotaur`, `demon`, `avatar`. Six walks: found 15 of 18, then 8 of 18; a ram 4 of 8, then 1 of 8. A trunk without a bend stays found (3 of 4).
3. **Attack: the whole body goes, and the feet go with it.** Nearly nine in ten real ones step, leap or rear. `strike` does it on four legs, `blow` on two.
4. **An attack is never one pose that pops up, and never one block that tips.** A judge sees eight moments of it; `osrs.py check` prints what they show, in shares of the body's own spread:
   - **step**, how much the pose changes from one moment to the next. The middle half of the real ones .30 to .60, nine in ten over .25. Ours under .15 were found 26 of 30, over .42 3 in 10;
   - **bend**, how much of it is the body changing SHAPE. Real ones .27 to .45, nine in ten over .22. Ours under .13: 37 of 53. (The clam bends .17 and was never found; the Toothwalker's old vault had the best numbers of all and was.)
   He sinks and turns AWAY first and is seen doing it; one paw, foot or fist leads, never both alike; chest, head and hips point different ways; he goes past the mark, lies low, comes back over the stance; what hangs on (tail, ears, load) comes late. So take the WHOLE of a real attack of an animal built like yours, every key of hips, chest, head, feet and hands, not its trunk or its timing: `strike` and `blow` do (`trials/2026-12-22-blow/round2`: thirteen pieces, found 56 of 72, then 9 of 58), or draw the blow by hand to the same rules, 66 to 76 cycles (four new bosses 2 of 48).
   Off the floor in one pose for three moments (`vault`, `jump`) is found 6 of 8.
5. **Change the outline within the first 10 cycles,** or no attack can be told from the next.
6. **Even holds, few keys:** real walks have 8 to 20 a stride, real attacks 12 to 28.
7. **Plant the feet in every clip** (`R.plant`). **A leg must REST bent,** hip to foot .95 of its length or less, or it cannot step: `write` names the leg that hangs in the air (FAULT). `bend`: 1 where its middle joint points backward at rest (hock, elbow), -1 forward (knee). An action starts within 35 units of the idle: `stand=idle(0)`.

## A four-legged beast in twenty lines

```python
from osrskit.rig import Rig, gait, carriage, strike, blow, fall, cast, more, key      # and: from osrskit.onto import onto, strut;  from osrskit.down import course, Body
legs = [(['FL0','FL1','FL2'], (59,0,-41), None, -1), ...]  # joints, foot at rest, phase None, bend
back = 249  # height of the back, not of horns or load
base = carriage(legs, back, 'heavy', between=['loin'], neck=['neck'], head='head', tail=['tail'])  # or 'light', 'biped'
g = gait(R, legs, 48, 4.0, .6, .1 * back, lambda u: more(base(u), jaw=(-2, 0, 0)))  # cycles a stride, units a cycle, share of it a foot stands, foot lift, the rest of the pose
R.sampled('walk', g, 48, 3); print(g.reach)  # over 1.05: shorter cycle, or a larger low= in carriage
a = strike(R, legs, back, 'maul', between=['loin'], stand=idle(0), neck=['neck'], head='head', tail=['tail'])   # k= how far, flex= how much it bends, drive= how far it throws itself forward, side=-1, length=, hit=
def attack(t): return more(a(t), jaw=(key(t, (0,0), (a.top,-26), (a.hit,-4), (a.length,0)), 0, 0), ear=a.drag(t, 'head', period=14))  # drag: what hangs on, swung by the body
R.clip('attack', a.length, {t: attack(t) for t in a.times}, hold=a.hold, ease='hold', priority=6)
```

**Which strike.** `maul` (Callisto: sinks, heaves up, one paw high, falls on you, lies low) suits most, 5 of 26, and so six beasts had it: keep it for bears. By the animal, found of 6: ram `toss` 1 (the great bull), boar `ram` 2, on two arms `surge` 2 (aquanite) and `flop` 3 (cave lizard), any that rears `paw` 2 (catablepon). A wolf's, which only dips and slides, was found 5 of 6. On one bear, found of 4: `swat`, `gore`, `pounce` 0, `sit`, `ram` 1, `hop` 2, `vault` 3. `stamp` bends too little; `snap`, `charge`, `swipe`, `chop4` 3 to 5 of 8.
**The body must be able to bend:** a loin joint between hip and chest, `flex` is 1 as the real one does it (it was 1.2 until 26 December); 1.5 and more on a barrel. Nine moves were misread and are read anew (`swipe`, `pounce`, `stamp`, `ram`, `paw`, `drake`, `rake`, `chop`, `toss`; the head of `jump`, the hips of `rising`): a left fore leg copied from the right, a dead arm, hips turned over within one key. Not checked, for want of a rig that shows the game's pose: `maul`, `swat`, `gore`, `vault`, `swing`, `bolt`, `thrust`, `stomp`, `quake`, `howl`, `pound`, `breathe`, `smash`, `cast`.
Two arms and a tail on the floor (Kype, Dredgemaw) go the same way: `names=['FL', 'FR']`, no hind legs. Any body at all: by hand, each part 1 to 6 cycles behind its parent (`trials/2026-12-22-creature-n-cliff-filcher`).

## Two legs: `blow`

`carriage(..., 'biped')` gives the walk. For an attack **name the kind of blow first**.

```python
b = blow(R, s, LEGS, ARMS, 330, 'swing', side=-1, between=['waist'], neck=['neck'], head='head', stand=idle(0))    # 330: the shoulders; side -1: the arm at -x
# then R.clip as for `strike`; b.top and b.hit time the jaw and the thing in the hand, b.drag the cloak
```

| Kind | What he does | From | Found, of 4 |
| --- | --- | --- | --- |
| `slam` | turns right away, one leg up, comes down with both and folds over it | Ancient Guardian | 0 |
| `chop`, `rake` | overhead; one claw across | Minotaur, Tormented Demon | 0, 0 |
| `swing` | across, with a step | Vet'ion | 1 of 2 |
| `rising` | ducks, up from below | Zilyana | 1 |
| `throw` | swings back low, lets go, sinks after it | Jal-Xil | 1 |
| `smash` | turns his back, then down, stays bent | Nex | 2 |
| `jump` | both fists, off the floor | Black demon | 3 |
| `thrust`, `stomp` | a low lunge; a foot | Colossus, Custodian | 4, 3 of 3 |

- **Size decides the feet.** One moves in 1 of 5 attacks at one tile, 3 of 4 at two, 9 of 10 from three up: up in the wind-up, down WITH the blow. Man-sized: `step=0, k=.5`.
- Hips first, then chest, hand last; the face stays on the player; wings, cloak and weapon a little later.
- `k`: how far the body goes. A deep sink makes a skirted or armoured one a heap: `k=.7`. One bent on its knuckles is better by hand: its face must open upward in the wind-up.

## The second round (26 December, `trials/2026-12-26-three-creatures`)

Three creatures out of paintings STOOD better than they moved: two fresh critics apart gave 7.5 to 8 for the stance, 5 to 6 for attack and walk. They were asked for the three worst PLACES of each clip and named nearly the same ones; 13 to 31 minutes on these alone, and the second version was taken 12 of 12. So: when all clips stand, two critics who do not know each other, three places each, mend those and nothing else, then `osrs.py pair OLD NEW OUT --clip attack`.

## Mending an old attack

A creature's own idea is worth more than a real move laid on it. Three of ours were given `rake` and `chop` whole: taken 2 of 15 beside their own OLD attacks ("a swing that belongs to another body", "he shows his back", "the hammer never comes down"). `strike` and `blow` suit a body built like the one they come from. What worked (`archaeology/W11-construction/mend/scripts/p5/third.py`; Warden, Knellkeeper, Gravel's master):

1. **Keep his own poses and the pace of the blow.** Cut only the dead time: at most 6 cycles before he moves, 8 to 10 down after the blow. 60 to 64 cycles in all.
2. **The body does it, not the arm.** Read a real one of the same build and go as far, in shares of the shoulder's height: hips .2 to .3 up and down (sink, rise, drop), .3 forward, a foot lifted .15 to .3 and set down .2 to .35 ahead WITH the blow, chest turned 75 to 95 degrees. Ours had .07, .16, .02 and 55 to 75.
3. **While he waits, something goes on** (in a short attack; in a warning he stands still, point 10)**:** cloth, free arm, ears 2 to 5 cycles behind what carries them, hips one ahead. IN the blow nothing trails, or it goes soft.
4. **After the hit it swings on:** trunk 7 to 8 degrees down and back within 17 cycles, a load on its chain longer. It lies ON the ground: hands and load keep their height when the hips sink.

Points 1, 3, 4 alone: 0 of 24 beside a real one. With point 2: 24 of 24 beside the old one, 8 of 24 beside the real one.

**A tool does it now:** `osrs.py motion X attack` says how far hips, chest and feet go beside real ones; `osrs.py struck X attack --out DIR` gives what is missing, poses and hit kept; then `osrs.py pair X DIR OUT --clip attack`. Fourteen more went through it: ten taken, on two legs, on four and on none.

5. **Where feet and body are there already, leave it.** Cairnback, Pelagios' attack, Knell, Quoit: no difference seen.
6. **Never stretch the fall to be rid of JERKS.** 4 cycles to 7: "slow, without weight", 3 of 8. Cut the wait, not the blow.
7. **On four legs** a step of .45, less lag behind; chest and fore paw carry the blow, a real bear's hips hardly move. **Without legs** what carries the rest draws back and falls in; hands that stand stay, the others land together.
8. **A death keeps its rests.** The hold at the top of the yawn, the pauses between the slices: taken out, 5 of 8 and 1 of 8. Quicken the falls between them (Gravel's troll: 14 of 16).
9. **Ask twice before you believe a 7 of 8.** Two of them came back as 3 of 8, the same clip.
10. **A warning and its blow are one movement, and another one than a short attack.** Measure and make them together: `osrs.py motion X swipe_warn+swipe`, `osrs.py struck X swipe_warn+swipe --out DIR`. While he warns he stands dead still (point 3 does not hold here: creeping, breathing, a foot peeling off: 0 of 9), after the blow he stays down as long as he did; hips, step and turn come in the fall alone, foot and hips go back together. Look with `pair .. --from`, shortly before the blow, or a step looks like a slide. Run `check` over it before you ask: short legs put toes into the floor and no judge said so. Ask every one: of eight made this way four were taken (15, 15, 15 of 16, 12 of 12), four not (3, 4, 5, 5 of 8). If only the joint shows: `--join 24`.

## A special: `onto`

**Warning and impact are ONE movement:** up once at a real pace, to and fro at the top while the server waits, down in one piece on the hit, a long way back. Key your idea (wings that shut, a face that opens), then lay a real beast's body under it, last thing before `R.write`:

```python
onto(R, s, ['warn', 'slam'], 'heave', hit=120, back=330, neck=['neck'], head='head', limbs=[('thighL','shinL','footL'), ...], k=.5, hang={'tail': 24}, keep=['wingL', 'wingR'])   # hit: from the start of 'warn'
```

Names, lengths and holds stay; what stands stays; what hangs swings and is laid on the floor. `k` .4 to .65. Down: `heave` (aquanite), `pound`, `howl` (Scurrius), `smash` (Nex), `chop`, `chop4`, `jump`, `quake` (Sol). Let go: `cast` (Nex), `bolt` (Vet'ion), `breathe`, `drake`, `gore`, `pray`. Another animal for each; a real clip brings its habits (the giant toad turns in the air and was found with our skin on: `turn=.4`). Eight specials: found 11 of 18, then 5 of 36 (`trials/2026-12-22-blow/round3`). Look: `osrs.py lineup X OUT --special --clip warn,slam`.

**Before a rise the HIPS go, not the chest.** A bow of the chest was read as "no gathering"; hips down .22 and back .42 of the height within 15 cycles (Callisto's cub), then the bow, then up: 5 of 16, real ones there 8 of 16 (`trials/2026-12-23-whole-crossing`, `sunk` in boss/clips.py; `onto` does not do it for you).

**Hold a peak 12 to 14 cycles.** One of 5 cycles falls between two moments of the sheet, and no player sees it either. **A rigid shell is called "one block" whatever it does,** the game's own tortoise too (`craft/blind.md`): it is the build, not the blow. When the trunk cannot bend, let the neck go the other way: head away to one side, foot up on the other, both across at the hit. A real blow may be turned down: `strike(..., pelvis='shell', chest=None, k=.45, turn=.36)`, the one leg by hand over it.

**A long sign must live to its end.** Drawn back in a third of the time and held still for the rest: found 3 of 3 ("frozen while drawn back"); the same arm still winding, a foot lifted, the other arm at work to the last cycle: 2 of 6 (`trials/2026-12-24-tea-giant`). *Against:* six answers.

**A long back wants springs, not keys** (`trials/2026-12-23-one-that-got-away`, `boss/spine.py`): each joint follows the one before it, slower toward the tail, the fins step back one by one, a hop with every blow. Found by movement 7 of 7 before, three blows 1 of 10 after. *Against:* the sea, with the same springs, 2 of 2.
**A heavy barrel is not cured by springs** (`trials/2026-12-23-springs`): on the Unshorn springs alone were found 2 of 12 where the old clips were found 3 of 12. In fifteen real heavy beasts chest and head are NOT later than the hips in the blow (0; middle half 0 to 3 cycles); they bend more, the chest 80 degrees against the hips and the head 98 (his chest: 6 to 52), and turn on after the hips have stopped, without swinging back. So first make him BEND: stand up with the back, not against it; dig, throw and toss with all of him. *Against:* that version was found 12 of 32, the old one 13 of 32, real ones in his place 4 of 16. It is better in the large film; no judge has shown it.
**`R.follow`** is the call for both, last of all, over keys that are there: `R.follow(['butt_warn', 'butt'], ['pelvis', 'loin', 'chest', 'neck', 'head'], hit=128, lag=5, bend={'loin': 1.5, 'chest': 1.5}, feet=[l[0] for l in LEGS], hang={'tail': (18, 1.5, 40)}, floor=0, clear=['jaw'], skin=s)`. Name, length, holds, hit and standing feet stay. A coat of one skin swings 11 degrees at most, free locks 17; `floor` lifts a chin out of the ground. *Against:* where the legs are short of reach it does little (`reached` in what it returns).

**Stretch the wait and the rest, never the blow.** `length=` slows the fall with everything else ("floats down over a second"). Real speed from just before the hit to the lowest point, then let him lie: 3 of 6, then 1 of 6 (`trials/2026-12-23-whole-crossing`; hind feet that step came in the same version). A long warning: up in 40 to 50 cycles (within 30 if judges shall see it: their sheet shows the first 40), then sway while he waits, hips first; 80 cycles of rising is "slow, evenly staged".

**Legs that cannot bend** (tusks, horns, stilts, crutches): `osrskit.pegs`. `w = Pegs(R, s, {'tuskL': tip, ...}, slide=66)`, `w.stand(pose, {'tuskL': at})`: the body goes where the peg lets it. In a blow `strike(..., pegs=(w, {'FL': 'tuskL', 'FR': 'tuskR'}))` is not enough (10 of 20): **tell it by its steps** (`pegs.steps`). One peg set out, a hind foot brought up, the other peg carried across, the weight thrown from one onto the other, the trunk later piece by piece: gore 3 of 6, then 0 of 12.
**No body turns over whole:** a handstand was found 11 of 22 whatever was done to it; rearing up in two pulls and falling flat, for the same place in the fight, 1 of 10 (`trials/2026-12-22-moves3`). Against it: one body; he lost the one move nobody else has.

## Deaths: `fall`, and `lay` for the rest

```python
d = fall(R, s, LEGS, ARMS, 330, 'kneel', stand=idle(0), neck=['neck'], head='head')  # four legs: [] for ARMS, 'side', tail=['tail'], also=['jaw']; pace=1.3 to 1.8 for a big one
# R.clip as for `strike`, priority=10, loop_frames=1, with {'body.fade': key(t, (0, 0), (d.length - 36, 0), (d.length - 6, 1))} added
```

- **Nearly every real one goes UP first,** to cycle 20: the head to one and a half times its height, the front 35 degrees, on two legs the arms. Then ONE fast fall of 4 to 7 keys, a small rebound, still.
- **Two legs:** `kneel` (4 in 10 end a heap on knees and hands), `flat` (on the face, by way of the knees; an animal that goes stooped on two legs is tipped onto its nose by it: a death of its own with `lay`), `back` (over the heels, limbs in the air: the Troll).
- **Four legs:** `side`, more than half of 45: chest and rump fall TOGETHER in 13 cycles, a third of its height to one side, legs straight out. `sink`, a quarter: down over its feet, which slide out before and behind (`feet='fold'` for hooves). `fore`, `hind`: one end first, the other 20 cycles later; `stay=True` leaves the rump up. `back`: rears and goes over (dragon, rat).
- **What hangs low cannot sink:** send it over.
- Two in three fade, soon after they lie, in 20 to 30 cycles: `s.glow('body', 0)` before the first face, `R.fade('body', [s.glows['body']])`, full BY the last key (classic only). What turns upside down is dark: the light is baked while it stands.

**Any other body** (a fish on arms, a torso, a ray, half a tree, a wing): say roughly how it lies, `R.lay` finds how exactly: it weighs floor, stretched seams and parts inside each other against one another.

```python
p = {'hips': (24, 0, 172)}  # the big turns by hand: on its back
R.lay(p, s, {'hips': (25, 0, 14), 'chest': (14, 22, 10), 'armL': (50, 45, 60), ...}, root='hips')  # what may turn, and how far. down={joint: weight}: what must lie. pair=True: left names only. stretch=3 for a sheet
f = course(R, s, [(0, idle(0)), (24, reared), (37, belly, 'fall'), (54, buck), (64, p, 'fall'), (160, p)], 'hips', late={'tail2': 2, 'tail3': 4})  # osrskit.down: from pose to pose, never under the floor
```

Take the guess with the FACE in sight. What breaks in two is two bodies, each laid by itself (`Body(R, s, joints)`). Worked: `examples/kype`.

## Casts: `cast`

`c = cast(R, s, LEGS, ARMS, back, kind, stand=idle(0), ...)`, clip as above, the projectile leaves at `c.out`. It gathers, lets go in two keys and STAYS (to `c.until`); the feet stand. Two legs: `lift` (hands up), `push` (palms ahead), `both=False` for one arm. Four: `spit` (neck drawn back like a bow, then low and forward), `breath` (the same, half the clip long; `sweep=36` across the room), `roar` (down first, then head high), `rear` (up on the hind legs and stays: the Jads). The jaw is yours.

## Numbers

The middle half of the real ones (the middle one). Stride and foot lift are shares of the BACK's height, the rest of the whole height.

| | Four legs | Two legs | Note |
| --- | --- | --- | --- |
| Stride, front to back (keys of 3 to 4 cycles, alike every step) | heavy 0.24 to 0.60 (0.37), light 0.50 to 0.74 (0.64) | 0.34 to 0.61 (0.43) | without slip it is 4 units x cycles x the share of the stride in which a foot stands |
| Cycles a stride | 38 to 60 (48) | 54 to 60 (60) | heavy: about 0.2 x the back's height in units; bosses 60 to 120 |
| Foot lift | 0.06 to 0.26 (0.12) | 0.06 to 0.28 (0.14) | the chest rises and falls 5% twice a stride |
| Idle | 65 to 180 cycles (90), hold 4 to 7; chest rises 1.8 to 4% (2.4), head 4 to 12% | 60 to 90 (64), hold 3 to 8; chest 1.3 to 4% (2.6), head 1 to 6% | small: every action cuts in from any moment of it |
| Attack, cycles | 36 to 75 (60) | 54 to 82 (60) | big ones up to 330 |
| ... the hit | at 38 to 62% (49) | at 43 to 61% (54) | |
| ... fastest point in ONE key | 0.5 to 1.0 (0.74) | 0.5 to 1.0 (0.74) | under 0.2 it is weak; `check` prints this and how far body and feet go |
| ... after the hit | hold 4 to 16 cycles, return over 22 to 79 | hold 8 to 14 | tail, jaw, cloth carry on |
| Being hit (clip `block`) | 44 to 65 cycles; the trunk 18 to 32% away by a quarter of it, a foot steps 0.3 to 0.55 | 46 to 66; 11 to 29%, feet stay | back at once, slow return |
| Death | 120 to 220 cycles (200), down by 31 to 63 (40) | 90 to 246 (184), down by 42 to 98 (57) | last pose held |

## Which skeleton

| Creature | Use |
| --- | --- |
| Ordinary creature whose build the game has | The real animal's skeleton and clips under your new skin (below) |
| ... with a move or death of its own | that, and one clip of yours on it: `R = skeleton.Real('.', NPC, {77: 'pelvis', ...})`, then `fall`, `strike`, `cast` as ever |
| Boss, or a build the game lacks | Your own (`osrskit.rig`). Bosses always |

**Classic** (the default): every vertex belongs to one joint; needed for fades, scaling, a real animal's clips. **Weighted** (Sol, Yama): a bend stays smooth without rings. For a sculpted body, robe, tentacles: `R.soften(model, 3)` between `finish` and `save`, and `R.write('clips', weighted=True)` for all its clips. `rigid=['jaw']` keeps a joint's points whole.

### A new skin on a real skeleton

1. **Choose the animal** by build and by how it moves: its habits come with it. `osrs.py moves ID`, then `osrs.py skeleton ID sk.png` for its joints and turning points (`sk-labels.png`: where each label lies).
2. **Draw the skin over it.** Back line, hip, knee, hock and paw within a few units of the real ones, two rings at each knee, elbow and hock; it may be much fatter. Legs, arms, wings, ears and the jaw each under an `s.part` name of their own. To read the real body in a script: `from osrskit.asset import game; m = game().body(2907)`; its points are `m.V * [1, -1, 1]` as (x, up, back), `m.F` the faces, `m.L` each point's label.
3. **One call, last before `finish`** (after `s.knit`, `s.graft`; `from osrskit import skeleton`): `skeleton.wear(s, 2907, {'jaw': [53, 54]})` gives every ring the label of the real flesh it lies on, and hidden pins bring each joint's turning point to the real one. The third argument is for what you know better: which labels a jaw and its teeth may take, or `'rigid'` for a hump that shall not bend. Then `m = s.finish(); skeleton.face_labels(m, 2907)`, or it never fades.
4. asset.json: `"skeleton_of": 2907`, `"peers": [2907, ID, ID]`, `"clips": {"idle": 5225, ...}`, the game's own numbers. `osrs.py check X` holds each clip against the real owner in the very same clip.

As good as labels by hand, measured (`trials/2026-12-23-editor2`): the Rotwood lizard's skin opens at most 11.5% of its length in the attack (by hand 11.9, his maker's first try 29.4, the real lizard itself 14.6), the donkey's 9.5% in the death (by hand 9.8). Against it: four-legged animals only; no biped tried.

### Your own skeleton

- **Joints:** about 25 for one tile, 33 for two or three, 65 for five. Quadruped: pelvis, loin, chest, withers, two in the neck, head, jaw, three in the tail, three a leg. Humanoid: a waist at half height carries chest, neck and arms, a pelvis at 44% the legs.
- Name the skin's parts after their joints; `R.pins(s)` puts a hidden pivot at each, `s.finish(R.numbers())` numbers the labels.
- **Rings:** trunk bends need four (two of them on in-between joints that turn a third and two thirds), knees and elbows two. Rigid parts sink in and share nothing.
- **Angles are stored in steps of 1.4 degrees and the error adds up along a chain.** A chain's links, a prop on the floor, a fallen part: parent None.

## The tools for the rest

Arguments: `osrs.py calls`. Angles: pitch + lifts the front end and swings a hanging leg forward, yaw + turns toward +x, roll + leans the top toward +x. What stands up tips BACK with pitch +, what hangs swings toward -x with roll +, what points back drops with pitch +. `osrs.py joints` shows each: look before you animate. `R.sampled(name, f, length, hold)` for loops, `R.clip(name, length, keys, hold=[...])` for actions; `key` eases. Order: trunk, legs with `plant`, then `put` and `hang`, then `low`.

- `R.reach(pose, ('armL','foreL','handL'), hand, pole)` puts a wrist at a world point, the elbow toward `pole`. Raise an arm by its hand, never by its angle.
- **The end of a tail, tentacle or neck on a point:** `R.lash(pose, s, ['tail1', ... 'tail5'], ('tailhand', (30,295,74)), at, clear=['chest','head'])` finds the bends, in one even curve clear of the parts named.
- Feet that stay while the hips TURN: not `plant`; `R.reach` the leg, then `R.put(pose, 'footL', at)`.
- For a wing or a flat arm the `pole` also decides WHICH SIDE is up. 
- **Say where a blow LANDS.** A big one's fist passes over a player's head (190 units). `check` prints it: 60 to 180 up, on the tile beyond its edge.
- `R.aim(pose, 'club', (0,-1,0), want)` after `reach` points a held thing: how it looks at rest, how it shall.
- `R.put(pose, 'lump', at, turn)` stands a joint in the world. `R.hang(pose, links, end, start='ring')` strings a chain. `R.low(pose, s, ['tail'])` is the lowest point of a part: turn it until it reads 0.
- **An arm overhead tears the seam at the shoulder.** A helper joint at the same place, carrying the opening's edge and the arm's first ring, takes half the turn: `R.share(pose, 'armL', 'shoulderL')` after `reach`. The same cures any seam that opens at a large turn, also between joints of the trunk (`check`: `over_2x`; the Toothwalker 62, with such rings 14, real ones 17).
- **What hangs, hangs from the world:** `R.plumb(pose, 'lamp', (swing, 0, 0))` last of all.
- A hand on a face: `reach` to `M @ point + t` of `M, t = R.frame(pose, 'head')`. `reach` does not know the floor.
- **A body that leaves the floor:** move the ROOT joint, the shadow on a joint with parent None. If he lands elsewhere the server moves him first and the clip starts from the old place.
- **A body that goes on its arms** (a seal, a torso): `examples/kype`, with `reach`. Hand down well ahead, body drawn PAST it, the rear a beat late.
- A limb out to the side (crab) takes a direction as its bend: `(.6,.8,0)`.
- **`'belly.scale'` takes all that hangs on the belly with it:** arms doubled in a death. Give what swells a joint of its own from which nothing hangs, or call `R.spare(pose, 'belly', 'armL', 'armR')` last.
- The client carries a creature 4 units a cycle (8 running), 2 while it turns. **With a scale other than 128 give `gait` travel = 4 / (scale/128)**, or its feet slide. While it turns it plays its walk, unless it has turn clips.
- There for a moment (coins, a spark): `s.glow('coins', 250)`, `'coins.fade': -1` when they show.

**A clip that travels** (charge): `precedence=2, priority_moving=2`, or the client stops it. Turn first (a quarter turn takes 16 cycles). **Warnings** run on ticks: one clip per length, exactly 30 cycles a tick, the impact clip starts on the damage tick; a body that lands ON the player travels in the last 8 cycles of the warning.

**A boss's set:** idle, walk, run or charge, three attacks each with warning, impact and recovery, a call, stagger loop and rise, phase change, death; one skeleton for all states. The owner dislikes one set on several bosses most: another blow for each attack, another death for each boss.

## Look

- `osrs.py motion X attack PEER SEQ` beside a real one (`osrs.py moves PEER` finds it): strip AND film, side and front quarter (what a player sees; -x side: `--view front34b`), the hit above all. `osrs.py reel X`: all clips as strips. **Large films for the eye: both with `--big`.** `osrs.py walk X`: walking and turning.
- **Read `osrs.py check X` before you ask any judge:** boots 93 units under the floor were seen by no judge of 40, a badger's whole head in the ground in four blows by nobody at all. **What a PLAYER would see stands first, a line each** (gone under the ground, a hole, skin pulled out, a piece in the air, parts through each other), as times over what nine in ten of the game's own show; over 3 anybody sees it: mend it, or say in asset.json that it is meant (`"meant": {"lie": "lost"}`). Many pieces, one table: `osrs.py health FOLDER ...`. The rest behind `--all`: footfalls, the weight behind each attack, slip, folds, jumps between clips. If the lowest points are not only soles: `"feet": [[x, up, back], ...]`.
- **"Faces fold over":** two neighbouring faces lie back to back in a pose: a dark or missing patch where a knee, hip or neck closes, seen from that side. Look there in the `--big` film. As many as the peers have may stay (a real walk 0 to 18, a real lizard's death 31, attacks up to 95); more, at one joint: a second ring there, or a smaller bend. Teeth, eyes and grain on ONE stiff part cannot fold; that was rounding, and is no longer counted (`folded_unseen`).

| The owner said | Cause | Cure |
| --- | --- | --- |
| "the walk is janky" | feet in the air, uneven holds | `gait` |
| "The death is incredibly lazy" | falls as a plank | `fall`: up first |
