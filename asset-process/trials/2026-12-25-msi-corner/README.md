# Snig's Weir

An eel weir in the fen of Mort Myre, where Snig, a lean, stooped fen giant, fishes with a gaff and a great wicker eel trap. Take one eel from his catch basket and he wakes: he hooks you in, slings lead at you and drops the trap over you, and at half health the trap breaks and he fights two-handed and throws his net. Round him live the weir otters and Nan Tansy, the eel wife, with her smokehouse and eel wheel; eelskin, rushweave and the eel gleave are what the weir gives.

![all twelve](overview.png)

## Look at first
1. `overview.png`: all twelve on one sheet.
2. `fight/right.mp4`, then `fight/wrong.mp4`: the whole fight done right and done wrong (`right.png`, `wrong.png` are the same as strips).
3. `lair/room.png`, `smokehouse/room.png`: the two places.
4. `special/special-side.png`: the weakest thing here.

## The twelve, beside real ones
A judge (Opus or Fable, one picture each, told nothing) is shown ours among three real ones and asked which is not Jagex's. **Lower is better; guessing finds 1 in 4.** In brackets: the same question with a real one put in ours' place. With fewer than eight sheets only "none" and "all" say much. 160 judges used, all there were.

These numbers describe the version **frozen at 01:28**. What was mended later is listed below and **no judge has seen it**.

| # | piece (folder) | ours found (real one in its place) | what was weak, as judged |
|---|---|---|---|
| 1 | weir otter (`creature`) | standing **4/6** (0/2), walk **3/4** (2/2) | coat in hard patches, tail a stiff spike, short legs shuffle |
| 2 | Snig (`boss`, `fight`) | standing **0/6** (0/2), his hook attack **3/4** (1/2) | the hook was arms and hinge: feet stood still. Believed as a real fight 42 of 100; little-known real fights that no judge could name got 44 |
| 3 | pet Sniglet (`pet`) | **0/6** (2/2) | it is a small Snig and walks on short legs; nothing more was tried |
| 4 | Nan Tansy (`person`) | standing **1/6** (0/2), talking head **1/2** (no control) | the bundle in the fist is thin sticks, the skirt is plain; hair in big blocks, pipe a bare tube |
| 5 | Eelskin, man and woman (`leather`) | worn **0/6** (0/2), inventory pictures **2/2** (no control) | the hood's picture was muddy and ragged |
| 6 | Rushweave, man and woman (`robe`) | worn **0/6** (0/2), pictures **0/2** (no control) | quiet: found by nobody, but nobody would want it for its looks either |
| 7 | eel gleave (`weapon`) | held **3/6** (0/2), picture **0/2** (no control) | thin uneven tines on a plain pole, paper-thin from the side |
| 8 | special attack "Haul" (`special`) | **6/6** (no control possible) | **the weakest.** Found every time, in all three versions judged (6/6, 4/4, 2/2) |
| 9 | eel wheel (`eelwheel`) | **0/6** (0/2) | finer and busier than most game objects |
| 10 | smokehouse (`smokehouse`); the boss's place (`lair`) | room **2/6** (0/2); the lair, see row 2 | judged **with its windows hidden inside the walls** (my mistake, since mended); posts and panels evenly repeated. The lair floor was smooth and empty with scattered props |
| 11 | thrown sinker (`sinker`; trap and net marks in `trapfall`, `netfall`) | thrown **3/4** (1/2), hit **3/4** (0/2), floor mark **1/4** (1/2) | the hit is a neat crown of equal shards; the spray flew ahead of the weight |
| 12 | boss health display (`screen`) | **2/6** (0/2) | the sign box sits bolted on at the left; the trap on it read as a bell |

Every judge's answer and words: `judges.csv`.

## Mended after the count, by eye only
No judge has seen any of this, so none of it is shown to be better.
- Special: rewritten three times. Now dip, raise, poise on one knee, spring, strike, hold, draw home. There is no reason yet to think this one passes.
- Smokehouse: eleven wall things were on the wrong side of their tiles. Windows, nets and lamps now show.
- Lair: a staging of old boards from the weir to the catch basket, litter in clumps, heaps of old traps off the fighting floor.
- Sinker: the spray trails behind it, the hit is an uneven splash that leaves a slop, the mark is a growing shadow with broken ripples.
- Otter: coat in clean bands, one-colour tail and ears, a lagging tail, a longer stride, a shorter pounce.
- Snig's hook: knee lift, a long step, the trap arm swings against it.
- Screen: the trap sign redrawn as an open trap on its side; it still read as a bell after the first try.
- Nan's smoked eels made thick and dark. Eelskin hood picture lighter. Gleave's head about twice as thick.
- After all of these the fight was exported again, rehearsed (0 broken, 0 unfair; `fight/rehearse.txt`), passed a stand-in server run and was filmed again.

## Still weak, to my eye
The special attack first. Then: the gleave is a plain pole with four tines, the robe is quiet, Sniglet is only a small Snig, Nan's hair is two big blocks, the lair floor is still large and plain round the boards, and the health display's sign is a box bolted to the bar.

## Not checked
- Nothing has run on a live server or in a real player's client.
- The kit's own unit tests were not run. `encounter adopt` turned the export into a server's layout without complaint, but no server has loaded it.
- A copy of this folder without the left-out files was built again from the scripts (armour, robe, special, lair, fight) and it came out playable.
- Inventory pictures, the talking head and the special have no control with a real one.
- `check` still notes: open edges on otter, boss, eels and pipe, and a few boss poses where a shoulder reaches just past the game's usual range.
- A player who walks and starts at the far edge of the floor can fail to get under the net (rehearse.txt: 45 to 71 in 100 of those places).
- Nan Tansy is built from the game's own body parts plus her own things, as the kit's person chapter does it.

## Making it again
Set up the kit as its README says, then `python kit/kit/osrs.py build <folder>` for a piece; `lair/build.py` is run by the kit's python with `PYTHONPATH=kit/kit`; for the fight, `KIT=<kit folder> PY=<kit's python> bash fight/export.sh`, then `bash fight/films.sh`.

Left out of this copy because they are cut from the game's own files, and made again by those commands: the armour and robe meshes (`leather/*.bin`, `robe/*.bin`), the lair's map tiles and placed scenery (`lair/ground.json`, `land.py`, `ensemble.json`, `fight/export/lair/room.json`) and the player's skeleton (`base_0.dat`). Build the lair before the fight.

How the work went: `stumbles.md`, `ideas.md`, `notes.md`.
