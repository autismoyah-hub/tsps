"""w2_specs_chat.py: Part 4 (D8.1 player special attacks, D8.3 talking dialogue chatheads).

specs   For each special: the player sequence (frames, cycles per frame, total), the server's graphic ids (TSPS
        plugins, several confirmed from RSProx captures by the TSPS weapon-animation audit) and the cache spotanim
        definitions (model, sequence, scale) with their own cycle counts.  Body motion from asset_anim track= at
        EVERY frame: right hand (27), left hand (28) and the weapon (50, or 161 for the off-hand claw):
        per-frame speed (units per cycle), the peak and its cycle, holds (speed < 1 u/cycle), the return distance of
        the last frame from the weapon's stand pose.  Keyframe strips at 8 evenly spaced cycles.
chat    Talking sequences 588-617 (CHATNEU/SHIFTY/SCARED/DRUNK/LAUGH/SAD/ANG): frames, cycles, loop start.
        Chathead models (NPC `heads`, item `head_models`): vertex-label histograms against chathead skeleton 82's
        transform groups; size against the body's own head; talking motion by render difference per head band
        (brow / eyes / mouth-jaw thirds) over the first 12 frames.

usage: P w2_specs_chat.py specs | chat
Every rule drawn from this is UNTESTED.
"""
import re, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w2lib as L  # noqa: E402
sys.path.insert(0, str(L.B / 'research-effects'))
import fxlib  # noqa: E402  read-only

OUT = L.IMG / 'specs'; OUT.mkdir(parents=True, exist_ok=True)
SPECS = [  # key, item, label, player seq, caster spotanim(s), target spotanim, note
    ('voidwaker', 27690, 'Voidwaker - Disrupt', 11275, [2834], 2363, 'seq confirmed by RSProx (TSPS audit)'),
    ('dclaws', 13652, 'Dragon claws - Slice and Dice', 7514, [1171], None, ''),
    ('bclaws', 29577, 'Burning claws - Incinerate', 11140, [2814], None, ''),
    ('scythe', 22325, 'Scythe of vitur - 3-hit swing (no special)', 8056, [], None,
     'no spec; swing graphics 478/506/1231 are named DRAGON_HALBERD_SPECIAL_*_RED - pairing with the scythe inferred, unverified'),
    ('ags', 11802, 'Armadyl godsword - The Judgement', 7644, [1211], None, ''),
    ('eldermaul', 21003, 'Elder maul - Pulverize', 11124, [2804], 2805, ''),
    ('soulreaper', 28338, 'Soulreaper axe - Behead', 10173, [2430], None, ''),
    ('zcb', 26374, 'Zaryte crossbow - Evoke (projectile 1995)', 9166, [], None,
     'projectile 1995: start delay 41, speed 75, heights 44 -> 36.5 (TSPS plugin from RSProx 227/01752)'),
]
TRACK = [27, 28, 50, 161]


def spot_def(i):
    d = fxlib.decode_spot(fxlib.spots()[i])
    si = L.seqinfo(d['sequence'])[0] if d['sequence'] >= 0 else None
    m = L.OC.decode_model(L.OC.unpack(L.OC.group(7, d['model']))) if d['model'] else None
    return dict(id=i, name=L.spot_name(i), model=d['model'], sequence=d['sequence'],
                sequence_name=L.seq_name(d['sequence']) if d['sequence'] >= 0 else None,
                sequence_cycles=si['total'] if si else None, scale=d['scale'], ambient=d['ambient'], contrast=d['contrast'],
                model_faces=len(m['faces']) if m else None,
                model_alpha_share=float(np.mean(np.array(m['alpha']) > 0)) if m and m['alpha'] else 0.0)


def track_all(entry, seq, frames):
    so = L.anim_track(entry, seq, frames, TRACK)
    out = {}
    for m in re.finditer(r'track entry 0 frame (\d+) label (\d+) n \d+ x (-?[\d.]+) h (-?[\d.]+) z (-?[\d.]+)', so):
        out.setdefault(int(m.group(1)), {})[int(m.group(2))] = np.array([float(m.group(3)), float(m.group(4)), float(m.group(5))])
    return out


