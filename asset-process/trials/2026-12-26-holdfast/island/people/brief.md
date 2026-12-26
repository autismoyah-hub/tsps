# Brief for a maker of people

You make people for Old School RuneScape after a painting: townsfolk of Holdfast, a bare northern island where a west wind has never once stopped. The kit and its chapters: `D:/work/asset-unified/projects/osrs-assets/unified` (READ ONLY; read `START.md` quickly, then `craft/figure.md`, `craft/painting.md` part 4, what you need of `METHOD.md`; the kit is `python D:/work/asset-unified/projects/osrs-assets/unified/kit/osrs.py ..`). A worked example of just this kind, made this morning, is `D:/work/_area/things/final/islander` (Orm: the game's own head and boots, its shirt, sleeves, hands and trousers reshaped, coat, belt, straps and load drawn by hand). Copy its way, not its design.

Your folder for each person: `D:/work/_area/holdfast/people/NAME/`, the painting there is `picture.png`. Make: `asset.json` (kind creature, size 1, `"clips": {"idle": 808, "walk": 819}`, the player's own skeleton, peers 5075, 3934, 1992), `build.py`, the models, and the **talking head** (`head_models`: figure.md, "The talking head"; the same face and hair, with your own model where the game has none).

- The painting is the design: same parts, proportions, paints, face. What it does not show is yours, plainly. No new idea.
- **The wind comes from the figure's RIGHT side (minus x):** she stands looking south, so hair, shawl corner and hem are blown to HER LEFT (plus x), stiffly, as in the painting. No clip for it; it stands so.
- Faces must be alive: brows, eyes, nose (figure.md). A woman's kit for women. A child: `scale` in asset.json (width, height; 128 is a grown one) and a head made larger.
- About 700 to 1,100 faces. Look at her with `board` and `reel` standing and walking, beside the peers, and with `head --mood neutral,sad,happy --text "a line of hers"`. Better it until you would show it. Some fifteen minutes a person, half an hour at most.
- Work only in your folders; no helpers, no image or sculpt service. This PC is shared: one drawing at a time, stop only your own processes, never touch `C:/work`.
- End with five lines a person: minutes, faces, what is weak, where it lies.
