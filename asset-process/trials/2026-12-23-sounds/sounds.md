# Sounds of the game that ours use

Stood in `craft/server.md` until 23 December; moved here whole.

- Finding one: the game's own clips name their sounds. `run/snd.py` in the gallery lists all 1,588 of them with their names (`sequence-names.json`); `run/pcm.js` and `run/hear.py` decode a sound in the client and say how long it is, when it is loudest, how low, how much like a tone.

| Sound | From | What it is in numbers | Used for |
| --- | --- | --- | --- |
| 3879 | the bell on the Grotesque Guardians' tower, the God Wars gong | 4 s, 100 Hz, almost a pure tone, rings 3.6 s | Knellkeeper (cycle 36), the Knell |
| 7951 | the clap of the Colosseum's shockwave boss | 1.3 s, short and dry | the Heartwood shuts |
| 11267, 11268 | the heavy breath of the cow boss | 0.6 s, low, loudest at once | the Gaffer fills his bulb |
| 10768 | the gryphon's spit | 1 s, broad noise | he throws the glass |
| 8070 | a crystal grows in the Colosseum | 0.7 s, loudest at once | the glass lands |
| 3905, 9119 | the Corporeal Beast's double stomp; a crystal struck | 0.9 s at 47 Hz; 2.1 s, rings | his fists, and the shards |
| 9196 | the fire elemental's special | 2.5 s, rings 1.5 s | his breath |
| 9203 | the water elemental's special | 3 s, broad noise, rings 1.2 s | the Ferryman falls |

Nobody has listened to them: chosen by where the game uses them and by these numbers, timed by the client's own log. An ear has to judge.
