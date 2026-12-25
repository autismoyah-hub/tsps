# What a server does (group 30970, a window; `tsps/`)

`node tsps/install.cjs SERVER` puts the nine drawings into its asset store (models 1110000 to 1110008), then `registerCustomInterface(30970.json)`. **Not tried in a client or server.** Take part numbers by name from `30970-states.json`; they move with every build.

| When | Do |
| --- | --- |
| it opens | all `stone0..6` and `pull0..6` shown, `wall` shown, `fallen` hidden, no items; `say` "Six stones are loose." |
| click on `pull<i>` (0, 1, 2, 4, 5, 6) | hide `stone<i>` and `pull<i>`, put the item into grid `loot<i>`; `say` "Four stones are loose.", at the last one "Only the keystone holds."; `worth` "Worth: 245,400 coins" for what lies open |
| click on `pull3` while others are in | `say` "The others hang on it." |
| click on `pull3`, all others out | no rare drop: `say` "The keystone does not budge." Rare: hide `stone3`, `pull3`, item into `loot3`, `say` "The keystone comes out!", `worth` "The Keystone is yours." |
| a thing in `loot<i>` is taken, or `take` / `bank` | empty the grids; `worth` "You have it all." `take` and `bank` also pull what is still in, and try the keystone last |
| the Keystone is taken | hide `wall` and what is left of the stones, show `fallen`; `say` "Nothing holds it now." |
| `bin` | asks first, then empties the grids |
| it is closed with things in it | they wait: open it again at the same state |

Grids in the order 0 to 6 from the west foot over the crown to the east foot. The loot in the pictures stands in for his table: coins 184,200 (1004 is only the picture of a pile), iron ore 210, bow string 160, noted mithril bars 96, death runes 340, noted 1514 120, and the Keystone (`trials/2026-12-23-whole-crossing/weapon`).
