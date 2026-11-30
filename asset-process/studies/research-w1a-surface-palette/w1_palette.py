"""w1_palette.py: Part 2 (D0.2) palette grammar + six endgame palette archetypes -> data/palette.json, data/archetypes.json
Venv Python. Reads data/measure.json (surface_audit families) only.

Archetype membership is a DESIGN grouping of real exemplars (named below) by theme; the numbers for each archetype are
pooled from its members' measured families. Ramps are the members' real HSL16 tones (h, s, [L...]) per family role:
  body  = the largest family; dark = the family with the lowest median L among >= 5% area;
  metal = the family with the longest L span among the rest; accent = the most saturated family >= 2% area.
Clash mass (whole sample): area of the 2nd chromatic family when it sits >= 16 hue steps (90 deg) from the 1st and
both have sat >= 2 -- a complementary split carried by large areas.
usage: python -I -B w1_palette.py
"""
import json, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
M = json.loads((HERE / 'data/measure.json').read_text())

ARCHETYPES = {
    'volcanic-obsidian': dict(title='Volcanic / Obsidian', members=['yama', 'doom', 'tormented', 'sotetseg', 'eclipsemoon', 'maggot'],
                              ours=['kragox']),
    'aged-steel-gold': dict(title='Aged steel / restrained gold', members=['torva_b', 'torva_h', 'just_h', 'just_b', 'inq_h', 'scythe', 'avernic_d', 'tbow'],
                            ours=['helm_v5', 'caldera_roll']),
    'crimson-bronze-bone': dict(title='Crimson / bronze / bone (ToB, Sol, Oathplate)', members=['sol', 'branda', 'verzik2', 'oath_b', 'oath_h', 'dizana', 'bloodmoon', 'maxcape'],
                                ours=[]),
    'astral-abyssal': dict(title='Astral / abyssal (cool, dark, pale accent)', members=['whisperer', 'nightmare', 'bluemoon', 'virtus_h', 'virtus_b', 'voidwaker', 'duke'],
                           ours=['vaelgor2', 'kaelith4']),
    'desert-gilded': dict(title='Desert / gilded (ToA)', members=['akkha', 'kephri', 'baba', 'tumeken', 'masori_b', 'shadow', 'ward_f', 'wardens', 'toa_sarc'],
                          ours=['obelisk', 'brazier']),
    'crystal-venom-frost': dict(title='Crystalline / venom / frost', members=['vorkath', 'olm', 'hydra', 'venator', 'zebak', 'crystals', 'amox', 'noxious'],
                                ours=[]),
}
BINS = ['deep<=15', 'dark16-32', 'mid33-55', 'light56-80', 'hot>80']


def hd(a, b):
    return abs(((a - b + 32) % 64) - 32)


def roles(r):
    fs = [f for f in r.get('families', []) if f['area'] >= 0.02]
    if not fs:
        return {}
    out = {'body': fs[0]}
    big = [f for f in fs if f['area'] >= 0.05]
    out['dark'] = min(big, key=lambda f: f['L_med']) if big else fs[0]
    rest = [f for f in fs if f is not out['body']]
    if rest:
        out['metal'] = max(rest, key=lambda f: f['full_span'])
        out['accent'] = max(rest, key=lambda f: (f['sat'], f['area']))
    return out


def clash(r):
    ch = sorted([f for f in r.get('families', []) if f['sat'] >= 2], key=lambda f: -f['area'])
    if len(ch) < 2:
        return 0.0
    for f in ch[1:]:
        if hd(f['hue'], ch[0]['hue']) >= 16 and f['area'] >= 0.03:
            return float(f['area'])
    return 0.0


def main():
    pal = {}
    for k, r in M.items():
        if 'families' not in r:
            continue
        pal[k] = dict(cls=r['cls'], grp=r['grp'], clash=clash(r), n_hue_fam=r['n_hue_fam'], sat_mean=r['sat_mean'],
                      loud=r['sat_loud_share'], top2=r.get('hue_dist_top2'),
                      roles={nm: dict(h=f['hue'], s=f['sat'], area=f['area'], L=f['L_tones']) for nm, f in roles(r).items()})
    real = [v for v in pal.values() if v['grp'] == 'real']
    cm = np.array([v['clash'] for v in real])
    summary = dict(clash_share_real_with_any=float((cm > 0).mean()), clash_p90=float(np.percentile(cm, 90)),
                   clash_ours={k: v['clash'] for k, v in pal.items() if v['grp'] != 'real'})
    arch = {}
    for key, a in ARCHETYPES.items():
        mem = [M[m] for m in a['members'] if m in M and 'families' in M[m]]
        vb = {b: float(np.mean([m[f'val_{b}'] for m in mem])) for b in BINS}
        sb = {b: float(np.mean([m[f'shown_{b}'] for m in mem])) for b in BINS}
        arch[key] = dict(
            title=a['title'], members=a['members'], ours=a['ours'],
            n_col=[int(np.percentile([m['n_col'] for m in mem], q)) for q in (10, 50, 90)],
            tones_per_fam=float(np.median([m['tones_per_fam'] for m in mem])),
            step=float(np.median([m['step_median'] for m in mem])),
            sat_mean=float(np.median([m['sat_mean'] for m in mem])),
            loud=float(np.median([m['sat_loud_share'] for m in mem])),
            top2=float(np.median([m.get('hue_dist_top2', 0) or 0 for m in mem])),
            value_budget=vb, shown_budget=sb,
            roles={m['key']: {nm: dict(h=f['hue'], s=f['sat'], area=round(f['area'], 3), L=f['L_tones'])
                              for nm, f in roles(m).items()} for m in mem})
    W = json.dumps
    (HERE / 'data/palette.json').write_text(W(dict(summary=summary, subjects=pal), indent=1))
    (HERE / 'data/archetypes.json').write_text(W(arch, indent=1))
    print('clash', summary)
    for key, a in arch.items():
        print(f"\n## {a['title']}  n_col p10/50/90={a['n_col']} tones/fam={a['tones_per_fam']:.1f} step={a['step']:.1f} "
              f"satmean={a['sat_mean']:.2f} loud={a['loud']:.2f} top2={a['top2']:.0f}")
        print('   value ', ' '.join(f"{b}={v:.2f}" for b, v in a['value_budget'].items()))
        print('   shown ', ' '.join(f"{b}={v:.2f}" for b, v in a['shown_budget'].items()))
        for mk, rl in a['roles'].items():
            print('  ', mk, ' | '.join(f"{nm}: h{f['h']}s{f['s']} {f['area'] * 100:.0f}% L{f['L']}" for nm, f in rl.items()))


if __name__ == '__main__':
    main()
