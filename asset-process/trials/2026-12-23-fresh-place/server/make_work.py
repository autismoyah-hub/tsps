"""Fills in what `work begin` could not know: Osric's own words, the stages, the blow. python make_work.py EXPORT
Since 23 December 2026 the crack RUNS ON, as it is played (E:/osrs-gallery, `::arena`, Osric's yard): crown, waist, lip, and then into the bell. Whoever strikes the lowest place it has reached takes off everything above it in ONE blow:
strike now and be sure, or let it run and have more. One blow counts three bells, two count two, three count one. Before, one waited and clicked the only crack there was: nothing to decide."""
import json, sys
from pathlib import Path
to = Path(sys.argv[1]) / 'work.json'; w = json.loads(to.read_text(encoding='utf8')); AFTER = 20
w.update(where="A walled yard with a furnace", idea="A new bell is knocked out of its coat of clay. The longer you let the crack run, the more comes off at one blow; let it run too far and it goes into the bell.")
w['name'] = "Osric's bell yard"; w['thing'].update(name='Bell mould', verb='Work-at'); w['place'].update(arrive=[4, -3])
w['clips'] = dict(strike=dict(seq=898, cycles=118), ring=dict(seq=50210, cycles=132)); w['window'].update(items=dict(reward=50200), at=[-121, 0])          # to the left: in the middle it lay over the visitor, the mould and every blow
says = dict(
    start=[["neutral", "She has been cooling nine days, and she's ready to come out. Strike where the clay has cracked, never where it's sound."], ["neutral", "A crack runs down. Strike as low as it has run, and all above comes off with it. Let it run too far and it goes into the bell."]],
    flat=[["sad", "It went into the bell. Flat. Back in the pot she goes."]], earned=[["happy", "Now that is a bellfounder. Here, take the little one; I cast her from what was left over."]],
    true_1=[["happy", "One blow! I've known two men who could do that, and I taught both. Counts for three. {n} of {after}."]], true_2=[["happy", "Two blows. Clean as a thrush. {n} of {after}."]], true_3=[["neutral", "Three blows, and she's out. Next time let it run a little. {n} of {after}."]],
    true_1_had=[["happy", "One blow! You have my hand, and soon you will have my trade."]], true_2_had=[["happy", "Two blows. Clean as a thrush."]], true_3_had=[["neutral", "Three blows, and she's out. Let it run a little."]])          # _had: to whoever has earned the handbell already
w['person'].update(name='Bellfounder Osric', at=[3, 3], face=[3, 0], says=says)

B = ('crown', 'waist', 'lip'); LOOK = ('whole', 'crown', 'waist'); REST = ('waiting', 'crown_waiting', 'waist_waiting'); S = {}


def stage(k, r, b):
    """k bands are off, the crack has run down to band r (r == k: the clay is sound), b blows were struck. -> its name"""
    n = f'{B[k]}_{"sound" if r == k else "ran_" + B[r - 1]}_{b}'
    if n in S: return n
    s = S[n] = dict(look=LOOK[k], window=REST[k] if r == k else f'run_{k}_{r}', acts={}); sound = {'says': 'The clay is still sound.'}
    # ticks: until it cracks, until it runs on, and the last stretch before it is in the bell. That one is one to five: at two to five letting it run would be always right, at one to four hardly ever
    s['lasts'], s['then'] = [2, 5] if r == k else [4, 7] if k == 2 else [1, 5] if r == 3 else [2, 4], stage(k, r + 1, b) if r < 3 else 'flat'
    if r == k: s['wait'] = sound['says']
    s['acts']['listen'] = sound if r == k else {'says': 'Something has given at the crown.' if r == 1 else ('The crack has come to the waist and is running.', 'It has come to the lip. The next thing it finds is the bell.')[r - 2]}
    for j in range(k, 3):
        hit = j < r; s['acts'][f'strike_{B[j]}'] = 'wrong' if not hit else dict(clip='strike', ticks=3, at=1, graphic=f'burst_{B[j]}', goes=f'true_{b + 1}' if j == 2 else stage(j + 1, j + 1, b + 1))
        s['acts'][f'strike_{B[j]}:2'] = {'says': 'It has cracked here.' if hit else 'Sound.'}
    return n


first = stage(0, 0, 0); S[first]['held'] = True          # nothing cracks before somebody has begun
for b, c in ((1, 3), (2, 2), (3, 1)): S[f'true_{b}'] = dict(look='bare', window='true', counts=c, speaks=f'true_{b}', lasts=10, then=first)
S['flat'] = dict(look='cracked', window='cracked', speaks='flat', lasts=10, then=first)
w.update(begins=first, stages=S, acts=dict(wrong=dict(clip='strike', ticks=3, at=1, wrong=True, says='You strike sound clay. The bell feels it.')),
         chances=dict(n=3, goes='flat', part='sound.fill', places=[[0, 0], [-21, 0], [-42, 0], [-62, 0]]), reward=dict(after=AFTER, item=50200, name="Founder's handbell", speaks='earned', part='bells', text='{n} / {after}', verb='Ring', clip='ring'))
to.write_text(json.dumps(w, indent=1), encoding='utf8', newline='\n'); print(len(S), 'stages')
