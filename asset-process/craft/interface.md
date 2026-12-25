# Interfaces: panels, boss HUDs, encounter screens

Read `METHOD.md` first. Worked examples: `trials/2026-12-23-screens/ui-crossing/` (a reward screen: an arch whose stones are pulled) and `ui-gaffer/` (a boss bar that tells what is coming), `examples/ui-tidetown/` (a window with choices and item slots), `examples/ui-lampwatch/` (many states). Help: `python kit/osrs.py ui`.

## What is somebody's own AND this game's

**The ordinary frame, letters and buttons, and ONE thing drawn for this place, which the player works or watches.** (`trials/2026-12-23-screens`: 62 real ones of 2021 and later, two viewers, agreed on 61.)

| Kind | Has something of its own | What |
| --- | --- | --- |
| maps, puzzles | 20 of 20 | the whole is a drawn thing: map, note, clock, lock |
| skill screens | 12 of 16 | a machine or a bag; pressed |
| fight displays | 8 of 14 | a small round sign at the end of the game's bar, or beside it; watched |
| **reward screens** | **4 of 12** | the chest, a sixth of the window; it does nothing |

- **The game does draw pictures in its windows.** Of 315 interfaces since 2021, 104 hold a model (15 of these move), 33 a large drawn sprite. The kit shows them now, and `Drawing` with `drawn.py` makes ours. *Against:* the 62 were picked by me; textured faces are shown in one plain colour.
- **Opus finds ours every time, Fable does not.** The arch 4 of 4 (81 sure; real ones in its place 1 of 4), the bulb 8 of 8 (71; real 0 of 4), seven other versions 24 of 24; Fable 1 of 3 and 0 of 3. What Opus names in the end is "made for this one screen". Use line-ups for what they NAME, not as a gate. *Against:* six sheets for Fable.
- **All would rather have them than the stock one of the same boss:** arch 4 of 4, bulb 4 of 4 (Opus and Fable, 71 and 69 sure), though all eight say the stock one looks as if it had always been there. The owner's word points the same way. *Against:* they were told what the boss is.
- **Do not take away for the test what they would miss.** The arch without its crack and moss, or without the river: 7 of 8 would rather have the first. Soft light and a dark outline did help the small sign (3 of 4). *Against:* one piece each way.
- **It is what stands there, not where** (a cross with both controls). Our content in a real layout: found 8 of 8; real content in our layout: 5 of 8, less surely (46 and 68; ours there 66 and 89). The Lamp Watch is found by orbs, lamps and plates borrowed from other jobs; Tidetown by a town of flat rectangles, "pixel art". Draw one thing for this fight; do not gather five. *Against:* the clock beside Tidetown is picked itself, 3 of 4.

## The route

`ui X` stands for `python kit/osrs.py ui X`.

- **Build from Jagex's parts, design your own whole.** A HUD that recombined real parts was graded Strong. Letters, frames, wells, bars, lights: the game's. What it tells the player and how it is laid out: yours.
- **Start from the fight, not from the panel.** Write down what the player must know, when, and what they do with it. One that would fit any other boss is not designed yet.
- The game's parts are exact to the pixel. What fails is the idea, the drawing, the size, or a state nobody looked at.

## Steps

1. One sentence for what it does that no stock panel does. "His bulb is a size larger after every blow; when it is full he breathes."
2. `ui find hud`, then `ui study 303,596,437 out.png` on three to five real ones with the same job. Write down size and share of the view.
3. `ui sprites orb,pip,arrow out.png`: look for small pictures the game already has. What it has not, draw (below).
4. Three or four blockouts, each a different idea and not a different trim, in folders of their own with one state in use. `ui board A --versus B,C,D`. Choose at play size.
5. `asset.json` and `build.py`: one function of the fight's values that returns the tree, `save(group, idle=hud(...), low=hud(...))`.
6. `ui build X`, `ui draw X`: every state side by side. Name the worst thing, fix it, look again.
7. `ui board X` beside the live boss bar with a real name **at the same share of health**.
8. `ui film X`: the fight at real speed. It finds what stills hide.
9. `ui check X` (it also plays the calls a server can send and compares every state with its picture), then `ui export X` after EVERY build: part numbers move.

## Grammar

| Thing | Numbers |
| --- | --- |
| Game view | 512x334. A window lies in the middle of it. A HUD hangs from the top left, the boss bar at (2, 25) |
| Letters | p11 HUD names and values, tabs. p12 labels, buttons, rows. b12 window titles and table heads. q8 dialogue only. These four are 98.7% of all text |
| Shadow | every light letter has it (1 px black), no dark letter has. The kit does it |
| Colours | orange ff981f titles and labels, white or eaeaea values, ff0000 and 0dc10d bad and good, ffb83f stress, 9f9f9f off. Names in `codec/ifparts.py`. Parchment letters are ebd5b2 |
| Window | `Window`: steel frame, title b12 orange, close button, contents from (10, 40), 10 left at the sides and below. 27 of 28 real ones |
| Box in a window | `Box('dark bevel')` buttons, `'light bevel'` raised plates, `'thin'` tables, `'grey tile'` tabs and small buttons, `'two-tone'` a plain edge |
| HUD box | a black line (191511) round an opaque dark well. `Hud` does it. Or no box at all: white p12 with shadow straight on the game (Tombs of Amascut) |
| Surfaces | always a tiled well: plain, dark, light, beige. Never a flat rectangle: 26 of 28 real windows have none |
| Bars | `Bar` 21 high, red c80000 under green 00c800, value in the middle. `Meter` 11 high, dark yellow 2d2b00 under dbd300. Real bars are 9 to 21 high |
| Buttons | 25 to 30 high, letters in the middle, 10 or more at each side. Reward chests: 36x36 with a sprite, bin left, coins and sack right |
| Item slots | 36x32, 42x36 apart, as in the inventory |
| Rows | 12 to 14 apart in p11, 15 to 18 in p12. 2 to 4 between parts, 4 to 6 inside a small box |

