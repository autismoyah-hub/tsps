# Founder's handbell: export

- model 1005200 `weapon-male.bin`: 1,674 bytes, 214 faces, packet 583 of 65,535
- model 1005201 `weapon-female.bin`: 1,892 bytes, 214 faces, packet 582 of 65,535
- model 1005202 `weapon-inventory.bin`: 1,985 bytes, 240 faces, packet 683 of 65,535
- clip special: animation 50210 `founder_s_handbell_special`, 3,241 bytes, 598 sent; 33 keys, 132 cycles, skeleton 0
- stance written into the item row: {'standAnim': 808, 'walkAnim': 819, 'runAnim': 824, 'attackAnim': 401, 'blockAnim': 403}
- special: animation 50210. A special needs a plugin: `tsps/SpecialAttack.example.js` is one to start from (install.cjs does not copy it); it plays the clip on the player and an effect on the target
- items [50200]: rows for custom-items.json. Stats, requirements and prices are those of the item it was fitted from (baseItemId) until the row gets an "itemDef" of its own
- sent at every login: 2,446 bytes, 0% of what a default server allows for everything together

TSPS: `node tsps/install.cjs PATH/TO/server`, then restart the server. Ids and names are above; a plugin plays a clip with `new Animation(id)` and an effect with `new Graphic(id)`.

`game/` holds the same asset in the game's own formats, for a server that packs its own cache. That half has not been tried in a server.
