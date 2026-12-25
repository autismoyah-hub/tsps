"""python osrs.py run round.py [OUT.png] : the hall from the game's camera at eight turns, the boss and a player in it."""
import sys
from osrskit import scenery as S, stage
out = sys.argv[1] if len(sys.argv) > 1 else 'all-round.png'
R = S.Room('.'); s = R.scene(); N = ['from the south', 'south-west', 'west', 'north-west', 'north', 'north-east', 'east', 'south-east']
for i in range(8): R.aim(s, f'v{i}', (256 * i, 256), [1], 1)
r = S.run(s); I = [r[f'v{i}'][1] for i in range(8)]; stage.grid([I[0:2], I[2:4], I[4:6], I[6:8]], out, [f'{N[0]} | {N[1]}', f'{N[2]} | {N[3]}', f'{N[4]} | {N[5]}', f'{N[6]} | {N[7]}'], ['', ''], gap=3); print(out)
