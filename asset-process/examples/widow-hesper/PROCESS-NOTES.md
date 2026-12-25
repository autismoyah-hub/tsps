# Process notes (frozen v14), written as things happen

1. (start) craft/figure.md, the only chapter for people, says nothing at all about talking heads (chat heads): no head_models, no
   chat animations, no tool to picture a head as the chat box shows it, no example has one (salt-raker notes: "He has no talking
   head yet"). START.md's kind table does not list it either. Instead: read kit/osrskit/codec/npcdef.py (head_models) and will
   write my own script around the kit's renderer, studying real NPCs' head_models.
2. (start) craft/figure.md gives no idle advice for one person: it says use clip 808 (the common human idle). The need asks for an
   idle of their own; craft/motion.md covers own skeletons and creature skins, not how to add a clip to a figure made of the
   game's parts on the human skeleton. Will work it out from kit/osrskit (rig/skeleton).
3. The chat box head: nothing in the kit draws it. Took the camera from interface 231 comp 2 (xan 40, yan 1882, zoom 796; the
   kit's ifcodec skips these 17 bytes, I read them raw), rendered posed head models with kit/bin/stage.exe, composited on the
   parchment (sprite 1017). Chat sequences (588.. chatneu, 567.. chathap, 610.. chatsad) carry TWO frame lists (frames and
   chat_frames); the world renderer plays only the first, so each step is baked: model.posed(frame) then posed(chat frame).
4. An idle "that belongs to one person" for a human figure: the figure chapter gives only clip 808; motion.md's Rig is for own
   skeletons/creatures. No tool edits a game clip on the human skeleton. Wrote src/anim.py: decode frames of 813/1146, add turns,
   solve the arms with scipy against model.posed (float copy), write seq.dat + frame files with codec.animlib on base 0. The
   overlay accepts such a folder in asset.json "clips" and the client plays it.
5. craft/gear.md says a new held thing goes on label 50, but not how to author it so that it sits in the fist: the rest pose is not
   the held pose. Authored it in the posed figure and carried it back through the inverse of label 50's motion (src/kitbits.py).
6. craft/figure.md says size/peers etc. but `board` shows the idle clip only at frame 0 and `motion`/`walk` are needed for the rest;
   fine. Its "Nothing to build" does not hold once a hat is added: asset.json then needs "build" and the file names in "models".
7. Chat head in practice: the client centres a head by its height, so a tall hat pushes mouth and chin under the box edge and the
   brim hides the eyes when the head nods. Had to raise the whole head 30 units and lift the front of the brim; only a moving
   picture showed it. Worth a sentence and a command in figure.md.
8. `export` has no chat head (asset.json has no head_models key; export.py never writes them). npcdef supports them. A talking
   townsperson cannot be handed to a server with the kit alone.
9. craft/figure.md "Skin (4550) stays" and "recolor by pairs": fine. But nothing on how old age or one person's looks can be got:
   the old-woman head parts are few (378/103) and young.
10. `check` calls every figure made by the chapter's own route a copy (BAD "70% of vertices are also ours"). The chapter should
    say that this BAD is expected, or the check should skip game-part models.
11. A solver note for whoever adds arm clips: the human wrist group pivots on the hand's own vertices (labels 198/204 do not
    exist on NPC parts), so large wrist turns detach the hand. The forearm also keeps its rest lighting when raised.
12. craft/blind.md: a lineup puts ours' tall boathook partly off the top of the walk sheet (frame is sized for people).
    figure.md step 7 says `motion . walk PEER`; that worked well and was the best tool of the chapter, with `parts`.
13. What helped most: `parts` (chose the whole figure from it in one picture), `board` against real peers, METHOD's "three
    briefs" and blockouts, blind.md's warning about pose/tool/age of company.
14. PYTHONDONTWRITEBYTECODE=1 was set for every run so that nothing was written under frozen/.
