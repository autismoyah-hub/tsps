# Blind calibration pack: instructions for judges (Track Q1, A-035)

You are scoring 16 bosses, `candidate-01.png` to `candidate-16.png`. Some are ours and some are real Jagex bosses. The owner has graded every one of ours. Your score is compared with the owner's grades only after you have saved it.

## Rules

1. **Do not open `SEALED_KEY.json`** and do not read `../data/`, `../REPORT.md`, `../JAGEX-QUALITY-RUBRIC.md` or the boards before your sheet is saved. Those files name the candidates.
2. Judge only the pictures. Each card shows the candidate in three ways:
   - 550 px hero three-quarter view;
   - 600 px head and chest close-up;
   - 1× in Fortis next to a player.
   Below the candidate is a strip of four real Jagex bosses: Vorkath, Yama, Tekton and Sol Heredit, each shown as a hero view and a close-up.
3. Judge each candidate against the anchors, not against the other candidates.
4. Score two things separately:
   - **Geometry:** silhouette, anatomy, sculpted form.
   - **Paint:** how crisp and clean the colour borders are, how coherent the shading is, and whether the palette holds together.

   Strong sculpting with bad paint is possible, and so is clean paint on a blocky shape.
5. Write your sheet as JSON and save it **before** you open the key. Use a new file for each judge.

## Sheet format

```json
{
  "judge": "Astra",
  "written_at": "2026-11-30T00:00:00Z",
  "candidate-01": {
    "tier": "Strong | Close | Usable | Clearly below | Rework",
    "geometry": 3,
    "paint": 2,
    "real_jagex": "yes | no | unsure",
    "why": [quoted words withheld]
  },
  "...": [quoted words withheld]
}
```

- `geometry` and `paint` run from 1 to 5. A 5 matches the anchors.
- For a candidate you believe is real Jagex, use the tier `Strong` (it scores as 3).

## Scoring

Run `{PYTHON} -I -B ../score_blind.py SHEET.json`.

The A-035 bar for trusting a critic has three parts:
- Spearman rho of at least 0.80 on our 14;
- zero `Strong` calls on any `Clearly below` or `Rework` boss;
- on the two Valkyrion builds, geometry for one is ranked above the other's in the way the owner ranked it, and the paint of the build with the better geometry scores 2 or less.

Passing the bar means the critic agreed with the owner on this pack. It does not make any asset good. The owner's judgment of the render is the only acceptance.
