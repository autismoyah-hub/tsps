"""checks.py: the research checkers on OUR packed proof NPC, every write redirected into this folder (rmlib).
usage (<PYTHON> -I -B):
  checks.py wd       research-boss-motion-v2 walkdeathcheck (walk / death / idle / attack-tip gates)  -> data/check-wd.txt/.json
  checks.py motion   research-boss-motion motioncheck (bands of 9 real bosses)                           -> data/check-motion.txt/.json
  checks.py m8       the M8 anti-pattern gate (MOTION-RULES.md M8, thresholds as Kaelith v2's gate.py) -> data/check-m8.json
  checks.py study    study_humanoid.py on our NPC (key rigmotion)                                       -> data/humanoid-rigmotion.json
  checks.py all
Our NPC: pack.json (16440) in work/fig/cache-packed. Bone regions for the weighted rig (bone index of the exported base,
work/fig/bones.json): props = weapon, shield; head = head, neck; arms = clavicles..hands; legs = thighs..toes;
cloth = cape and tabard; the rest torso.
"""
import sys, json, io, contextlib, pathlib
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import rmlib as RL
W, M = RL.W, RL.M
PACKED = HERE / 'work' / 'fig' / 'cache-packed'
MAN = json.loads((HERE / 'pack.json').read_text())
NPC = MAN['npc']; SEQ = dict(stand=21240, walk=21241, melee=21242, special=21243, death=21244)
KEY = 'rigmotion'
STEPPING = {'special'}          # attacks authored with humanoid_attack(steps=...): a foot moves on purpose


def regions():
    names = json.loads((HERE / 'work' / 'fig' / 'bones.json').read_text())['names']; ix = {n: i for i, n in enumerate(names)}
    def r(*ns): return ','.join(str(ix[n]) for n in ns)
    return [['props', r('weapon', 'shield')], ['head', r('head', 'neck')],
            ['arms', r('clav_L', 'upperarm_L', 'forearm_L', 'hand_L', 'clav_R', 'upperarm_R', 'forearm_R', 'hand_R')],
            ['legs', r('thigh_L', 'shin_L', 'foot_L', 'toe_L', 'thigh_R', 'shin_R', 'foot_R', 'toe_R')],
            ['cloth', r('cape1', 'cape2', 'cape3', 'tabard1', 'tabard2')]]


def register():
    if KEY not in M.SUBJECTS:
        RL.register_packed(KEY, PACKED, NPC, [(r, s) for r, s in SEQ.items()], 'Rig-motion proof (ours)', regions())
    return M.SUBJECTS[KEY]


def tee(fn, out_txt):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): ret = fn()
    txt = buf.getvalue(); print(txt); (RL.DATA / out_txt).write_text(txt, encoding='utf-8'); return ret


def wd():
    register()
    import wd_measure as D, walkdeathcheck as Q
    def run():
        res = D.measure(KEY); lines, fails = Q.check(res); print(Q.report(res, lines, fails))
        RL.jdump(RL.DATA / 'check-wd.json', dict(fails=fails, lines=lines)); return fails
    return tee(run, 'check-wd.txt')


def motion():
    import motioncheck as MC
    argv = sys.argv
    sys.argv = ['motioncheck', '--npc', str(NPC), '--cache', str(PACKED), '--json', str(RL.DATA / 'check-motion.json')] + \
               [x for r, s in SEQ.items() for x in ('--seq', f'{r}={s}')]
    try: tee(MC.main, 'check-motion.txt')
    finally: sys.argv = argv


