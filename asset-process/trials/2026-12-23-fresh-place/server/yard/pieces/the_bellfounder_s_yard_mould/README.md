# Bell mould: export

- model 1005000 `model.bin`: 8,241 bytes, 1,002 faces, packet 2,071 of 65,535
- states ['crown', 'waist', 'bare', 'cracked'] are separate models and are not in this export: the export of a room that uses them has them
- sent at every login: 2,071 bytes, 0% of what a default server allows for everything together

TSPS: `node tsps/install.cjs PATH/TO/server`, then restart the server. Ids and names are above; a plugin plays a clip with `new Animation(id)` and an effect with `new Graphic(id)`.

`game/` holds the same asset in the game's own formats, for a server that packs its own cache. That half has not been tried in a server.
