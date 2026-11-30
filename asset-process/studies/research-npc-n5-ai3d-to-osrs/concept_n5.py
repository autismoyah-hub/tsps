"""concept_n5.py: concept_check (W1-C, UNTESTED) of every N5 capture against the owner-approved concept, using the
keyed native Fortis frames (arena background replaced by key green) and similarity registration -- the procedure the
Ignithrax stage 3 v3 board used.  Pure-Blender and AI builds are measured by the same code on the same cameras, so the
comparison between them is fair even where the absolute numbers differ from earlier boards (which used other cameras).
usage: python -I -B concept_n5.py   -> data/concept/*.json|png|md and data/concept-summary.json"""
import sys, json
from pathlib import Path
import cv2
HERE = Path(__file__).resolve().parent; B = HERE.parent
sys.path.insert(0, str(B / 'research-w1c-concept-sculpt'))
import concept_check as CK   # noqa: E402
FR = HERE / 'frames'; OUTD = HERE / 'data/concept'; OUTD.mkdir(parents=True, exist_ok=True)
CONCEPT = {'valkyrion': {'front': B / 'w3-boss-valkyrion-v2/pitch-front.png', 'rear': B / 'w3-boss-valkyrion-v2/pitch-rear.png'},
           'ignithrax': {'front': B / 'w3-boss-ignithrax/pitch-front.png', 'side': B / 'w3-boss-ignithrax/pitch-side.png'},
           'charybdon': {'front': B / 'w3-boss-charybdon-v3/pitch-front.png', 'rear': B / 'w3-boss-charybdon-v3/pitch-rear.png'}}
KEYS = {'valkyrion': ['valk-PB', 'valk-M1', 'valk-M2', 'valk-M3Q', 'valk-M3R', 'valk-M4'],
        'ignithrax': ['ign-PB', 'ign-M1', 'ign-M2', 'ign-M3Q', 'ign-M3R', 'ign-M4'],
        'charybdon': ['cha-PB', 'cha-M4']}
if __name__ == '__main__':
    cv2.setNumThreads(1)
    summary = {}
    for boss, views in CONCEPT.items():
        for key in KEYS[boss]:
            for view, concept in views.items():
                frame = FR / f'{boss}--{key}-{view}-key.png'
                if not frame.exists():
                    continue
                cv2.setRNGSeed(901)
                out = OUTD / f'{boss}--{key}-{view}'
                r = CK.run(concept, frame, out, name=f'{key} / {view}')
                j = json.loads(out.with_suffix('.json').read_text(), parse_constant=lambda v: None)
                summary[f'{key}-{view}'] = dict(iou=j['silhouette']['iou'], emd=j['palette']['emd'],
                                                off_concept=j['palette'].get('off_concept'), dropped=j['palette'].get('dropped'))
                print(key, view, summary[f'{key}-{view}'], flush=True)
    (HERE / 'data/concept-summary.json').write_text(json.dumps(summary, indent=1))
