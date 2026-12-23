# The Eyes of Glouphrie: the six creatures

They stand in the Gnome Stronghold for everyone, before, during and after the quest. Each is a multinpc (`eyeglo_fluffie_1` to `_6`)
on a varbit of its own: 0 cute, 1 evil with Attack, 2 gone. A player sees only their own form.

| Creature | Multinpc | Varbit | Seen at | Spawn here |
| --- | --- | --- | --- | --- |
| Izzie, by Brimstail | 1239 | 2504 | 2403-2411, 9815-9825 | 2407,9820 |
| by King Narnode | 1242 | 2505 | 2464-2467, 3493-3498 | 2466,3496 (recorded) |
| top of the Grand Tree | 1245 | 2506 | 2464-2467, 3494-3501, plane 3 | 2466,3497,3 |
| tortoise pen | 1248 | 2507 | 2418-2425, 3522-3530 | 2422,3526 |
| Stronghold spirit tree | 1254 | 2509 | 2457-2467, 3439-3449 | 2462,3444 |
| Stronghold entrance | 1251 | 2508 | 2457-2464, 3384-3389 | 2461,3385 |

1239 also stands south of the Grand Tree (2461-2471, 3474-3483) and on the floor above it (2464-2467, 3480-3481, plane 2). Both follow Izzie's
varbit.

From four public rsprox.com recordings on normal worlds, revision 243, whose players kill all six:

| Recording | Date | Izzie turns | The other five | Kills |
| --- | --- | --- | --- | --- |
| [dcbee996](https://rsprox.com/recordings/dcbee9961a27437eb608e8d6c704ae2d/?from=2410&to=2670#t2425) | 2026-12-13 | 2317 | 2360 | 2425-2644 |
| [458c9b60](https://rsprox.com/recordings/458c9b602c4a40a78af79014de361bfd/?from=2690&to=2770#t2698) | 2026-12-14 | 2649 | 2698 | 2767-2988 |
| [7b489d53](https://rsprox.com/recordings/7b489d53e9a2432c9959269992f2f5fb/?from=14120&to=14300#t14130) | 2026-12-18 | 14084 | 14130 | 14224-14587 |
| [7f956b11](https://rsprox.com/recordings/7f956b11db934176b73f133eb84d4960/?from=12540&to=12690#t12549) | 2026-12-08 | 12496 | 12549 | 12678-12944 |

The other public recordings that pass one (rsprox.com, searched by the multinpcs' names) only widen "Seen at".

- Izzie turns evil as the machine starts. The other five turn as "Phew! I've got that machine working now." is picked,
  and varbit 2503 is set with them.
- A kill counts two ticks after the death animation (4476): the varbit goes to 2 and the message comes on that tick. One hit
  kills: they have 1 Hitpoint (Wiki). Sounds 1983 for the hit and 1981 for the death.
- The sixth kill opens a message box instead of a chat line, and `eyeglo_quest` goes to 50.
- A killed creature is back 19 ticks after it is removed (dcbee996 ticks 2644 to 2663, 458c9b60 2988 to 3007), for everyone else.
- **Inferred:** all the spawn tiles but King Narnode's, from the middle of where each was seen; how far each wanders; that
  the other five return as King Narnode's does; and that Brimstail's talk about them comes first when Izzie is dead already.
- Not built: the Wiki's Brimstail who kills Izzie himself, and its last creature at the entrance. No public recording shows either.
