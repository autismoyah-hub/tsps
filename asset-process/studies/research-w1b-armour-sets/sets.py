"""sets.py: the set roster for Part 2-4 (shared by armour_set_audit.py, soft_gear.py, female_icons.py).

Real sets: each set's own helm/body/legs; where the set has no gloves/boots/cape of its own, the pieces endgame players
wear with it (marked `paired`), so the outfit is complete. Ours: Meridian v5 (owner: fashionscape Yes).
"""
import os as _ap_os, sys as _ap_sys  # find asset_paths.py (see SETUP.md)
_ap_d = _ap_os.path.dirname(_ap_os.path.abspath(globals().get('__file__') or 'x'))
while not _ap_os.path.isfile(_ap_os.path.join(_ap_d, 'asset_paths.py')) and _ap_os.path.dirname(_ap_d) != _ap_d: _ap_d = _ap_os.path.dirname(_ap_d)
_ap_sys.path.append(_ap_d); import asset_paths as _AP  # noqa: E402
from pathlib import Path

TF = Path(_AP.fix("<ROOT>"))
B = TF / "builds"
MV = B / "player-set-v5-complete/completed"

SLOTS = ["head", "body", "legs", "hands", "feet", "cape"]

SETS = {  # key: label, style, {slot: item id}, paired slots
    "torva": ("Torva", "melee", dict(head=26382, body=26384, legs=26386, hands=22981, feet=13239, cape=21295), {"hands", "feet", "cape"}),
    "oathplate": ("Oathplate", "melee", dict(head=30750, body=30753, legs=30756, hands=22981, feet=31088, cape=21295), {"hands", "feet", "cape"}),
    "justiciar": ("Justiciar", "melee", dict(head=22326, body=22327, legs=22328, hands=22981, feet=13239, cape=21295), {"hands", "feet", "cape"}),
    "inquisitor": ("Inquisitor", "melee", dict(head=24419, body=24420, legs=24421, hands=22981, feet=13239, cape=21295), {"hands", "feet", "cape"}),
    "bloodmoon": ("Blood Moon", "melee", dict(head=29028, body=29022, legs=29025, hands=22981, feet=13239, cape=21295), {"hands", "feet", "cape"}),
    "masori": ("Masori (f)", "ranged", dict(head=27235, body=27238, legs=27241, hands=26235, feet=13237, cape=28951), {"hands", "feet", "cape"}),
    "crystal": ("Crystal", "ranged", dict(head=23971, body=23975, legs=23979, hands=26235, feet=13237, cape=22109), {"hands", "feet", "cape"}),
    "virtus": ("Virtus", "magic", dict(head=26241, body=26243, legs=26245, hands=19544, feet=13235, cape=21791), {"hands", "feet", "cape"}),
    "ancestral": ("Ancestral", "magic", dict(head=21018, body=21021, legs=21024, hands=19544, feet=13235, cape=21795), {"hands", "feet", "cape"}),
}

# ours: slot -> (male worn path, female worn path, slot spec for the lab)
MERIDIAN = {
    "head": (B / "meridian-helm-v5-astra/meridian-helm-v5-astra-labelled.bin", MV / "helm/female.bin", "head+hair+jaw"),
    "body": (B / "meridian-cuirass-v5/meridian-cuirass-v5-labelled.bin", MV / "cuirass/female.bin", "body+arms"),
    "legs": (B / "meridian-legs-v5/meridian-legs-v5-labelled.bin", MV / "legs/female.bin", "legs"),
    "hands": (B / "meridian-gauntlets-v5/meridian-gauntlets-v5-labelled.bin", MV / "gauntlets/female.bin", "hands"),
    "feet": (B / "meridian-boots-v5/meridian-boots-v5-labelled.bin", MV / "boots/female.bin", "feet"),
    "cape": (B / "meridian-cape/meridian-cape-labelled.bin", MV / "cape/female.bin", "cape"),
}
ALL = list(SETS) + ["meridian"]
LABEL = {**{k: v[0] for k, v in SETS.items()}, "meridian": "Meridian v5 (ours)"}


def piece(key, slot, gender=0):
    """lab entry piece for one slot of one set."""
    if key == "meridian":
        m, f, spec = MERIDIAN[slot]
        return f"model:{(f if gender else m).as_posix()}@{spec}"
    return f"item:{SETS[key][2][slot]}"


def outfit(key, gender=0, slots=SLOTS):
    return "+".join(piece(key, s, gender) for s in slots)


def mesh(key, slot, gender=0):
    """armlib measuring dict for one worn piece (y up)."""
    import sys
    sys.path[:0] = [str(B / "research-armour-craft"), str(TF / "tools")]
    import armlib as A
    if key == "meridian":
        return A.worn_ours(MERIDIAN[slot][1 if gender else 0])
    return A.worn_real(SETS[key][2][slot], gender)