def specs():
    res = {}
    for key, iid, lab, seq, casters, target, note in SPECS:
        si = L.seqinfo(seq)[0]
        frames = list(range(si['frames']))
        starts = L.frame_start_cycles(si)
        ent = f'item:{iid}'
        tr = track_all(ent, seq, frames)
        import wlib as WL
        stand = WL.anims(iid)['stand']
        trs = track_all(ent, stand, [0])
        lab_w = 50 if any(50 in tr.get(f, {}) for f in frames) else 27
        speeds = []
        for f in frames[1:]:
            a, b = tr.get(f - 1, {}), tr.get(f, {})
            dt = max(si['lengths'][f - 1], 1)
            v = {l: float(np.linalg.norm(b[l] - a[l]) / dt) for l in (27, 28, lab_w) if l in a and l in b}
            speeds.append(dict(frame=f, cycle=starts[f], **{f'v{l}': round(x, 2) for l, x in v.items()}))
        vw = [s.get(f'v{lab_w}', 0) for s in speeds]
        pk = int(np.argmax(vw)) if vw else 0
        holds = [s['cycle'] for s in speeds if max(s.get('v27', 0), s.get('v28', 0), s.get(f'v{lab_w}', 0)) < 1.0]
        last = tr.get(frames[-1], {}); st = trs.get(0, {})
        ret = {l: float(np.linalg.norm(last[l] - st[l])) for l in (27, 28, lab_w) if l in last and l in st}
        rec = dict(label=lab, item=iid, seq=seq, seq_name=L.seq_name(seq), frames=si['frames'], lengths=si['lengths'],
                   total_cycles=si['total'], priority=si['priority'], stand=stand, stand_name=L.seq_name(stand),
                   tracked_weapon_label=lab_w, speeds=speeds,
                   peak=dict(cycle=speeds[pk]['cycle'] if speeds else None, frame=speeds[pk]['frame'] if speeds else None,
                             weapon_speed=vw[pk] if vw else None),
                   peak_share_of_total=(speeds[pk]['cycle'] / si['total']) if speeds else None,
                   hold_cycles=holds, return_distance_to_stand=ret,
                   casters=[spot_def(c) for c in casters], target=spot_def(target) if target else None, note=note)
        res[key] = rec
        # keyframes: 8 cycles evenly over the sequence
        cyc = [int(round(x)) for x in np.linspace(0, si['total'] - 1, 8)]
        fr = [L.frame_at_cycle(si, c) for c in cyc]
        ims = L.pose_draw([ent], seq=seq, frames=fr, yaw=1792, pitch=150, zoom=640, cell=(200, 260))[0]
        S = Image.new('RGB', (200 * 8, 260), L.BG)
        for i, im in enumerate(ims):
            S.paste(im, (i * 200, 0))
        S.save(OUT / f'{key}_strip.png')
        rec['strip_cycles'] = cyc
        for sp in rec['casters'] + ([rec['target']] if rec['target'] else []):
            if not sp['model'] or sp['sequence'] < 0:
                continue
            d = L.write_def(L.WORK / 'defs' / f"spot{sp['id']}.def", [f"cache:{sp['model']}"],
                            ambient=sp['ambient'], contrast=sp['contrast'],
                            scale=tuple(sp['scale']) if tuple(sp['scale']) != (128, 128) else None, name=f"spot{sp['id']}")
            ssi = L.seqinfo(sp['sequence'])[0]
            n = ssi['frames'] if not ssi['skeletal'] else ssi['total']
            rows = tuple(f"seq:{sp['sequence']}:{f}" for f in sorted(set(int(round(x)) for x in np.linspace(0, max(n - 1, 0), 6))))
            try:
                im = L.npc_draw([d], rows=rows, yaw=1792, pitch=150, zoom=640, cell=(200, 200), aim=None)[0]
                S = Image.new('RGB', (200 * len(im), 200), L.BG)
                for i, x in enumerate(im):
                    S.paste(x, (i * 200, 0))
                S.save(OUT / f"spot{sp['id']}_strip.png")
            except RuntimeError as e:
                sp['render_error'] = str(e)[:200]
        print(f"{key:10s} seq {seq} {si['frames']}f {si['total']}c peak c{rec['peak']['cycle']} v{rec['peak']['weapon_speed']:.1f} "
              f"holds {len(holds)} return {({k: round(v, 1) for k, v in ret.items()})} spots "
              f"{[(s['id'], s['model'], s['sequence'], s['sequence_cycles']) for s in rec['casters']]}", flush=True)
    L.jdump(L.DATA / 'specs.json', res)


CHAT_SEQS = list(range(554, 566)) + list(range(567, 579)) + list(range(584, 604)) + list(range(605, 609)) + \
    list(range(610, 618))
CHAT_SUBJECTS = [  # key, label, head model ids, body npc (for size), note
    ('ennius', 'Ennius Tullus (NPC)', None, 'Ennius Tullus'), ('kasonde', 'Kasonde (NPC)', None, 'Kasonde'),
    ('furia', 'Furia Tullus (NPC)', None, 'Furia Tullus'),
    ('torva', 'Torva full helm (item head model)', 26382, None), ('justiciar', 'Justiciar faceguard', 22326, None),
    ('masori', 'Masori mask (f)', 27235, None),
]


