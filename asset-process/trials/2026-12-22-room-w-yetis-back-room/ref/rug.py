from osrskit.scenery import standing_at, locations, game
import json
c = game().c
for gid in c.reference(5)['groups']:
    try: b = c.files(5, gid)[1]; H = [h for h in locations(gid >> 8, gid & 255, b) if h[0] in (937, 938, 939) and h[3] == 0]
    except (KeyError, IndexError): continue
    if len(H) >= 6:
        x0 = min(h[1] for h in H[:6]); y0 = min(h[2] for h in H[:6])
        print([(h[0], h[1]-x0, h[2]-y0, h[4], h[5]) for h in H[:12]]); break
