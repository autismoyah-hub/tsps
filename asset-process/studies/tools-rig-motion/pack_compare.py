"""pack_compare.py [render|verify] [OUTDIR]: the Fortis Colosseum review pack (research-boss-motion-v2/inscene_compare.py,
read only) of our packed proof NPC beside Sol Heredit 12821 and Akkha 11789, and its verifier (verify.py). Every write
(arena frame cache, measurements) goes into this folder or OUTDIR (default render/tools-rig-motion-proof/pack)."""
import sys, pathlib
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rmlib as RL
import checks as CK
CK.register()
import inscene_compare as C
C.ARENA_CACHE = RL.WORK / 'arena-frames'
_resolve = C.resolve
def resolve(spec, seqs=None, ours=False):
    b = _resolve(spec, seqs, ours)
    if ours:
        b['study_key'] = CK.KEY                         # detail-board weapon window from OUR regions (not Arm B's)
        # a packed: spec has no size / height in inscene_compare: size from pack.json; height = the STAND pose's drawn height
        # after scale (the guard holds the halberd up: 714), not the rest model's (632, halberd level), or the detail board's
        # height matching is off by 17 % (verify.py failed it)
        b['size'] = int(CK.MAN['size']); import wd_measure as D; b['height'] = float(D.common(CK.KEY)[4])
    return b
C.resolve = resolve
GAP = 5                                                  # tiles between bosses (inscene_compare: 3). Our 300-unit halberd's cut and the
_row_tiles = C.row_tiles                                 # slam's forward step overlapped Sol's screen box at 3 ("widen the gap")
def row_tiles(arena, sizes, gap=3): return _row_tiles(arena, sizes, gap=max(gap, GAP))
C.row_tiles = row_tiles
mode = sys.argv[1] if len(sys.argv) > 1 else 'render'
out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else RL.PROOF / 'pack'
if mode == 'render':
    sys.argv = ['inscene_compare', str(out), '--ours', f'packed:{CK.PACKED}:{CK.NPC}=Rig-motion proof',
                '--ours-seqs', ','.join(f'{r}={s}' for r, s in (('stand', 21240), ('walk', 21241), ('attack1', 21242), ('attack2', 21243), ('death', 21244))),
                '--ref', 'npc:12821=Sol Heredit 12821', '--ref', 'npc:11789=Akkha 11789', '--film-refs', '0,1',
                '--window', 'Sol Heredit 12821=0.0,0.52,0.48,1.0'] + sys.argv[3:]
    C.main()
elif mode == 'detail':                                  # re-make ONLY the detail board into OUTDIR/detail-redo and merge it into OUTDIR's manifest
    import json, shutil
    tmp = out / 'detail-redo'
    sys.argv = ['inscene_compare', str(tmp), '--ours', f'packed:{CK.PACKED}:{CK.NPC}=Rig-motion proof',
                '--ours-seqs', 'stand=21240,walk=21241,attack1=21242,attack2=21243,death=21244',
                '--ref', 'npc:12821=Sol Heredit 12821', '--ref', 'npc:11789=Akkha 11789', '--film-refs', '0,1',
                '--window', 'Sol Heredit 12821=0.0,0.52,0.48,1.0', '--only', 'detail']
    C.main()
    man = json.loads((out / 'manifest.json').read_text(encoding='utf-8')); new = json.loads((tmp / 'manifest.json').read_text(encoding='utf-8'))
    shutil.rmtree(out / 'detail-src', ignore_errors=True); shutil.copytree(tmp / 'detail-src', out / 'detail-src'); shutil.copyfile(tmp / 'detail-crops-3x.png', out / 'detail-crops-3x.png')
    man['files']['detail-crops-3x.png'] = new['files']['detail-crops-3x.png']
    for i, s_ in enumerate(new['subjects']): man['subjects'][i]['height'] = s_['height']
    (out / 'manifest.json').write_text(json.dumps(man, indent=1), encoding='utf-8'); shutil.rmtree(tmp)
    print('detail board re-made and merged')
else:
    import verify as V
    V.main(str(out))