def chat():
    seqs = [s for s in L.seqinfo(*CHAT_SEQS) if s]
    table = [dict(id=s['id'], name=s['name'], frames=s['frames'], total=s['total'], loop=s['loop'],
                  cycles_per_frame=sorted(set(s['lengths']))) for s in seqs]
    r = subprocess.run([str(L.POSE_EXE), L.CACHE, 'info', 'skeleton:82'], capture_output=True, text=True)
    groups = [dict(group=int(m.group(1)), type=int(m.group(2)), labels=[int(x) for x in m.group(3).split(',') if x.strip()])
              for m in re.finditer(r'group (\d+): type (\d+) labels \[([^\]]*)\]', r.stdout)]
    moved = sorted({l for g in groups if g['type'] in (1, 2, 3) for l in g['labels']})
    subj = {}
    for key, lab, ref, npcname in CHAT_SUBJECTS:
        if isinstance(ref, int):
            d = L.items()[ref]; heads = [x for x in d['head_models'][0] if x != -1]; body = None
        else:
            i = min(k for k, v in L.npcs().items() if v['name'] == npcname and v['heads'])
            heads = L.npcs()[i]['heads']; body = L.npcs()[i]['models']
        ms = [L.OC.decode_model(L.OC.unpack(L.OC.group(7, m))) for m in heads]
        M = L.R.combined(ms)
        V = np.array(M['V'], float)
        vs = np.concatenate([np.array(m['vertex_skins'] or [0] * len(m['vertices'])) for m in ms])
        hist = {int(k): int(v) for k, v in zip(*np.unique(vs, return_counts=True))}
        rec = dict(label=lab, head_models=heads, faces=int(len(M['F'])), vertex_labels=hist,
                   labels_moved_by_82=[l for l in hist if l in moved], labels_static=[l for l in hist if l not in moved],
                   bbox=[V.min(0).tolist(), V.max(0).tolist()], height=float(np.ptp(V[:, 1])))
        if body:
            Mb = L.R.combined([L.OC.decode_model(L.OC.unpack(L.OC.group(7, m))) for m in body])
            Vb = np.array(Mb['V'], float)
            top = -Vb[:, 1].min(); Hb = np.ptp(Vb[:, 1])
            hz = Vb[-Vb[:, 1] >= top - 0.16 * Hb]
            rec['body_head_zone_width'] = float(np.ptp(hz[:, 0])); rec['chathead_width'] = float(np.ptp(V[:, 0]))
            rec['chathead_over_body_head_width'] = rec['chathead_width'] / max(rec['body_head_zone_width'], 1e-6)
        # talking: CHATNEU1 588 first 12 frames, render difference by band
        hd = L.write_def(L.WORK / 'defs' / f'chat-{key}.def', [f'cache:{m}' for m in heads], name=key)
        rows = tuple(['bind'] + [f'seq:588:{f}' for f in range(12)] + [f'seq:614:{f}' for f in range(0, 12, 2)])
        ims = L.npc_draw([hd], rows=rows, yaw=0, pitch=0, zoom=560, cell=(200, 200), aim=None)[0]
        base = np.asarray(ims[1]).astype(int)
        m0 = L.mask_of(ims[1]); b = L.bbox(ims[1])
        H = b[3] - b[1]
        bands = dict(top=(b[1], b[1] + H // 3), mid=(b[1] + H // 3, b[1] + 2 * H // 3), low=(b[1] + 2 * H // 3, b[3]))
        mv = {k: 0 for k in bands}
        for im in ims[2:13]:
            dif = (np.abs(np.asarray(im).astype(int) - base).sum(2) > 30) & (m0 | L.mask_of(im))
            for k, (y0, y1) in bands.items():
                mv[k] = max(mv[k], int(dif[y0:y1].sum()))
        tot = sum(mv.values()) or 1
        rec['talk_588_changed_px_max_by_band'] = mv
        rec['talk_588_low_band_share'] = mv['low'] / tot
        S = Image.new('RGB', (200 * 8, 200), L.BG)
        for i, j in enumerate([0, 1, 3, 5, 7, 9, 13, 15]):
            S.paste(ims[j], (i * 200, 0))
        S.save(OUT / f'chat_{key}.png')
        subj[key] = rec
        print(key, 'faces', rec['faces'], 'labels', hist, 'moved', rec['labels_moved_by_82'], 'talk bands', mv,
              'chat/body head w', round(rec.get('chathead_over_body_head_width', 0), 2), flush=True)
    L.jdump(L.DATA / 'chatheads.json', dict(sequences=table, skeleton82_groups=groups, labels_moved=moved, subjects=subj))


if __name__ == '__main__':
    globals()[sys.argv[1]]()
