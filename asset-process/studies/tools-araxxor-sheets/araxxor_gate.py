"""Teacher gate for an Araxxor 13668 rebuild: the teacher_gate.py 'rebuild-npc' scoring, for Araxxor, through the
araxxor_titan wrapper (one-model real mesh). Results go to ./teacher-only/13668/submissions/<stem>-XXXX/.

usage (Git Bash):
  <PYTHON> -I -B araxxor_gate.py rebuild-npc 13668 PATH/submission.json

Scores, for each of the nine gate attacks (the eight of TRACK2-TARGET.md plus 11493 acid_cannon): the stock gate_npc gate (definition, size, faces, colours, outlines, labels,
stand / walk / attack / death motion), then decomp's solid-body paint/light split; finally the opaque small-mark
detail line. Exit code = worst verdict (0 PASS, 1 BORDERLINE, 2 FAIL). The submission must be ONE model file:
the body first, then the dome as its last faces (face label 255, vertex label 255, alpha 254); structure lines are
printed first and are informational (the drawn comparison is what scores).
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import araxxor_titan as A
from araxxor_titan import tl, L, gate_npc, decomp, detail, detailgate, NPC, ATTACKS, EXTRA, DEATH, HERE, write
GATE_ATTACKS = ATTACKS + EXTRA      # 11493 acid_cannon is a distinct motion (packet sequence-distinctness.json); 11477 = 11478 in body motion
import argparse, tempfile, contextlib, json, collections

def structure(path):
    j = json.loads(path.read_text()); print('STRUCTURE | model files |', len(j['models']), '| one required', flush=True)
    m, _ = tl.ours_mesh(path)                     # raises 'one-model definitions only' on two files
    f = len(m['faces']); tail = range(max(0, f - 380), f)
    dome = sum(1 for i in tail if m['alpha'][i] == 254 and m['face_skins'][i] == 255)
    print('STRUCTURE | faces |', f, '| real 3730', flush=True)
    print('STRUCTURE | last 380 faces that are alpha 254 + face label 255 (the dome) |', dome, '| real 380', flush=True)
    print('STRUCTURE | alpha bytes |', dict(sorted(collections.Counter(m['alpha']).items())), flush=True)

def run(path, attacks=GATE_ATTACKS, detail_line=True):
    parent = HERE / 'teacher-only' / str(NPC) / 'submissions'; parent.mkdir(parents=True, exist_ok=True)
    w = Path(tempfile.mkdtemp(prefix=path.stem + '-', dir=parent))
    A.setup(w); print(w, flush=True)
    structure(path)
    worst = 0; summary = dict(submission=str(path), attacks={})
    for attack in attacks:
        L.KNOWN_SEQS[NPC]['attack'] = attack
        with (w / f'gate-{attack}.txt').open('w') as fp, contextlib.redirect_stdout(fp):
            code, rows, _ = gate_npc.gate(NPC, str(path), overrides=dict(attack=attack, death=DEATH))
        for row in rows: print(row['name'], row['value'], row['verdict'], sep=' | ')
        print('Attack', attack, gate_npc.LEVELS[code], flush=True)
        worst = max(worst, code)
        with (w / f'tone-{attack}.txt').open('w') as fp, contextlib.redirect_stdout(fp):
            out = decomp.run(f'tone-{attack}', NPC, path, pictures=False)
        wt = decomp.agg(out['cells'], lambda c: c['all'])
        print('Solid body · paint and light', wt['paint_alone'], wt['light_alone'], flush=True)
        summary['attacks'][attack] = dict(verdict=gate_npc.LEVELS[code], counts=dict(collections.Counter(r['verdict'] for r in rows)),
                                          not_pass=[[r['name'], r['value'], r['verdict']] for r in rows if r['verdict'] in ('FAIL', 'BORDERLINE')],
                                          paint_alone=wt['paint_alone'], light_alone=wt['light_alone'])
    if detail_line:
        L.KNOWN_SEQS[NPC]['attack'] = ATTACKS[0]
        result = detailgate.line(detail.run(f'submission={NPC}:{path}'))
        detailgate.show(result); write(w / 'detail.json', result)
        worst = max(worst, gate_npc.LEVELS.index(result['verdict']))
        summary['detail'] = result['verdict']
    summary['verdict'] = gate_npc.LEVELS[worst]
    write(w / 'summary.json', summary)
    print('OVERALL', gate_npc.LEVELS[worst], flush=True)
    return worst

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['rebuild-npc'])
    p.add_argument('npc', type=int, choices=[NPC])
    p.add_argument('definition', type=Path)
    p.add_argument('--attacks', help='comma list (Teacher calibration only); default: the nine gate attacks')
    p.add_argument('--no-detail', action='store_true', help='skip the small-mark line (calibration only)')
    args = p.parse_args()
    att = [int(x) for x in args.attacks.split(',')] if args.attacks else GATE_ATTACKS
    sys.exit(run(args.definition.resolve(), att, not args.no_detail))
