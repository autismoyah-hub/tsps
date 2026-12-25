# Process notes (frozen copy E:/unified-scratch/frozen/v1, VERSION 2026-12-21 17:52 888ce8e2c928)

Written as things happened.

- Setup: `doctor` names the scratch folder D:/work/_kit-scratch, shared and outside my folder. I set OSRSKIT_SCRATCH to `_scratch/` in my folder and
  OSRSKIT_CACHE239 to the existing D:/work/_kit-scratch/cache239 (read only). Also PYTHONDONTWRITEBYTECODE=1 so nothing is written into the frozen kit
  (START.md does not say whether running the kit writes into it).
- START.md `doctor` passed as-is. `python` on PATH is used; the kit switches to D:/work/adapter-step0/venv by itself.
- craft/gear.md: the route for armour is written for melee ("Use full-plate donors (Torva, Justiciar, Oathplate)"). It says nothing about ranged or magic sets:
  which donors, what silhouette (the outline rule "shoulders 73 to 90 wide, waist narrowest, then mass again" is a plate rule), or how a hood/mask meets
  "the helm has a face: a dark slot on a lighter plate". My brief is a ranged set.
- craft/gear.md "`Donor(26382, sex).clear()` then `add(helm, ...)`" assumes the helm donor is Torva's; fine.
- `osrs.py board` and `osrs.py close` crash on a gear asset (KeyError 'models', asset.py place) instead of saying "use gear board". METHOD.md step 5 and
  START.md name `close` for the head; for gear only `gear board --only head` works, and it cannot choose views. I call `osrskit.gear.board(views=..)`
  from my own small script when I need other views.
- Seeing: the board png is wide (1700+ px) and is shown to me reduced; a 5-unit silver ring on the tan ground in the `rear` column read as absent until I cropped and
  enlarged it. gear.md could say to crop-and-enlarge (or use --zoom 6 --peers none) before judging a thin part.
- gear.md blockout step: "gear board A --versus B,C" works; `gear new` was not needed for blockouts (hand-written asset.json was quicker for mixed donors).
  gear.md does not say donors may be mixed between slots (the example does it).
- `gear motion` defaults to stand, walk, run and two sword slashes. Nothing says a ranged set must be run with bow, crossbow or blowpipe; I passed
  426, 4230, 7552, 5061 myself (ids from `osrs.py find "human_bow,..." seq`).
- `gear turns FOLDER legs|body` works but is documented only for weapons, and its body pictures did not look like `gear icon` with the same angles
  (no silver collar, no badge). For body icons I set angles by hand in asset.json and ran `gear icon --fit` each time.
- gear.md "`d.band` a clean painted line": on donor cloth and greaves (many small folded faces) a band comes out as slivers. A painted SHAPE cut into
  cloth and a strip along a lined cloth's real hem are not in the kit; I wrote `paint_shape`, `hem_edges`/`hem` and `tidy` (take back unneeded cuts)
  in build.py. A shape laid 1 unit proud of cloth or of a helm shell (decal-like) is sorted behind it by the client or breaks up in motion:
  gear.md's "`d.add(skin, seat=..)`" does not warn of that for small marks. Cut eyes and marks into the surface instead (gear.md says so for eyes only).
- `Donor.slice()` renumbers faces, so any mask taken before `band`/`slice` is stale (IndexError or wrong paint). gear.md says take masks before
  `ramp`; it should also say masks do not survive `band`.
- gear.md "A new plate takes the number of what it lies on" against a collar that must show over Torva's arm lames (priority 10): I gave the collar 10.
- gear.md face budgets (legs 300-800) cannot be met with a cloth donor of 672 faces plus any painted design.
- `gear check` "BAD ... a hole, unless you added open sheets" and pass-through for rooted horns fire on every authored part; there is no way to mark
  intended roots or sheets, so BAD lines stay on a finished piece and have to be explained. Its `chin` number moved when a BODY piece changed
  (a collar at the neck), which the text of the measure does not lead one to expect.
- Kit commands ran with PYTHONDONTWRITEBYTECODE=1 and my own OSRSKIT_SCRATCH (see the correction at the end).
- Memory: one command at a time throughout; no problem.
- What helped: the blockout-on-one-board step (it killed the dome helm in one look); "cut the eyes"; "give the back a design, 10-15 lighter";
  `gear check`'s helm stand-off table; `gear board --versus` for colour variants; the study sheet, which showed that sun masks and eagle heads were taken.
- Not done as written: METHOD step 3's image concept (no image service by the brief; the blockout plus notes is the concept). Gear route step 2
  `gear atlas` only on one donor (I read labels and paints with a small script instead). "Full-plate donors": body is Torva as written, legs are
  Masori chaps, a ranged cloth piece, chosen for the long coat.
- CORRECTION to the line above about the frozen folder: it WAS written to once. Two of my helper scripts (run without env.sh, about 18:03 and 18:11)
  imported the kit and Python left `__pycache__` in kit/osrskit and kit/osrskit/codec. None existed at the start. I deleted those two folders at
  the end; no other file in the frozen copy was touched. The kit would be safer if `osrs.py` set `sys.dont_write_bytecode` when frozen (and a
  `freeze` could say so), since any script that imports it does this.
