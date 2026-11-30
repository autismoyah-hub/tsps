"""w1_texatlas.py: Part 3 (D0.3) -- texture / transparency / priority craft atlas. Venv Python, real client renders.
-> data/alpha-sample.json (per W1-A subject: alpha-band breakdown), data/texatlas.json (board-03 content),
   work/texatlas/<key>-lit.png and -mat.png
Alpha bands (raw transparency byte; 0 = opaque, larger = more transparent):
  soft   1..50     near-opaque softening (>= 80% opaque)          map colour: cyan
  glass  51..150   energy / glass / membranes                     map colour: magenta
  faint  151..253  faint shells, glows, ground shadow decals      map colour: blue
  hot    any translucent face with painted L >= 90                map colour: yellow (overrides the band)
  textured faces keep their texture in the material map; opaque bare-HSL faces are grey L40.
usage: python -I -B w1_texatlas.py sample | atlas | render
"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import w1lib as W
R = W.R
TA = W.WORK / 'texatlas'; TA.mkdir(exist_ok=True)
BANDS = [('soft', 1, 50), ('glass', 51, 150), ('faint', 151, 253)]

EXEMPLARS = [
    ('lava_mask', 'Lava dragon mask: animated lava tex 40 as INSET panels (28% of area) framed by near-black bare HSL (frame L median 16)'),
    ('volc_whip', 'Volcanic abyssal whip: tex 40 on the lash only (46%), dark HSL handle'),
    ('frozen_whip', 'Frozen abyssal whip: ice tex 53 inset (52%), frame L 0'),
    ('msb_i', 'Magic shortbow (i): animated tex 34 (94% transparent texels = sparkle overlay)'),
    ('crystal_helm', 'Crystal helm: crystal look from bare HSL + flat facets, no texture'),
    ('saeldor', 'Blade of saeldor: crystal blade from HSL, no texture'),
    ('infernal', 'Infernal cape: texture 59 (lava) inset on 41% of the area, framed by bare-HSL near-black rim and back'),
    ('oak', 'Varlamore oak (2024): 88% textured - foliage tex 8 + bark tex 60; the counterexample: organic scenery IS textured'),
    ('kragox', 'OURS Kragox [Strong]: 6% translucent venom shells alpha 85/150/205 over an opaque ember core'),
    ('verzik3', 'Verzik P3: 41% of the area at alpha 25-200, mostly SOFT 25-50 over the body; priorities 1-5 layer the shell'),
    ('nightmare', 'The Nightmare: 65% translucent; soft body + glass tendrils; dark opaque core'),
    ('araxxor', 'Araxxor: 39% translucent (alpha 10-200): soft carapace sheen + glass venom sacs'),
    ('akkha', 'Akkha: 64% translucent, 185 colours: layered soft gold shells over opaque body, priorities 0-10'),
    ('muspah', 'Phantom Muspah: 100% at alpha 49-50 (whole body soft-ghost), zero opaque paint'),
    ('bluemoon', 'Blue Moon: 46% translucent ice/moon armour shells alpha 19-99'),
    ('olm', 'Great Olm head (loc): 21% soft/glass crystal growths, priorities 0-6'),
    ('ward_f', "Elidinis' ward (f): 74% glass alpha 100/130 at priority 10, bare-HSL frame"),
    ('venator', 'Venator bow: 38% glass alpha 150 energy limbs (priority 10) on an opaque grip'),
    ('shadow', "Tumeken's shadow: 8% alpha 140 orb, opaque gold/black staff"),
    ('elysian', 'Elysian spirit shield: 89% glass (alpha 75/150): the sigil shell'),
    ('toa_sarc', 'ToA vault sarcophagus: 35% translucent gold sheen + ground shadow, priorities 0-9'),
    ('camtorum', 'Cam Torum brazier: 28% translucent (flame alpha 80 + shadow decal 245)'),
]


def sample():
    out = {}
    for k in W.REG:
        s = W.load(k); M = W.combined(s)
        V = M['V'].astype(float); F = M['F']
        a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
        al = M['alpha']; col = M['colors']; L = col & 127
        drawn = (al < 254) & (col < 65534) & (a > 0)
        A = a[drawn].sum() or 1
        r = dict(cls=s['cls'], grp=s['grp'])
        for nm, lo, hi in BANDS:
            sel = drawn & (al >= lo) & (al <= hi) & (M['tex'] < 0)
            r[f'{nm}_area'] = float(a[sel].sum() / A)
            r[f'{nm}_L'] = float(np.median(L[sel])) if sel.any() else None
            r[f'{nm}_prio'] = sorted(set(M['prio'][sel].tolist()))
        tr = drawn & (al > 0) & (M['tex'] < 0)
        r['hot_area'] = float(a[tr & (L >= 90)].sum() / A)
        r['opaque_prio'] = sorted(set(M['prio'][drawn & (al == 0)].tolist()))
        # shadow decals: faint, near-black, flat on the ground (normal ~vertical, at the model's lowest y)
        if (drawn & (al >= 151)).any():
            ymax = V[:, 1].max()
            low = np.array([V[f, 1].min() >= ymax - 2 for f in F])
            r['shadow_decal_area'] = float(a[drawn & (al >= 151) & (L <= 20) & low].sum() / A)
        out[k] = r
    W.jdump(W.DATA / 'alpha-sample.json', out)
    for c in ('boss', 'armour', 'weapon', 'scenery'):
        rs = [v for v in out.values() if v['cls'] == c and v['grp'] == 'real']
        print(c, len(rs), ' '.join(f"{b}: any {np.mean([v[f'{b}_area'] > 0.005 for v in rs]):.0%} med-if-any "
                                   f"{np.median([v[f'{b}_area'] for v in rs if v[f'{b}_area'] > 0.005] or [0]):.2f}"
                                   for b in ('soft', 'glass', 'faint', 'hot')))


def atlas():
    T = json.loads((W.DATA / 'textures.json').read_text())
    D = json.loads((W.DATA / 'texture-defs.json').read_text())
    rows = T['rows']
    tex_models = Counter(); tex_faces = Counter(); tex_use = defaultdict(Counter)
    for r in rows:
        for t, n in r['tex_ids'].items():
            tex_models[t] += 1; tex_faces[t] += n
            for o in r['owners'][:3]:
                tex_use[t][' '.join(o.split()[2:])[:30]] += 1
    textured = [r for r in rows if r['textured']]
    transl = [r for r in rows if r['translucent']]
    ta = np.array([r['textured_area'] for r in textured])
    fr = np.array([r.get('tex_framed_share', 0) for r in textured if r.get('tex_edges')])
    hot = np.array([r['transl_hot_share'] for r in transl])
    alpha_vals = Counter()
    for r in transl:
        for v, n in r['alpha_values'].items():
            alpha_vals[int(v)] += n
    av = np.array(sorted(alpha_vals.elements()))
    top = []
    for t, n in tex_models.most_common(30):
        d = D.get(str(t), {})
        top.append(dict(id=int(t), models=n, faces=tex_faces[t], anim=bool(d.get('speed')),
                        use=', '.join(u for u, _ in tex_use[t].most_common(2)) or '(no named owner)'))
    stats = dict(scanned=T['scanned'], min_id=T['min_id'], textured_models=len(textured), translucent_models=len(transl),
                 textured_model_share=len(textured) / T['scanned'], translucent_model_share=len(transl) / T['scanned'],
                 textured_area_p10_50_90=[float(np.percentile(ta, q)) for q in (10, 50, 90)],
                 textured_wrap_share=float((ta > 0.9).mean()), textured_patch_share=float((ta < 0.5).mean()),
                 framed_p10_50_90=[float(np.percentile(fr, q)) for q in (10, 50, 90)],
                 alpha_on_textured_models=int(sum(1 for r in textured if r['alpha_on_textured'])),
                 alpha_value_quartiles=[int(np.percentile(av, q)) for q in (10, 25, 50, 75, 90)],
                 transl_hot_any_share=float((hot > 0).mean()),
                 animated_texture_ids=sorted(int(k) for k, d in D.items() if d.get('speed')),
                 animated_in_use=sorted(int(t) for t in tex_models if D.get(str(t), {}).get('speed')))
    header = [
        f"Census: {stats['scanned']} models (cache ids {T['min_id']}+, ~2018-2025). Textured: {stats['textured_models']} models "
        f"({stats['textured_model_share'] * 100:.1f}%); translucent faces: {stats['translucent_models']} models ({stats['translucent_model_share'] * 100:.1f}%). "
        f"Textured share of a textured model's area p10/50/90: {' / '.join(f'{v * 100:.0f}%' for v in stats['textured_area_p10_50_90'])}; "
        f"edges of textured patches bordered by bare-HSL faces p50 {stats['framed_p10_50_90'][1] * 100:.0f}%.",
        f"Transparency bytes used (p10/25/50/75/90): {stats['alpha_value_quartiles']}; translucent models with a hot (L>=90) translucent face: "
        f"{stats['transl_hot_any_share'] * 100:.0f}%. Animated textures in use: {stats['animated_in_use']}.",
    ]
    ex = [dict(key=k, label=W.REG[k]['label'], note=n) for k, n in EXEMPLARS]
    W.jdump(W.DATA / 'texatlas.json', dict(stats=stats, top_textures=top, header=header, exemplars=ex))
    print(json.dumps(stats, indent=1)); print(top[:12])


def render():
    import w1_render as WR
    cams = json.loads((W.DATA / 'cams.json').read_text())
    for k, _ in EXEMPLARS:
        s = W.load(k); M = W.combined(s)
        dv, row = WR.defs_for(s)
        al = M['alpha']; L = M['colors'] & 127; tex = M['tex']
        cols = np.full(len(al), int(W.hsl_pack(0, 0, 40)))
        cols[(al >= 1) & (al <= 50)] = W.hsl_pack(32, 6, 60)
        cols[(al >= 51) & (al <= 150)] = W.hsl_pack(56, 7, 60)
        cols[(al >= 151) & (al <= 253)] = W.hsl_pack(42, 7, 50)
        cols[(al > 0) & (L >= 90)] = W.hsl_pack(10, 7, 90)
        cols = np.where(tex >= 0, M['colors'], cols)
        d = W.WORK / 'defs' / k / 'mat'; d.mkdir(parents=True, exist_ok=True)
        files = []; k0 = 0
        for i, (data, p) in enumerate(zip(s['datas'], s['parts'])):
            n = len(p['faces']); f = d / f'part-{i}.bin'
            f.write_bytes(R.patch(data, colors=[int(x) for x in cols[k0:k0 + n]])); k0 += n; files.append(f)
        extra = [l for l in Path(dv['lit']).read_text().splitlines() if l.startswith(('stand=', 'zbuffer='))]
        mdef = R.write_def(d / 'v.def', files, ambient=s['ambient'], contrast=s['contrast'], scale=tuple(s['scale']),
                           name=f'{k}-mat', extra=extra)
        c = cams[k]
        ims = R.render([dv['lit'], str(mdef)], yaw=c['yaw'], pitch=c['pitch'], zoom=c['zoom'], cell=(400, 400),
                       aim=c['aim'], rows=(c['row'],))
        ims[0][0].save(TA / f'{k}-lit.png'); ims[1][0].save(TA / f'{k}-mat.png')
        print('rendered', k)


if __name__ == '__main__':
    {'sample': sample, 'atlas': atlas, 'render': render}[sys.argv[1]]()
