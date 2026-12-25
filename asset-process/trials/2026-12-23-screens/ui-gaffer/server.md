# What a server does (group 30980, `overlay: true`; `tsps/`)

`node tsps/install.cjs SERVER` puts the nine drawings into its asset store (models 1111000 to 1111008), then `registerCustomInterface(30980.json)`. **Not tried in a client or server.** It takes the place of the stock bar (303): hide that one for him.

| When | Do |
| --- | --- |
| health changes | `hp.fill` placed at (round(114 x health / most) - 114, -2), `hp.text` "530 / 700" |
| the fight begins, or he starts anew | show `glass.bulb0`, hide the other eight `glass.*` |
| a blow has LANDED (gather, cullet), the n-th since his last breath | show `glass.bulb<n>`, hide the one before |
| `full_breath` begins (its first tick) | `glass.bulb6` |
| the bulb bursts (its fifth tick) | `glass.burst`, two ticks; then `glass.bulb0` |
| he dies | `glass.cold` |

In `Encounter.plugin.js` the count is `f.step % f.d.order.length` after `begin`; his order is `gather, gather, cullet, gather, cullet, full_breath`. A blow that is left out because nobody is in reach counts too, for `f.step` jumps over it: show the size of `f.step`, not a count of your own.
