"""Command line options, one way everywhere: --name value or --name=value, switches without a value, and a clear stop on a name nobody knows."""


def split(argv, values=(), switches=()):
    """-> (the plain arguments, {option: text or True})"""
    a, rest, opt = list(argv), [], {}
    while a:
        x = a.pop(0)
        if not x.startswith('--') or len(x) < 3: rest.append(x); continue
        k, eq, v = x[2:].partition('=')
        if k in switches: opt[k] = True
        elif k in values:
            if not eq:
                if not a: raise SystemExit(f'--{k} needs a value after it')
                v = a.pop(0)
            if k == 'zoom' and not (v.replace('.', '', 1).isdigit() and 1 <= float(v) <= 8): raise SystemExit('--zoom goes from 1 to 8 in every command: the client cannot draw a larger picture. To see one part near by: close')
            opt[k] = v
        else: raise SystemExit(f'no option --{k} here. There are: ' + ', '.join('--' + n for n in sorted([*values, *switches])))
    return rest, opt
