"""armour_study.py: the survey. Private: cache-derived numbers.

usage: P armour_study.py [helms|pieces|items|test|scale|all]     (default all)
  helms   -> data/helms.json      every helm (real + ours), measures of armlib.helm_measures
  pieces  -> data/pieces.json     body and legs of the real sets and ours (+ seams between body and legs)
  items   -> data/items.json      complete-item records: female, ground/inventory, chathead, icon fields
  scale   -> data/scale.json      pixels per game unit at game zoom (300) and close zoom (130), from the client
  test    -> data/test.json, data/test.md   the pre-registered test of PREREG.md (needs helms)
Then tables.py writes the markdown tables used in ARMOUR-CRAFT.md.
"""
import sys, json, itertools, pathlib, subprocess
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import armlib as A

D = A.HERE / 'data'
D.mkdir(exist_ok=True)


def helms():
    out = {}
    for key, iid, label, grp, body, legs in A.REAL_HELMS:
        R = A.helm_measures(A.worn_real(iid)); R.update(label=label, group=grp, src=f'item:{iid}')
        out[key] = R; print('helm', key, R['faces'], flush=True)
    for key, path, label, grp, spec in A.OURS_HELMS:
        if not pathlib.Path(path).exists():
            print('MISSING', path); continue
        R = A.helm_measures(A.worn_ours(path)); R.update(label=label, group=grp, src=str(path))
        out[key] = R; print('helm', key, R['faces'], flush=True)
    A.jdump(out, D / 'helms.json')


def pieces():
    out = {}
    for key, label, b, l in A.REAL_SETS:
        mb, ml = A.worn_real(b), A.worn_real(l)
        out[key] = dict(label=label, kind='real', body=A.piece_measures(mb, 'body'), legs=A.piece_measures(ml, 'legs'),
                        seam=A.seam_check(mb, ml), ids=[b, l])
        print('set', key, flush=True)
    for key, label, bp, lp, verdict in A.OURS_SETS:
        mb, ml = A.worn_ours(bp), A.worn_ours(lp)
        out[key] = dict(label=label, kind='ours', verdict=verdict, body=A.piece_measures(mb, 'body'),
                        legs=A.piece_measures(ml, 'legs'), seam=A.seam_check(mb, ml), paths=[str(bp), str(lp)])
        print('set', key, flush=True)
    A.jdump(out, D / 'pieces.json')


def items():
    ids = sorted({x for r in A.REAL_HELMS for x in (r[1], r[4], r[5])})
    out = {}
    for i in ids:
        try:
            out[str(i)] = A.item_record(i); print('item', i, A.item(i)['name'], flush=True)
        except Exception as e:
            print('item', i, 'FAILED', e)
    A.jdump(out, D / 'items.json')


def scale():
    """pixels per game unit: Torva helm drawn with and without, at the board's two zooms."""
    from PIL import Image
    res = {}
    for zoom, cell in ((300, '170x170'), (130, '320x340')):
        ims = []
        for e in ('item:26382+item:26384', 'item:26384'):
            p = A.HERE / 'work' / f'scale-{zoom}-{len(ims)}.png'
            r = subprocess.run([A.PY, '-I', str(A.ROOT / 'tools/pose.py'), str(p), e, '--zoom', str(zoom), '--aim', 'head',
                                '--cell', cell, '--yaw', '0', '--keep-bmp'], capture_output=True, text=True)
            if r.returncode:
                raise SystemExit(r.stdout + r.stderr)
            bmp = p.with_suffix('.bmp')
            ims.append(np.asarray(Image.open(bmp).convert('RGB')).astype(int)); bmp.unlink()
        diff = np.abs(ims[0] - ims[1]).sum(2) > 0
        ys, xs = np.nonzero(diff)
        # helm height 164 (lowest) .. 205 (top); the diff also loses the hidden hair, so use the top and the width
        m = A.shell(A.worn_real(26382))
        lo, hi = m['V'][np.unique(m['F'])].min(0), m['V'][np.unique(m['F'])].max(0)
        res[zoom] = dict(px_w=int(xs.max() - xs.min() + 1), units_w=float(hi[0] - lo[0]),
                         px_per_unit=float((xs.max() - xs.min() + 1) / (hi[0] - lo[0])))
        print('scale', zoom, res[zoom])
    A.jdump(res, D / 'scale.json')