def m8():
    """M8 gate lines (MOTION-RULES.md M8; the explicit thresholds Kaelith v2's gate.py used) on check-motion.json.
    'steps' (joint step per frame) is a CLASSIC measure and is n/a on a weighted rig."""
    register()
    q = json.loads((RL.DATA / 'check-motion.json').read_text()); by = {s['role']: s for s in q['seqs']}
    names = json.loads((HERE / 'work' / 'fig' / 'bones.json').read_text())['names']
    out = {}; flags = []
    import bm_measure as ME
    P0, _ = ME.stand_ref(KEY); reg, _ = M.regions_of(KEY)
    body = W.body_mask(KEY)[0]
    def extremes(role):
        tr = M.track(KEY, SEQ[role]); pc = M.per_cycle(tr); disp = np.linalg.norm(tr['poses'][pc] - P0, axis=-1)
        return {r: int(disp[:, body & (reg == r)].mean(1).argmax()) for r in ('torso', 'arms', 'legs', 'head', 'props', 'cloth') if (body & (reg == r)).sum()}
    for role in ('melee', 'special'):
        s = by[role]; v = lambda n: s['check'][n]['value'] if n in s['check'] else None
        ex = extremes(role)
        g = dict(speed=v('v_peak') >= 1.6, pose=v('disp_max') >= 17, reach=v('disp_tip_max') >= 35, profile=v('break512') >= .46,
                 change80=v('lag4') >= .09, steps=None if v('step_med') is None else (v('step_med') >= 2 and v('step_p90') >= 5),
                 active=v('active') >= .90,
                 # M8 'sliding feet': foot drift over 3 % H "in stand or a NON-STEPPING attack" (Kaelith v2's gate: <= 2 on every attack;
                 # its attacks were planted). Our special steps on purpose (step_to): n/a there, its drift reported in values.
                 planted=(None if role in STEPPING else s['feet']['worst_drift_pct'] <= 2) if s.get('feet', {}).get('n_parts') else None,
                 stagger=len(set(ex.values())) > 1, hit=not (s['constant_holds'] and v('snap') < 3 and v('strike') > 20))
        if role == 'melee': g['creeping_tell'] = s['beats']['hold_pct'] <= 35
        out[role] = dict(gate=g, values=dict(v_peak=v('v_peak'), disp_max=v('disp_max'), disp_tip_max=v('disp_tip_max'), break512=v('break512'), lag4=v('lag4'),
                                             active=v('active'), snap=v('snap'), strike=v('strike'), hold_pct=s['beats']['hold_pct'], feet=s.get('feet'), extremes=ex))
    s = by['stand']; v = lambda n: s['check'][n]['value'] if n in s['check'] else None
    out['idle'] = dict(gate=dict(planted=s['feet']['worst_drift_pct'] <= 2, snap=s['snap'] <= 4.3, max_step=None,
                                 alive=s['active_share_1pct'] >= .4 and s['sil']['1x_192']['lag4_change'] >= .03),
                       values=dict(snap=s['snap'], active=s['active_share_1pct'], lag4=s['sil']['1x_192']['lag4_change'], feet=s['feet']))
    # separation of the two attacks' apex outlines (M8 'indistinct attacks': 1 - IoU under 0.3 flags; Kaelith v2's gate asked 0.55)
    sep = {}
    for yaw in (192, 512):
        poses = []
        for role in ('melee', 'special'):
            tr = M.track(KEY, SEQ[role]); pc = M.per_cycle(tr); t = by[role]['sil'][f'1x_{yaw}']['break_cycle']; poses.append(tr['poses'][pc[t]])
        mk, _ = M.masks(KEY, tr, yaw, poses=np.asarray(poses)); sep[yaw] = 1 - M.iou(*mk)
    out['separation'] = dict(gate={str(k): v >= 0.3 for k, v in sep.items()}, values=sep, also_ge_055={str(k): v >= 0.55 for k, v in sep.items()})
    for k, d in out.items():
        for n, ok in d['gate'].items():
            if ok is False: flags.append(f'{k}:{n}')
    out['flags'] = flags; out['n_flags'] = len(flags)
    RL.jdump(RL.DATA / 'check-m8.json', out)
    print(json.dumps({k: d['gate'] for k, d in out.items() if isinstance(d, dict) and 'gate' in d}, indent=1))
    print(f"M8: {len(flags)} flag(s): {flags}   (steps / idle max_step: n/a on a weighted rig; separation values {sep})")
    return flags


def study():
    register()
    import study_humanoid as S
    r = S.study(KEY); print(S.table(S.SUBJ + [KEY]))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('wd', 'all'): wd()
    if what in ('motion', 'all'): motion()
    if what in ('m8', 'all'): m8()
    if what in ('study', 'all'): study()
