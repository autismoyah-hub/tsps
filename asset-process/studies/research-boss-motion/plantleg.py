"""plantleg.py - leg turns that keep a foot planted while the body root moves (the real bosses' recipe, MOTION.md 3.3).
UNTESTED on an owner-judged build: a calculator for skelanim.py keys, checked here only against its own forward
kinematics and the client's integer turn.

usage: plantleg.py HIP KNEE ANKLE DOWN FORWARD [--units]
   HIP, KNEE, ANKLE   rest pivots of one leg as y,z in MODEL space (y DOWN, -z = the creature's front), e.g. -160,4
   DOWN               how far the root move lowers the body (units; skelanim root.move y = +DOWN)
   FORWARD            how far the root move carries the body toward the front (units; root.move z = -FORWARD)
prints the three turn values (x axis, stored units, 1 = 1.40625 deg) for thigh.turn, shin.turn, ankle.turn and the
foot error after the client's integer turn. Planar (x-axis turns only): for a leg that also needs y/z turns, solve
in the leg's own plane and expect the order of the skeleton to matter (SKELETONS.md section 3).
In a child-first skeleton the three values are each joint's LOCAL turn; in the plane, parent-first gives the same
numbers (turns about one axis add up).

import:  from plantleg import leg_turns;  leg_turns((y,z) hip, (y,z) knee, (y,z) ankle, down, forward) -> dict
"""
import sys, math

UNIT = 2 * math.pi / 256


def _ang(v): return math.atan2(v[1], v[0])            # angle in the (y, z) plane, the client's x-turn sense
def _rot(v, a): c, s = math.cos(a), math.sin(a); return (c * v[0] - s * v[1], s * v[0] + c * v[1])
def _sub(a, b): return (a[0] - b[0], a[1] - b[1])
def _add(a, b): return (a[0] + b[0], a[1] + b[1])
def _len(v): return math.hypot(*v)


def leg_turns(hip, knee, ankle, down, forward):
    move = (down, -forward)                                        # y down, front = -z
    hip2 = _add(hip, move)
    Lt, Ls = _len(_sub(knee, hip)), _len(_sub(ankle, knee))
    T = _sub(ankle, hip2); D = _len(T)
    if D > Lt + Ls - 1e-6: raise ValueError(f'the foot cannot stay: hip-to-ankle {D:.1f} > leg {Lt + Ls:.1f}; lower less or step')
    if D < abs(Lt - Ls) + 1e-6: raise ValueError('too deep a crouch for this leg')
    a_hip = math.acos((Lt * Lt + D * D - Ls * Ls) / (2 * Lt * D))
    rest_knee_side = (knee[0] - hip[0]) * (ankle[1] - hip[1]) - (knee[1] - hip[1]) * (ankle[0] - hip[0])
    sign = 1 if rest_knee_side >= 0 else -1                         # bend the knee the way it already bends
    if abs(rest_knee_side) < 1e-6: sign = 1 if knee[1] <= hip[1] else -1
    thigh_new = _rot(T, -sign * a_hip)
    thigh_new = (thigh_new[0] / D * Lt, thigh_new[1] / D * Lt)
    knee_new = _add(hip2, thigh_new)
    shin_new = _sub(ankle, knee_new)
    t_thigh = _ang(thigh_new) - _ang(_sub(knee, hip))
    t_shin = (_ang(shin_new) - _ang(_sub(ankle, knee))) - t_thigh
    t_ankle = -(t_thigh + t_shin)                                  # the sole keeps its rest angle
    wrap = lambda a: (a + math.pi) % (2 * math.pi) - math.pi
    units = [round(wrap(a) / UNIT) for a in (t_thigh, t_shin, t_ankle)]
    # check with the client's integer turn (deform.rs: sin/cos * 65536, >> 16) after rounding to stored units
    def iturn(v, u):
        a = (u & 255) * 8 * 0.0030679615; s, c = int(math.sin(a) * 65536), int(math.cos(a) * 65536)
        y, z = int(v[0]), int(v[1]); return ((c * y - s * z) >> 16, (s * y + c * z) >> 16)
    knee_r = _sub(knee, hip); ank_from_knee = _sub(ankle, knee)
    a1 = iturn(ank_from_knee, units[1])                          # child first: shin about its rest knee
    k2 = iturn(_add(knee_r, a1), units[0])                       # then the thigh carries it about the hip
    foot = _add(_add(hip, k2), move)
    err = _len(_sub(foot, ankle))
    return dict(thigh=units[0], shin=units[1], ankle=units[2], degrees=[round(math.degrees(wrap(a)), 1) for a in (t_thigh, t_shin, t_ankle)],
                foot_error_units=round(err, 2), reach=round(D / (Lt + Ls), 3))


def _selftest():
    # a straight-ish leg, 370-unit boss (Branda's pivots scaled: hip 40% H, knee 22%, ankle 8%)
    H = 370; hip, knee, ankle = (-0.40 * H, 0.0), (-0.22 * H, -6.0), (-0.08 * H, 0.0)
    worst = 0
    for down in (0, 10, 20, 30, 40):
        for fwd in (-20, 0, 20, 30):
            try: r = leg_turns(hip, knee, ankle, down, fwd)
            except ValueError: continue
            worst = max(worst, r['foot_error_units'])
    print(f'self-test: worst foot error after integer turns {worst:.2f} units over 20 crouch / lunge cases (one stored unit on a 145-unit leg moves the foot about 3.5 units)')
    assert worst < 4.0, 'more than the rounding of one stored unit on this leg (about 3.4 units)'
    return worst


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == '--test': _selftest(); sys.exit(0)
    p = lambda s: tuple(float(x) for x in s.split(','))
    r = leg_turns(p(a[0]), p(a[1]), p(a[2]), float(a[3]), float(a[4]))
    print(f"thigh.turn [{r['thigh']}, 0, 0]   shin.turn [{r['shin']}, 0, 0]   ankle.turn [{r['ankle']}, 0, 0]   "
          f"(degrees {r['degrees']}; foot error {r['foot_error_units']} units; hip-to-ankle {100 * r['reach']:.0f}% of the leg)")
