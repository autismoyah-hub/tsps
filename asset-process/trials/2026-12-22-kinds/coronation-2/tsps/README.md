# Coronation: export

- warning: 6 points that shared a place with another were moved a unit aside, because this client makes one of them and that moves pivots; the worst point of the worst key is 1 units from ours
- model 1005000 `warning.bin`: 3,146 bytes, 253 faces, packet 912 of 65,535
- clip warning: animation 50200 `coronation_warning`, 2,432 bytes, 1,179 sent; 30 keys, 90 cycles, skeleton 40497
- effect warning: graphic 50200 `coronation_warning`
- projectile: 3 points that shared a place with another were moved a unit aside, because this client makes one of them and that moves pivots; the worst point of the worst key is 1 units from ours
- model 1005001 `projectile.bin`: 2,667 bytes, 267 faces, packet 1,071 of 65,535
- clip projectile: animation 50201 `coronation_projectile`, 1,153 bytes, 614 sent; 12 keys, 24 cycles, skeleton 50583
- effect projectile: graphic 50201 `coronation_projectile`
- impact: 57 points that shared a place with another were moved a unit aside, because this client makes one of them and that moves pivots; the worst point of the worst key is 2 units from ours
- model 1005002 `impact.bin`: 15,477 bytes, 1,512 faces, packet 3,809 of 65,535
- clip impact: animation 50202 `coronation_impact`, 7,122 bytes, 2,858 sent; 29 keys, 58 cycles, skeleton 49546
- effect impact: graphic 50202 `coronation_impact`
- hazard: 3 points that shared a place with another were moved a unit aside, because this client makes one of them and that moves pivots; the worst point of the worst key is 1 units from ours
- model 1005003 `hazard.bin`: 4,727 bytes, 440 faces, packet 1,533 of 65,535
- clip hazard: animation 50203 `coronation_hazard`, 5,442 bytes, 1,443 sent; 60 keys, 240 cycles, skeleton 33640
- effect hazard: graphic 50203 `coronation_hazard`
- sent at every login: 13,419 bytes, 0% of what a default server allows for everything together

TSPS: `node tsps/install.cjs PATH/TO/server`, then restart the server. Ids and names are above; a plugin plays a clip with `new Animation(id)` and an effect with `new Graphic(id)`.

`game/` holds the same asset in the game's own formats, for a server that packs its own cache. That half has not been tried in a server.
