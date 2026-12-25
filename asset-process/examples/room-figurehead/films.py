"""The film of the room in the game, one loop of the cradle. run: osrs.py run films.py"""
from osrskit import stage
from osrskit.scenery import Room, run

R = Room('.'); s = R.scene()
R.aim(s, 'near', (0, 240), range(0, 200, 4), 1, dist=850, at=(4, 4.2))
R.aim(s, 'all', 'behind', range(0, 200, 4), 1)
r = run(s)
stage.film(list(r['near'].values()), 'film-room-near.webp', 4)
stage.film(list(r['all'].values()), 'film-room-play.webp', 4)
