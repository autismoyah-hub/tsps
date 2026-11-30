"""n2_tables.py: per-family tables of the key measures -> data/tables.md (all rows) and stdout.  PRIVATE, UNTESTED."""
import sys, pathlib, json; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import n2lib as N

D = {k: json.loads((N.DATA / 'measure' / f'{k}.json').read_text()) for k in N.SUBJECTS}


def g(d, path, default=None):
    for p in path.split('.'):
        if isinstance(d, dict) and p in d: d = d[p]
        else: return default
    return d


def limb(d, reg, key):
    vals = [v[key] for k, v in d.get('limbs', {}).items() if k.startswith(reg + '_') and v.get(key) is not None]
    return float(np.mean(vals)) if vals else None


def share(d, r): return g(d, f'budget.{r}.share', 0.0)


COLS = {
 'dragon': [
  ('tris', lambda d: d['tris']), ('L/H', lambda d: d['L_H']), ('head%', lambda d: share(d, 'HEAD_TOTAL')),
  ('skull', lambda d: g(d, 'budget.skull.tris', 0)), ('jaw', lambda d: g(d, 'budget.jaw.tris', 0)), ('horns', lambda d: g(d, 'budget.horns.tris', 0)),
  ('neck%', lambda d: share(d, 'neck')), ('torso%', lambda d: share(d, 'torso')), ('fore%', lambda d: share(d, 'foreleg')),
  ('hind%', lambda d: share(d, 'hindleg')), ('wing%', lambda d: share(d, 'wing')), ('tail%', lambda d: share(d, 'tail')),
  ('headDens', lambda d: g(d, 'budget.HEAD_TOTAL.density')), ('headSize/H', lambda d: g(d, 'head.size_H')),
  ('neckLen/H', lambda d: g(d, 'neck.length_H')), ('neckRise', lambda d: g(d, 'neck.rise_deg')), ('neckInfl', lambda d: g(d, 'neck.inflections')),
  ('foreGirth/H', lambda d: limb(d, 'foreleg', 'girth_prox_H')), ('hindGirth/H', lambda d: limb(d, 'hindleg', 'girth_prox_H')),
  ('hindVsTorso', lambda d: limb(d, 'hindleg', 'girth_vs_torso')), ('hindTaper', lambda d: limb(d, 'hindleg', 'taper')),
  ('chest/pelvis', lambda d: g(d, 'torso.front_back_ratio')), ('wingSpan/L', lambda d: g(d, 'wings.span_L')),
  ('wingTop>head/H', lambda d: g(d, 'wings.top_above_head_H')), ('headOccW34', lambda d: g(d, 'wings.head_occluded_q34')),
  ('scallops', lambda d: g(d, 'wings.scallop_notches')), ('wingTips', lambda d: g(d, 'wings.finger_tips')),
  ('teethU', lambda d: g(d, 'head.teeth_upper')), ('teethL', lambda d: g(d, 'head.teeth_lower')), ('gape', lambda d: g(d, 'head.gape_deg')),
  ('mouthNeg', lambda d: g(d, 'head.mouth_negative_share')), ('dorsalPk', lambda d: g(d, 'dorsal.ridge_peaks')),
  ('dorsalSp/L', lambda d: g(d, 'dorsal.mean_spacing_L')), ('crisp', lambda d: g(d, 'folds.ALL.crisp')), ('hard', lambda d: g(d, 'folds.ALL.hard')),
  ('skins', lambda d: g(d, 'construction.shells')), ('slit', lambda d: g(d, 'construction.slit_share'))],
 'monster': [
  ('tris', lambda d: d['tris']), ('L/H', lambda d: d['L_H']), ('W/H', lambda d: d['W_H']), ('head%', lambda d: share(d, 'HEAD_TOTAL')),
  ('torso%', lambda d: share(d, 'torso')), ('arm%', lambda d: share(d, 'arm')), ('leg%', lambda d: share(d, 'leg')),
  ('tail%', lambda d: share(d, 'tail')), ('wing%', lambda d: share(d, 'wing')), ('weap%', lambda d: share(d, 'weapon')),
  ('headDens', lambda d: g(d, 'budget.HEAD_TOTAL.density')), ('headSize/H', lambda d: g(d, 'head.size_H')),
  ('headFreeF', lambda d: g(d, 'head.head_free_front')), ('headFree34', lambda d: g(d, 'head.head_free_q34')), ('headFreeS', lambda d: g(d, 'head.head_free_side')),
  ('headOcc34', lambda d: g(d, 'head.head_occlusion_q34')), ('armTop-headTop/H', lambda d: g(d, 'shoulder_vs_head.arm_top_minus_head_top_H')),
  ('armGirth/H', lambda d: limb(d, 'arm', 'girth_prox_H')), ('armDist/H', lambda d: limb(d, 'arm', 'girth_dist_H')), ('armTaper', lambda d: limb(d, 'arm', 'taper')),
  ('armVsTorso', lambda d: limb(d, 'arm', 'girth_vs_torso')), ('legGirth/H', lambda d: limb(d, 'leg', 'girth_prox_H')),
  ('legVsTorso', lambda d: limb(d, 'leg', 'girth_vs_torso')), ('teethU', lambda d: g(d, 'head.teeth_upper')), ('teethL', lambda d: g(d, 'head.teeth_lower')),
  ('gape', lambda d: g(d, 'head.gape_deg')), ('dorsalPk', lambda d: g(d, 'dorsal.ridge_peaks')), ('dorsalSp/L', lambda d: g(d, 'dorsal.mean_spacing_L')),
  ('dorsalProm/H', lambda d: g(d, 'dorsal.mean_prominence_H')), ('torsoCrisp', lambda d: g(d, 'folds.torso.crisp')), ('torsoHard', lambda d: g(d, 'folds.torso.hard')),
  ('crisp', lambda d: g(d, 'folds.ALL.crisp')), ('hard', lambda d: g(d, 'folds.ALL.hard')), ('spikes', lambda d: sum(v['count'] for v in d.get('spikes', {}).values())),
  ('skins', lambda d: g(d, 'construction.shells')), ('slit', lambda d: g(d, 'construction.slit_share'))],
 'humanoid': [
  ('tris', lambda d: d['tris']), ('H/W', lambda d: 1 / d['W_H']), ('head%', lambda d: share(d, 'HEAD_TOTAL')), ('torso%', lambda d: share(d, 'torso')),
  ('arm%', lambda d: share(d, 'arm')), ('leg%', lambda d: share(d, 'leg')), ('weap%', lambda d: share(d, 'weapon')), ('cape%', lambda d: share(d, 'cape')),
  ('wing%', lambda d: share(d, 'wing')), ('headDens', lambda d: g(d, 'budget.HEAD_TOTAL.density')), ('headH/H', lambda d: g(d, 'humanoid.head_height_H')),
  ('headFreeF', lambda d: g(d, 'head.head_free_front')), ('headOcc34', lambda d: g(d, 'head.head_occlusion_q34')),
  ('shoulder/H', lambda d: g(d, 'humanoid.shoulder_span_H')), ('stance/H', lambda d: g(d, 'humanoid.stance_width_H')), ('stanceD/H', lambda d: g(d, 'humanoid.stance_depth_H')),
  ('armTop-headTop/H', lambda d: g(d, 'shoulder_vs_head.arm_top_minus_head_top_H')),
  ('armGirth/H', lambda d: limb(d, 'arm', 'girth_prox_H')), ('armTaper', lambda d: limb(d, 'arm', 'taper')), ('armJumps', lambda d: limb(d, 'arm', 'girth_jumps')),
  ('legGirth/H', lambda d: limb(d, 'leg', 'girth_prox_H')), ('legJumps', lambda d: limb(d, 'leg', 'girth_jumps')),
  ('wGapF/H', lambda d: g(d, 'humanoid.weapon_head_gap_front_H')), ('wOvF', lambda d: g(d, 'humanoid.weapon_head_overlap_front')),
  ('wOcc34', lambda d: g(d, 'humanoid.weapon_head_occluded_q34')), ('wOccF', lambda d: g(d, 'humanoid.weapon_head_occluded_front')),
  ('wReach/H', lambda d: g(d, 'humanoid.weapon_reach_H')), ('capeHem', lambda d: g(d, 'humanoid.cape_hem_notches')),
  ('crisp', lambda d: g(d, 'folds.ALL.crisp')), ('hard', lambda d: g(d, 'folds.ALL.hard')), ('skins', lambda d: g(d, 'construction.shells')),
  ('mainSkin', lambda d: g(d, 'construction.main_shell_share')), ('slit', lambda d: g(d, 'construction.slit_share'))],
}


