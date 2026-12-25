"""gear turns only offers xan 400-624 (a weapon seen from above); a worn piece lies at low xan. Same call with our range."""
import sys
from osrskit.gear import turns
for slot in ('body', 'legs'): turns(sys.argv[1], slot, f'{sys.argv[1]}/turns-{slot}.png', xan=(0, 80, 160), yan=(0, 256, 512, 768, 1024, 1280, 1536, 1792))
