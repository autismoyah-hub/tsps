# Bellfounder Osric: export

- model 1005100 `model.bin`: 6,816 bytes, 686 faces, packet 2,512 of 65,535
- 8 models were joined into one
- clip idle: animation 50200 `bellfounder_osric_idle`, 3,254 bytes, 597 sent; 35 keys, 270 cycles, skeleton 0
- clip walk: the game's own sequence 819
- talking head: 12 faces seen from inside, behind the face, painted first: the chat box goes by priority alone, and a hat would lie over the eyes
- model 1005101 `head.bin`: 2,663 bytes, 298 faces, packet 1,351 of 65,535
- talking head: chatheadModelIds; a dialogue of the server shows it by the npc's id
- no death clip: it stands still until it is gone
- sent at every login: 4,460 bytes, 0% of what a default server allows for everything together

TSPS: `node tsps/install.cjs PATH/TO/server`, then restart the server. Ids and names are above; a plugin plays a clip with `new Animation(id)` and an effect with `new Graphic(id)`.

`game/` holds the same asset in the game's own formats, for a server that packs its own cache. That half has not been tried in a server.
