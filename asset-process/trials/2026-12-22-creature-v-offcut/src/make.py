import body, clips

K = {'common': .82, 'old': .92}                    # one skeleton, the old one a fifth larger


def run(form):
    s = body.build(form); k = K[form]
    s.P = [tuple(int(round(c * k)) for c in p) for p in s.P]; s._at = {}; [s._at.setdefault(p, i) for i, p in enumerate(s.P)]
    R = body.rig('offcut', k)
    R.fade('body', [s.glows['body']])
    if 'bulb' in s.glows: R.fade('bulb', [s.glows['bulb']])
    R.pins(s); m = s.finish(R.numbers()); m.save('model.bin')
    clips.make(R, s, {n: tuple(c * k for c in v) for n, v in body.FOOT.items()}, k)
    R.write('clips')
