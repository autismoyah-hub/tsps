# Asking judges: what they can see, and what not

A judge is a fresh AI agent that sees one picture and nothing else. **It says "ready to be shown" at most. Only the owner accepts.** If you cannot start judges, draw the pictures all the same, look yourself, and write that nobody was asked.

**Written anew on 26 December 2026.** Until then nearly every number here came from one question, ours among three real ones, "which is not Jagex's?" (`osrs.py lineup`). Then somebody put SPOILT real bodies and movements into it: a bear in a cyan shell, an ibex with its knees at its ankles, an attack run backwards. They were found as often as by chance. The old chapter lies in `archaeology/blind-until-26-december.md`; of its counts and all in `trials/`, `examples/` and the other chapters:
- **every LOW count has fallen** ("not told from a real one", "passes", "found 1 of 8"). Nobody has shown those pieces good; nobody has shown them bad.
- **every count of a movement has fallen,** low and high.
- a HIGH count of a standing piece beside a low count of a real one in the same place still says that something was found. Not what.

## What sees what (every row tried with something plainly spoilt)

| Question | Sees | Blind for |
| --- | --- | --- |
| **The same body twice,** one above the other: "which is as the game's artists made it?" (`osrs.py pair OLD NEW OUT`) | nearly everything, gross 42 of 48, mild 37 of 48 | nothing found yet; but small gains need 16 judges |
| **Two clips on one body,** sixteen moments with their cycles (`pair OLD NEW OUT --clip attack`) | attacks 16 of 18, walks 8 of 8, deaths 14 of 16 | |
| Two DIFFERENT creatures standing, ours beside a real one (`pair A B OUT`) | paint and surface, 25 of 32 | shape and proportion, 30 of 64. And a judge may just not like one of them |
| Two different creatures MOVING | | everything, 4 of 12. The tool refuses it |
| One PAINTING alone: "how sure is it in the game, 0 to 100?" (paintings only with paintings: the client's light alone is worth 25 to 35 points) | how LOUD the design is: plain animals 47, with honeycomb or pearls laid on 16; the kind and people it comes from | anything about a finished MODEL (a goose without eyes 67); faults of the body (.65 and .53, blind is .50); how a place is laid (54 against 50) |
| **Two views of places side by side,** ours and a real one nobody can name: "which did the game's artists lay out?" | a strewn place 28 of 30 | drawn by hand so far, no command |
| The line-up, one among three real ones (`lineup`) | | 8 of 24 gross, 8 of 24 mild, 5 of 16 moving; chance is 6 of 24. **Do not use it for a verdict.** |
| "Which four of these twelve could you still describe in a week?" (`lineup --memory`) | not tried with a known answer: a help in choosing, no proof | |

**Whatever you ask, also a question of your own: put something plainly spoilt among it first. If the judges miss it, their other answers mean nothing.** `judge deal` does this by itself for pairs.

## The order of work

1. **The form: your own eye,** at play size, beside real ones. Between two that are level the memory question, five judges, a seed each: `osrs.py lineup --memory A,B,C OUT --seed 1`; give each version its own paint.
2. **The design, before it is built or as a blockout:** alone, "how sure is it in the game?", three or more judges, real ones of the kind among them and one loud one as the check. It tells you whether you are too loud, not whether you are good. **Loud is what gives ours away:** things stuck on, a second bright stuff, too many ideas (`craft/ideas.md`).
3. **Each round of finishing against the one before:**

       osrs.py pair OLD NEW OUT                     standing, four sides;  --clip attack|walk|death  moving
       osrs.py judge deal ROOM OUT [OUT2 ..] --judges 8      a copy a judge under a code, both ways round, a spoilt check before each; the words for the agents in ROOM-key/tasks.md
       osrs.py judge answer ROOM FILE ..                     their whole replies
       osrs.py judge count ROOM                              the checks first; then how often NEW was taken, above and below

   (OLD: copy the folder before you change anything big.)
4. **Each movement by MEASURE beside real ones** (length, rest after the blow, speed: `craft/motion.md`), and on a skeleton of the game's own also as a pair with the real clip: `pair A A OUT --clip attack,12496`.
5. **A place** side by side with a real one of its kind and size, sides balanced, a strewn one among them; before that `osrs.py scenery placing`.

## Asking

- **Judges are Opus.** Fable names the second one whatever it is (28 of 40) and is of use only where the fault is loud. Sonnet and Haiku are no judges.
- **Both ways round, always.** Judges take the first body for the original: spoilt below it was found 48 of 48, spoilt above 31 of 48. **Where both answers name the same one, they were right 31 times of 31;** where they differ, a difference was seen and nobody knows which is better.
- **Of eight judges only 8 says something** (a coin gives 7 or more once in 14). For a small gain sixteen, and 13 of them.
- **Read the reasons** (`ROOM-key/pairs.csv`). A reason that names a PLACE is worth looking at ("the hind knee turns inside out"): mend that place and nothing else. A reason that names a manner ("stiff", "smooth", "even") is habit, said of real ones as often. A right answer for a wrong reason is no answer. A judge says his reason as firmly when he is wrong.
- **Write down what you expect before you ask,** with the count at which you would change your mind, and count what you said you would count.
- A fresh agent for each picture. A path or a name that says nothing: ".../rime/..." hinted at ice.
- **A dark see-through disc under ours and nobody else names ours.** `pair` takes it off; in pictures of your own do it yourself. The same ground, light, camera, size and kind of pose for both.
- Do not ask "which looks as if it had always been in the game?" of anything new: it asks for memory and for 2007.
- **Ask in so many words "does anything here look as if it mocked a person or a people?"** of every form that could.

## What an answer is worth

- **It finds the odd one, not the false one.** On the owner's own 28 line-ups the judges caught ours 16 times, the owner 19 times, and not the same ones.
- **"No difference seen" is not "as good as the game's".** Proportions by measure (`osrs.py legs`, `table`), looks by your own eye and the owner's.
- **Believed and wanted pull apart.** No real creature was picked once in 76 choices when judges were asked which they would rather have; scenes and jokes were. An area needs quiet ones that are believed and one that is wanted; do not ask one creature for both (`archaeology/W11-CONSTRUCTION.md`, 9 and 13).
- **The company decides as much as the piece.** Put it beside its like: a plain animal among plain ones, everything of the years since 2019.
- When each cure is followed by another reason for the same part, the part is the idea: take another idea. After the third mending of one place stop.
- **Judges are models, not players.** What they cannot see a player may, and the other way round.