# --------------------------------------------------------------------------------------------- the test
MEASURES = ['sig_paired', 'visor_framed', 'visor_recess', 'visor_rim_contrast', 'void_straight', 'fold_concave',
            'flat_paint_change', 'cavity_dL', 'plate_big_share']
ALL = A.ACC + A.REJ
CI = ALL.index('umbralC')


def best_cut(z, y):
    u = np.unique(z)
    cuts = np.r_[u[0] - 1, (u[1:] + u[:-1]) / 2, u[-1] + 1]
    err = np.array([((z > c) != (y == 1)).sum() for c in cuts])
    tied = cuts[err == err.min()]
    return float(tied[len(tied) // 2]), int(err.min())


def loo(z, y):
    pred = np.zeros(len(z), int)
    for i in range(len(z)):
        msk = np.ones(len(z), bool); msk[i] = False
        c, _ = best_cut(z[msk], y[msk]); pred[i] = int(z[i] > c)
    return pred


def test():
    H = json.load(open(D / 'helms.json'))
    y = np.array([1] * len(A.ACC) + [0] * len(A.REJ))
    combos = list(itertools.combinations(range(len(ALL)), len(A.ACC)))
    res = {}; exp_s = exp_l = 0.0
    lines = ['| measure | ' + ' | '.join(ALL) + ' | ACC band | LOO /14 | C called REJ | survives | p(chance) |',
             '|' + '---|' * (len(ALL) + 6)]
    for mname in MEASURES:
        x = np.array([H[k][mname] if H[k].get(mname) is not None else np.nan for k in ALL], float)
        x = np.nan_to_num(x, nan=0.0)
        p = loo(x, y); ok = int((p == y).sum()); c_ok = bool(p[CI] == 0)
        hits = hits_l = 0
        for cb in combos:
            yy = np.zeros(len(ALL), int); yy[list(cb)] = 1
            pp = loo(x, yy); n_ok = int((pp == yy).sum())
            if n_ok >= 12:
                hits_l += 1
                if yy[CI] == 0 and pp[CI] == 0:
                    hits += 1
        pr, pl = hits / len(combos), hits_l / len(combos)
        exp_s += pr; exp_l += pl
        acc = x[:len(A.ACC)]
        res[mname] = dict(values=dict(zip(ALL, x.tolist())), loo=ok, c_called_rej=c_ok, survives=bool(ok >= 12 and c_ok),
                          p_survive=pr, p_loo12=pl, acc_min=float(acc.min()), acc_max=float(acc.max()),
                          rej_below_acc_min=[k for k, v in zip(ALL[len(A.ACC):], x[len(A.ACC):]) if v < acc.min()],
                          predicted=[ALL[i] for i in range(len(ALL)) if p[i] == 1])
        lines.append(f'| `{mname}` | ' + ' | '.join(f'{v:.2f}' for v in x) +
                     f' | {acc.min():.2f}..{acc.max():.2f} | {ok} | {"yes" if c_ok else "no"} | {"YES" if ok >= 12 and c_ok else "no"} | {pr:.3f} |')
        print(mname, ok, c_ok, round(pr, 3), flush=True)
    res['_expected_survivors_by_chance'] = exp_s
    res['_expected_loo12_by_chance'] = exp_l
    lines.append(f'\nExpected survivors by chance over the {len(MEASURES)} measures: {exp_s:.3f}; reaching 12/14 alone: {exp_l:.3f}.')
    A.jdump(res, D / 'test.json')
    (D / 'test.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    for name, fn in (('helms', helms), ('pieces', pieces), ('items', items), ('scale', scale), ('test', test)):
        if what in (name, 'all'):
            fn()
