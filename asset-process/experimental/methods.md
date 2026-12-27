# Choose a starting point

[Quickstart](README.md) · [Evidence and limits](evidence.md) · [Review record](review.md)

First write down what the player must recognise, at what distance, and what they need to do next. Choose a view and a test that can disprove your design. Give the same task to each alternative.

| What you have | Start here | First thing to show |
| --- | --- | --- |
| Finished painted body | [Sheet only](sheet-only.md) | Six consistent views and one independent standing build |
| An idea, a family or a follower | [Choose a design](#when-there-is-no-finished-design) | A shortlist and the decision at play size |
| One perspective picture | [Measure a painting](#one-picture) | Fitted view, unseen side and an account of what was inferred |
| A door, tool, building or machine | [Working objects](#working-objects) | Closed and operated views with a player |
| Wearables, people or pickups | [Fit and portraits](#fit-and-portraits) | Moving set, dialogue or native icon as applicable |
| A room, lane or landscape | [Lay out a place](#lay-out-a-place) | One walkable corner, occupied and empty |
| A special, projectile or fight | [Motion, effects and encounters](#motion-effects-and-encounters) | Warning through recovery at actual speed |
| A display or control | [Interfaces](#interfaces) | The player changing its state |

Command examples use the [PowerShell setup](README.md#try-it-without-a-game-cache). Substitute your own local folders, sequence numbers and clip names. Apart from the offline drawing steps, these examples assume the relevant kit inputs and [local client setup](README.md#optional-native-review-on-windows). The commands show where to review a built asset. Use a private, writable copy of the subject so the kit saves the review beside it. Inspect and run only builders you trust.

## When there is no finished design

Choose a starting exercise according to the biggest uncertainty. The examples below describe separate experiments. There is no requirement to perform all four.

| Uncertainty | Exercise | Question for selection |
| --- | --- | --- |
| Identity | Write twenty one-line scenes. Pick one character caught in an action. Specify the gesture, outline, expression and colour on actual surfaces. | What remains memorable after the name is removed? |
| Readability | Block genuinely different shapes from a few masses. Turn them and place them beside peers at roughly 110 pixels high, then at assigned scale. | Which gesture survives the overhead camera and a turn? |
| Movement | Draw three opposing poses, including load and contact. Make the joints and clearances serve the action. | Which action can a viewer predict without the effect? |
| Belonging | Observe local work, wildlife, materials and wear. Write a plausible name and examine line for something missing. | What part of its body or equipment shows what it does here? |

For a short selection exercise follow [ideas](../craft/ideas.md). Start with ten candidates, use the guide's questions, argue the strongest objection to the favourite and make three meaningfully different answers. For example, a shorebird stealing an egg might juggle it, tuck it under a wing or walk stiffly with it in a bulging throat. A paint swap tests colour alone.

For a chosen idea, direct [one resolved painting](../craft/painting.md) or finish an original painted sculpt. Fix the support, near and far limbs, sight line, expression, underside, colour placement and spaces between the parts. Examine rear and steep angles. Finish any missing side before you [prepare six views](sheet-only.md#prepare-the-source). Mark this as a newly designed source, so a later reader can tell how it differs from selecting an existing design. A rough blockout used to choose a gesture is rarely a good final reference.

**Families and followers.** Pick one condition in a place and show its effect on ordinary animals in different ways. Wind might bend a crest, change a gait or leave a bare patch of fur. Check whether people can tell where the group lives, then test each member alone. Give a [follower](../craft/creature.md) a readable rear view, a turn and a moment of independent behaviour. Film at a player's heel on grass and paving. Check the stride at the player's movement speed, stopping distance and idle transition. Use `& $P $X native pet follower` with the companion's item definition to check its inventory representation.

## One picture

A perspective painting can resolve a face or a held prop. Keep the original beside the work and record any assumptions about the back. For each mirrored pair mark the creature's own **left first**, in image pixels measured from the top left. Take five or more pairs at different heights and depths when possible. Use one extra pair to check the fit afterwards. Name a pair with a leading `0` only if both points touch the ground.

For [the perspective helper](../kit/extra/one_picture.py), make `marks.json` with `high` in game units, `top` as a near-centreline high point, `ground` as a list of contact pixels, and `pairs` mapping names to two pixels each. These example coordinates illustrate the file format. Replace all of them with your own measurements.

```json
{
  "high": 240,
  "top": [260, 29],
  "ground": [[161, 441], [334, 471]],
  "pairs": {
    "0heels": [[334, 471], [161, 441]],
    "knees": [[309, 354], [188, 337]],
    "hips": [[300, 269], [198, 258]],
    "shoulders": [[355, 157], [161, 146]],
    "eyes": [[276, 101], [225, 99]]
  }
}
```

```powershell
$env:KIT = Join-Path $A 'kit'
$One = Join-Path $env:KIT 'extra/one_picture.py'
& $P $One fit painting.png marks.json cam.json
& $P $One at cam.json '140,180' up=120
& $P $One over painting.png cam.json model.bin overlay.png
```

Use `at` only with a defensible known coordinate. Change that assumption and see how far the inferred point moves. Look at the reported pixel errors, lay the fitted model over the original and check the unused pair. An accurate outline still leaves depth ambiguous. If the pose is asymmetric, avoid forcing a raised arm into a mirror pair. For a hidden joint, use [a guide sculpt](../craft/sculpt.md) to decide the connection. If the sculpt fused two limbs, redraw the gap and decide the far side before handing it on. Keep track of changes to the design. Never treat a perspective view as an orthographic panel.

## Working objects

Read [object construction](../craft/object.md). Set footprint, threshold, hand height, axle and hinge positions in game units. Choose a view showing the front, depth and a working surface. Draw masses, then the connections, then wear where parts rub. Give cut timber, cloth and turf appropriate edges. Build the states around the same pivots. Include the empty state of a loaded object.

```powershell
& $P $X native scenery look mechanism
& $P $X native scenery check mechanism
```

Inspect underside, far back, contact shadow and every intermediate position. In the level, test approaching, using, walking through, leaving and returning. Compare the visible opening with collision and interaction tiles. Check what happens to a player in the path during reset.

## Fit and portraits

Start with the [worn shape](../craft/gear.md) and the actual hand or head. Record slot, hidden parts, offsets, weapon posture, idle and attack sequence, camera, item ID and model order before changing geometry. Draw a hood on a head and the weapon upright from the side. Place wrist, palm, eye, jaw, hair, waist, knee and ankle landmarks on both wearers.

```powershell
& $P $X native gear board outfit
& $P $X native gear motion outfit '819,824' --sex m
& $P $X native gear motion outfit '819,824' --sex f
& $P $X native gear check outfit
& $P $X native gear icon outfit
```

1. Check each piece alone, its complete set and a mixed set. Try a different hair and beard. Ensure the grip stays in the hand through the actual draw, cast or hit. Test the correct [player sequences](../craft/player-motion.md) in addition to walk and run.
2. For [robes](../craft/robe.md), mark where a continuous surface starts following separate legs. Inspect the seam from underneath, mid-stride and at full reach. On a crossing, identify the first bad frame, affected vertices and their labels. Retest the repaired pose and the preceding and following keys. Preserve unaffected item binaries when a repair is scoped to one piece.
3. For a [speaker](../craft/figure.md), pair a recognisable working silhouette with an implement or gesture. Run `& $P $X native head guide --mood 'neutral,sad,happy'`. Check brows, mouth, nod, beard and crop over the full utterance. Compare to the base portrait alone. Test the real dialogue window too.
4. Inspect the actual 36 × 32 client icon including the outline. Change its camera if a tip touches the frame. Change the geometry if the shape vanishes edge-on. View the dropped item on light and dark ground with a player beside it.

## Lay out a place

Use [layout](../craft/laying.md), [place](../craft/place.md) and [room](../craft/room.md) together. Start with an activity, a route and a plan of reachable tiles. Fix approaches, spawns and the largest moving body first. Build one complete working corner before expanding it.

- Give a house a practical projection, notch, side door or shared wall. Connect the door to a worn path. Check how two or three ground materials meet and where the surface slopes. Keep bearing surfaces level.
- Leave connected open ground away from the centre. Cluster a few local object types unevenly. Count occupied space inside and outside separately. Use nearby places for comparison. A density target alone can yield a room nobody can use.
- Carry water, fences, paths and neighbouring roofs beyond the frame. Walk the approach, the action and the reverse route. Inspect roofs, cutaways, the worst camera, the empty room and the same space in use. A dense street needs its own test with adjacent interiors and traffic.

```powershell
& $P $X native scenery ensemble room --views 'behind,high,diagonal,side,wide'
& $P $X native scenery ensemble room --stand
```

Verify routes on either side of an operated bridge, gate or wall, including slopes and the largest occupant. Preserve a before and after view from the same tile.

## Motion, effects and encounters

For a [boss](../craft/boss.md), set the body in the room with a player before settling height. For [motion](../craft/motion.md), preserve the static source. Compare the neutral pose, face directions, paint and silhouette after rigging. Record any clearance changes. Mark the active part, its planted support, the final held warning, the contact cycle and where control returns to the game.

```powershell
& $P $X native motion actor attack
& $P $X native motion actor 'warning+release'
& $P $X native check actor --all
& $P $X native pair actor attempt compare --clip attack
```

Use the joined example only for a two-part action. Here `attempt` is a second built version. For a separate whole-body experiment see `& $P $K struck actor attack --out attempt`. Preserve the original. Watch both at normal speed. If the blow feels weightless, examine the supporting step, hips, chest rotation and head before adding more travel to the hand.

Decode the **written** keys and durations. Check the last held pose, the event and one cycle on each side. Track the foot over the stance interval with world motion included. For a rotating controller, apply its turn exactly once. Verify the last warning matches the first release, the real impact is at the gameplay contact, and both interrupted and uninterrupted actions return cleanly. Check the lower surface of a striking part at contact. Its furthest point can occur earlier in a high arc.

For [effects](../craft/effect.md), separate warning, travel, impact and residue. Start at the posed hand or mouth and measure the receiving tile. Mark which clients see the cue, whether it repeats, what ends it and which other effect can replace it. Look for the last nonempty frame and compare the expired image to the empty floor. Test light and dark ground, slopes, occupants and an interrupted cast.

```powershell
& $P $X native effect check cue
& $P $X native effect film cue
& $P $X native encounter check export
```

In an [encounter](../craft/encounter.md), test getting it right, making a mistake, recovering and finishing. Check separate questions about **where** to move and **when**. Keep timings and gameplay fixed when comparing art. Verify the [server handoff](../craft/server.md) in an authorised running game. Label staged footage clearly. A staged film cannot prove that the controller starts the intended clip or releases a projectile on time.

## Interfaces

Use [interface construction](../craft/interface.md). Preserve familiar targeting, controls, text and frame behaviour. Draw the part that belongs to this encounter. Run `& $P $X native ui draw panel`, `& $P $X native ui board panel` and `& $P $X native ui check panel`. Check empty, normal, maximum, changing, blocked and recovery states at the actual viewport. Click each control and verify its resulting state in the game. Finish with the [review record](review.md).