## What makes it its own design

1. **It answers a question only this fight asks.** Which side is next, how long the shield holds.
2. **Its outline comes from the thing it is for.** Cover the name: is it still his?
3. **One rule, learned at a glance**. If it needs a sentence of explanation on screen, change the drawing.
4. **It changes when the fight does.** Something breaks, fills, unfolds or goes out. In shape, at play size, not only in a number.
5. **It asks for something**: to remember, to choose, to break.

`ui board` prints how much of ours is the same picture as each peer: a stock chest with a new title over 90%. A low number does not make it good.

## Windows

- **Real ones to look at, by job:** hand things in: 670 (Death's Coffer), 849 (coin exchanger); buy with points: 685 (shard exchange), 673 (reward shop); others by `ui find` with what the player does there. Things that are worked: 738, 751, 848, 963.
- **The window shows the thing it is about, and the player's act changes it.** In the Crossing's reward you pull the stones of the arch he was; the keystone, his rare drop, does not budge, except the one time. In Tidetown what is handed in lowers the water until the next house is dry.
- States to draw, all of them: opened, nothing to do here, one chosen, all chosen, button off / pointed at / pressed, what you got, the great step, the last step.
- `Zone(w, h, inner, ops=['Choose', 'Give-1', 'Give-X'])` is a card with a right-click menu, `Slot(item)` one item place. Pointed-at and pressed need a script in the client: a server never sees the pointer. Make them as a `Swap` and say so.
- The export names the item places, not what lies in them: write the table (place, item, how many) beside it, as `server.md` in the examples does.
- **A drawing inside a window is a model lying flat** (`from osrskit.drawn import Plate`; `block` for stones with bevels, `face`, `dome`, `ring`; 4 units to a pixel): `Drawing('arch.bin', 344, 196)`. Few large faces, light and dark set hard against each other, one crack or tuft that tells. Every part the player moves is a model of its own, so that a server can hide it. Not wells and rectangles.
- Real windows hold 5 to 9 things.

## HUD rules

- **Size.** The boss bar hides 3.5% of the view, the largest real HUD 13%. Stay under 11% while it works, and fold down to about 4% when there is nothing to tell.
- Name at the top, health directly under it, then the one other thing.
- Say sides as West and East. Left and right turn with the camera.
- Mark what is due now with a band behind the line (white at see-through 200), not with another letter colour.
- One round sign made for this fight may stand at the end of the bar (real: a brain, a heart, a compass): dark outline, lit softly, 30 to 50 across. No portrait, no gradient, no see-through dark box.
- **Best thing to tell: what the fight repeats and never says.** The Gaffer strikes five times and then breathes; his bulb is a size larger after each blow. All four who saw five moments of it said how it warns.
- Opaque box over the fight: check it on dark and on snow (`"spot"` in `over`).

## What a server can change

It can send four things: **text, place, hidden, colour**. Not size, not sprite, not a new part, not another model (hide one, show the next). So:

- Every part is in every state. What is not needed is hidden. `save` refuses states with different named parts, `check` finds the rest.
- A bar slides under a cut (`Bar`, `Meter`, `Orb` do it). It cannot be made longer.
- Another picture is two parts in one place, one hidden (`Swap`). A box that grows is two boxes (`Swap` again).
- Colours are sent in 5 bits a channel: a changed ffffff arrives as f8f8f8. Start with the right colour and hide.
- Everything steps by the game tick, 0.6 s. No smooth motion.
- `name=` the parts that change. `export` lists them, the calls from each state to the next, and (`looks`) all of each state.

`export` writes the component file for `registerCustomInterface` in TSPS. A window and a HUD (`overlay: true`) of the game's parts were exact in the client (`craft/server.md`). Clicks and models of ours in a window and in a display are played live now (`craft/server.md`, "Our own interfaces in a fight"; at work: `craft/place.md`); `export` puts the models beside it with an `install.cjs`.

## What was disliked, and the cure

| Owner said | It was | Do |
| --- | --- | --- |
| "just a carbon copy of a loot interface, no real feat of interface craft" | stock 868, new title and loot | something this encounter needs, in the same grammar |
| "Concept not shown. UI design it not bad" | a HUD card without the fight behind it | board over the real game picture; show the blockouts |
| graded Strong | the live bar made wider, one meter row, phase and time | a good floor to stand on, and no longer new |

## Traps

- The ring of an orb has a filled middle: draw it first.
- Two flashes on one side are one long light when a tick is the shortest step.
- A label sized for "East" is cut at "West". Give `room=` the longest word.
- Some real ones are empty in `study`: a server fills them, or the game's scripts were not run. Models that a server or script chooses (heads, items) are still missing.
- An item is drawn as one: for a pile of coins name 1004. `Slot('../handbell')` takes a folder of ours too, from where the build runs.
- Two interfaces with one group number have the same model numbers: give each its own group.
- Without `ui_states` on the machine, `study` adds the usual frames itself: 13 of 28 windows come out exact, most others over 90%, a few lack their inner boxes.
