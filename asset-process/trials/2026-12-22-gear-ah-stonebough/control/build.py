"""The control: real Masori, untouched, in a folder with our name and company, so the line-up puts it exactly where ours stood."""
from osrskit.gear import Donor
for sex in 'mf':
    for n, i in (('head', 27226), ('body', 27229), ('legs', 27232)): Donor(i, sex).save(f'{n}-{sex}.bin')
