# Canary, Downcast, Warden, Pelagios: with their fights

Four bosses made again on 22 December (`notes*.md`, one `notes.md` a boss), and since 23 December the fights they are played with (`E:/osrs-gallery`, rounds 8 to 16). **Nothing is accepted.** None has a place of his own: `pen/` is an open pen of the game's things, eighteen by twelve tiles.

| | What he does | Answer | Ticks |
| --- | --- | --- | --- |
| The Last Canary | peck, cage (16) | Protect from Melee | 1: pray by habit |
| | **song** (42): his throat fills and lights up | Protect from Magic | 4 |
| The Downcast | heels, whirl (16, 14) | Protect from Melee | 1 |
| | **the fall** (45): throws himself up, two dark soles grow round him | out from before him: struck are the tiles under him and under his toes, no longer a ring round him | 5 |
| The Sand Warden | fire (16; reaches two tiles) | Protect from Melee | 1 |
| | **lock-up** (45): he brings you four tiles before him, the shadows of two hands come in from both sides | two steps, out from between them: three by three tiles are struck, and the shadows go round all nine | 5 |
| Pelagios | fists, bite (16) | Protect from Melee | 1 |
| | **the mouth** (40): two eyes rise, two lamps on your tile | step off it | 4 |

360 hit points each, level 391 to 405: chosen, not tuned. No second forms. Won live 25 of 25.

What the client changed, now in the sources: the Warden's sign takes five ticks for four (`lockup_warn` 150 cycles, the mark with it) and his hands closed on three by three tiles; the marks of the Warden and the Downcast are drawn 1.4 times as wide (`"scale"` in their `effects/asset.json`), or the body hides them; the Warden's marks point the way he faces (`export --turned`).

Decided 24 December: where a tile was struck and looked safe the blow shrinks to what is drawn. The Warden's hands the other way round, after a try: with only three tiles struck 24 of 30 right answers went unhurt, with the nine 17 of 17 (the safe tiles lay right beside his hands, and a click there hits him). So the nine stay, and the MARK is drawn as large: the outer fingers of both hands go round them and meet (`warden/effects/build.py`). The Downcast's soles: 13 of 14 fewer; the one between his great toes stays, straight before him, or whoever stands there and does nothing is never hurt (56 of 56). Two tiles under the Warden's wrists look struck and are safe, as before.

`BOSS/fight.json` is the fight in names; `bash make_all.sh export` builds all four, exports them and writes `BOSS/export/fight.json` with the numbers (`make_fight.py`). `osrs.py encounter adopt BOSS/export DEST` makes it ready for a server.
