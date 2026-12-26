# Holdfast: one page before anything is built (26 December 2026)

**You carry a small flame, lamp by lamp, to the end of an island where the wind has never once stopped.** Painting: `paint/island-2.png`.

**Why a flame and not only a push.** A push alone is a nuisance with a rhythm. A flame makes it matter: it is lit or out, everybody sees which, and nobody is hurt. And it explains the lamps. They stand on the EAST side of their stones, the only side where a flame lives; so where a lamp can burn, you can stand.

## What the wind does
1. **Everywhere, always:** running west costs double energy, running east costs none. Nobody is moved.
2. **West of the long wall, on a beat of 12 ticks (7 s):** three ticks before, the grass goes flat and it hums; then it blows. Whoever stands in the open slides east, three tiles at most, until something stops them. In the lee of a stone, a wall, a house, an animal or another player, nothing happens. Your light goes out if it catches you.
3. **The task.** Ragna gives you a light. You walk with it, you do not run. Every lamp you light burns a quarter of an hour, for everybody, and is where you begin again. Six lamps stand between the wall and the mill.

On paper (`wind.py`, the painting laid on 60 by 48 tiles): the whole way can be walked in 41 seconds by one who makes no mistake; one who just follows the path is caught 3 or 4 times. At 8 ticks it cannot be walked at all. A first visitor will need some minutes; that is a guess.

## Who lives there
On the island nobody says "dead". They say "east".
- **Orm**, who carries the stone. Wants to put it down. *"Don't help me with the stone."* / How long have you carried it? *"Since my brother put his down to scratch."* / Where is he now? *"East."*
- **Ragna**, who keeps the lamps and is too light to go past the wall. Wants to see them all burn. Why do they face east? *"That's where people go. It would be rude to face the other way."* / How many are there? *"Eight. My mother said nine, but she never could count."*
- **Tove**, about nine, tied to a door by a rope, who picks over the net on the east shore. Wants to drop something and see it land at her feet. *"Everything comes here in the end. Hats, mostly. People go over the top."*
- **Ulla**, the miller, alone on the cape. *"It has turned since my grandmother. I'd like it to stop. My good spoon is in there."*
- The Cowherd, when he comes, wants to milk his cow. **No fight.**

**What you take home:** the hood from Ragna, when your light first reaches the mill (wearing it, running west costs no more than elsewhere). The Foothold from Orm (holding it, you do not slide, and others can stand behind you). It was his brother's. *"He left it by the door. He was only going to be a minute."*

## What nobody tells you
Ragna's mother could count. The ninth lamp stands behind the mill, on the cliff, facing WEST, in no lee at all. It can only be lit between two gusts, and goes out with the next. But if the other eight burn in that moment, the next does not come.

**For one minute the wind stops.** The mill stands. The fish hang down. The cow comes down. Everybody who has leaned all their life falls over. Ulla gets her spoon. Tove drops a hat, and it lands. Orm puts the stone down, and says: *"Listen. That's the sea. I thought it was bigger."* Then it blows again, all nine go out, and nobody speaks of it, except to you.

## What speaks against it
- **Pushed is annoyed.** So: never east of the wall, never while one talks, never into water, never a wound, always the same beat. Every slide ends in a lee, so whoever stands idle is pushed until they are safe and then left alone (checked on paper, all 1,117 open tiles).
- **The click.** A push empties the walking queue. The plugin remembers where you were going and sends you on; a click made during the slide can be caught too. Both hooks are in the server's code (`requestWalk`, `handleForcedWalk`), as are the energy rule and "walk only". I have read them, **not tried them**. A click on a person or lamp, cut off by a push, may be lost: that I do not know.
- **Wind cannot be seen.** Grass, dust and a sound must say it three ticks ahead, or it is a cheat. This is what I doubt most.
- "Never once" and then it stops. I think that is the point of the place; it is yours to refuse.
- With several visitors the lamps are lit already. Then the walk is easier and the secret nearer; I count that as good.

## The island
A wedge, high in the west, 60 by 48 tiles in one square. You land in the east; three houses jammed together, one alone in the south; boat and fish in one heap; the net north of the landing; the long wall with one gap. Then more than half of it bare. The trodden path is the way HOME, with the wind behind you; going out, the path is the worst place to be. *Weak in the painting:* the houses are not yet ours, and the grass between is a little too clean.

## First step, if you say yes
Not the island: a bare field in a test world with six stones, the beat, the light and a mouse. An hour. If clicks get lost or the sign is not seen in time, I tell you before anything is built on it.

## What I need from you
1. The minute without wind: yes or no?
2. May the six lamps be shared by all visitors (my choice), or should each have their own?
3. From the animals' maker: the cow standing on the ground, and the tortoise walking slowly west and back. It would be a lee that moves.
