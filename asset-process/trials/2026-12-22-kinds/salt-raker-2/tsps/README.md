# Salt raker, repainted: export

- model 1005000 `model.bin`: 6,256 bytes, 649 faces, packet 2,596 of 65,535
- 8 models were joined into one
- clip idle: the game's own sequence 808
- clip walk: the game's own sequence 819
- clip rest: animation 50200 `salt_raker_repainted_rest`, 8,158 bytes, 1,006 sent; 42 keys, 240 cycles, skeleton 0
- NO CLIP CALLED attack: on the server it strikes with the punch of a person. Name one of its blows attack, or let the plugin play every blow itself
- no death clip: it stands still until it is gone
- clips only the fight can play: {'rest': 50200}
- sent at every login: 3,602 bytes, 0% of what a default server allows for everything together

TSPS: `node tsps/install.cjs PATH/TO/server`, then restart the server. Ids and names are above; a plugin plays a clip with `new Animation(id)` and an effect with `new Graphic(id)`.

`game/` holds the same asset in the game's own formats, for a server that packs its own cache. That half has not been tried in a server.