def fmt(v):
    if v is None: return '-'
    if isinstance(v, (bool,)): return str(v)
    if isinstance(v, (int, np.integer)): return str(int(v))
    if isinstance(v, float):
        if abs(v) >= 100: return f'{v:.0f}'
        return f'{v:.3f}' if abs(v) < 1 else f'{v:.2f}'
    return str(v)


def table(fam):
    keys = N.FAMS[fam]; rows = []
    for name, fn in COLS[fam]:
        vals = [fn(D[k]) for k in keys]
        rv = [v for k, v in zip(keys, vals) if N.SUBJECTS[k]['src'] != 'ours' and v is not None]
        rows.append((name, vals, rv))
    return keys, rows


if __name__ == '__main__':
    out = []
    for fam in COLS:
        keys, rows = table(fam)
        out.append(f'\n### {fam}\n')
        out.append('| measure | ' + ' | '.join(N.SUBJECTS[k]['label'].replace('OURS ', '*') for k in keys) + ' | real p25-p75 (median) |')
        out.append('|---' * (len(keys) + 2) + '|')
        for name, vals, rv in rows:
            rng = (f'{fmt(float(np.percentile(rv, 25)))}-{fmt(float(np.percentile(rv, 75)))} ({fmt(float(np.median(rv)))})' if rv else '-')
            out.append(f'| {name} | ' + ' | '.join(fmt(v) for v in vals) + f' | {rng} |')
    txt = '\n'.join(out)
    (N.DATA / 'tables.md').write_text('# N2 measure tables (PRIVATE, cache-derived). UNTESTED.\n' + txt, encoding='utf-8')
    print(txt)
