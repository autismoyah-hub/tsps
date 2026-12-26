# Mould burst: export

- model 1005300 `crown.bin`: 7,560 bytes, 743 faces, packet 1,715 of 65,535
- clip crown: animation 50220 `mould_burst_crown`, 6,593 bytes, 3,315 sent; 23 keys, 46 cycles, skeleton 53277
- effect crown: graphic 50200 `mould_burst_crown`
- model 1005301 `waist.bin`: 7,574 bytes, 743 faces, packet 1,701 of 65,535
- clip waist: animation 50221 `mould_burst_waist`, 6,284 bytes, 2,805 sent; 23 keys, 46 cycles, skeleton 53277
- effect waist: graphic 50201 `mould_burst_waist`
- lip: 1 points that shared a place with another were moved a unit aside, because this client makes one of them and that moves pivots; the worst point of the worst key is 2 units from ours
- model 1005302 `lip.bin`: 7,570 bytes, 743 faces, packet 1,711 of 65,535
- clip lip: animation 50222 `mould_burst_lip`, 5,736 bytes, 2,452 sent; 23 keys, 46 cycles, skeleton 53277
- effect lip: graphic 50202 `mould_burst_lip`
- sent at every login: 13,699 bytes, 0% of what a default server allows for everything together

TSPS: `node tsps/install.cjs PATH/TO/server`, then restart the server. Ids and names are above; a plugin plays a clip with `new Animation(id)` and an effect with `new Graphic(id)`.

`game/` holds the same asset in the game's own formats, for a server that packs its own cache. That half has not been tried in a server.
