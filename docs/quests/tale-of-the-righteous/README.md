---
quest: Tale of the Righteous
key: tale_of_the_righteous
status: untested
tested:
tester:
model:
commit:
cache:
start:
travel:
---

# Tale of the Righteous

No native playthrough recorded; natural completion pending.

## Findings

None recorded.

## Runs

No run yet. Tracked in issue [#728](https://github.com/RSPSApp/tsps/issues/728) active (q111); PRs: [#1172](https://github.com/RSPSApp/tsps/pull/1172).

## Quidamortem boulders · issue 7707

The cave now has its two missing obstacles at the Wiki's pins: Mine (32503) at
1180,9972 and Push (32504) at 1200,9959. Mining requires base level 10 and a usable
pickaxe carried or equipped; pushing requires base Strength 16. Clearing consumes
no pickaxe and awards no invented XP. The existing quest stages and lizard reward
flow are unchanged.

Sources: [Tale of the Righteous, revision 15402882](https://oldschool.runescape.wiki/w/Tale_of_the_Righteous?oldid=15402882)
and [Boulder, revision 15202362](https://oldschool.runescape.wiki/w/Boulder_(Quidamortem_Cave)?oldid=15202362).
Current revision-242 definitions give the Mine object a 4×4 footprint and Push
3×3. The real collision-map regression verifies both passages, including the route
from the ordinary roped-crevice entry to the lizard.

Stage-9 quest entries now use an ordinary-map **private visit**. Each player must
clear their own two boulders; another player, including a later-stage visitor,
cannot clear them. The existing lizard and its loot remain in that visit through
stage 10 and the altar interaction, until the player leaves or logs out. New
stage-10-or-later entries continue to use the shared cave.

A stage-9 login saved anywhere inside the cave resumes at the existing surface
exit. An ordinary crevice entry then starts a fresh visit with both gates. This
follows the project's existing instance-login convention; it is a safety choice,
not a claim about retail relog behaviour. No permanent gate-clearance flag is
saved.

Floor items are preserved at the same world coordinates, with their owner and
remaining lifetime, before a visit closes. A player returning for shared loose
items or an existing in-cave grave uses the shared cave **only for retrieval**:
no quest lizard or stage-9 advancement is available there. After retrieving items,
leave by the rope and re-enter to start the quest visit. Dropping a coin at the
landing cannot bypass either required gate. This retains existing shared floor
item policy; it does not implement a new item-loss rule from the unverified
in-cave warning.

On death in the private visit, existing supply-pile, Ultimate Ironman and
Graves-disabled rules still apply. New battle graves use the existing surface
exit outside the crevice, as the Wiki specifies. Older shared in-cave graves
remain retrievable where they already exist; that compatibility case does not
endorse their placement for new battle deaths.

`server/tests/tale-of-the-righteous-mining-xp.test.cjs` covers actual
ClientConnection/World entry and Mine/Push, base-level and pickaxe refusals,
independent visits, landing and interior login, retrieval-only access, ordinary
Drop/Take, legacy grave access, actual death modes and the default lizard loot
pipeline. It retains the quest's existing 1,500 Mining XP completion check.
Informational skill/tool refusal messages are locally authored, not captured
retail dialogue.

Recordings 243/923028 (ticks 2957-2961, 2983) and 243/923982 (ticks 10294-10298,
10357) give the action presentation. Mine sends "You swing your pickaxe at the
blockage...", sets the busy varbit and plays the pickaxe's mining animation. Four
ticks later "...and successfully mine through it." follows, busy clears, the
animation stops, the boulder goes and `mine_ore` (3600) plays. Push sends "You push
the boulder out of the way." with `human_push` (810) and the boulder goes at once.
The pushed boulder then rolls south (923028 ticks 2983-2991, 923982 from 10357,
923341, 921179): NPC 8188 appears on its tile, steps one tile south each of the next 6
ticks with `rumbling` (1678, range 6) at x+1 of the tile it leaves, and 2 ticks after
the last step it is replaced by loc 32505 at (1200, 9953). Both actions face (x+1, y+1)
of the boulder's origin.
This is not a new full-quest playthrough or a claim of retail instance parity.

## Public recordings: chat heads

`server/plugins/quests/data/tale-of-the-righteous-chatheads.json` holds the chat animation live sends with each of the 164 lines of this
quest's page that public rsprox.com recordings on normal worlds (revisions 242 and 243) show. They agree on every line, and every recorded
line of the page is worded as the transcript has it. One line is not on the page and is not here: Pagida, asked again (2cb95ba6 t921). Two play the whole quest:
[44d8e050](https://rsprox.com/recordings/44d8e050b28d435994838b4c3f8d6dbf/?from=385&to=2205) and
[4489e72b](https://rsprox.com/recordings/4489e72b748545f59b1bfe4957adf49f/?from=1850&to=3800). Eight show parts of it:
[6a25e3c8](https://rsprox.com/recordings/6a25e3c85741436da4ddc61d997041b8/?from=12790&to=14345),
[3191da84](https://rsprox.com/recordings/3191da8428044e688cba2c652e1a1eee/?from=12530&to=12845),
[8e5d1c9d](https://rsprox.com/recordings/8e5d1c9d81b04461a90324630c1a9a7a/?from=13460&to=13700),
[d5c9e001](https://rsprox.com/recordings/d5c9e001d17c4dc9b85964168fe95575/?from=50&to=345),
[fbaa54ea](https://rsprox.com/recordings/fbaa54ea908c4aa683981e972b6369d3/?from=144&to=480),
[be1e80f4](https://rsprox.com/recordings/be1e80f43c344a03bb0a57572c8a9f60/?from=300&to=645),
[2cb95ba6](https://rsprox.com/recordings/2cb95ba6b64e4410b2a93b7bb350556b/?from=880&to=2120) and
[47cb7ca3](https://rsprox.com/recordings/47cb7ca3962f4eb3be3ced2916a2cf40/?from=150&to=595).

A recorded line repeated in a talk none of them shows (Phileas or Lord Shiro Shayzien asked again) gets the same head there: inferred.
No public recording shows Istoria's talk, a refusal or those talks' own lines; they keep the default head. Covered by
`server/tests/tale-of-the-righteous-chat-heads.test.cjs`.
