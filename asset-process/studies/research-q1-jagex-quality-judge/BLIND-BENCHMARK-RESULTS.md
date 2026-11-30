# Track Q1 Blind Visual Calibration Results (A-035)

**Date:** 2026-11-30T01:17Z (clock)  
**Test:** 4 independent fresh-context blind judges (zero parent history, read ONLY `blind_pack/JUDGE-INSTRUCTIONS.md` and `candidate-01.png`..`candidate-16.png`, scored via `score_blind.py` against `SEALED_KEY.json`).

## Summary Table

| Blind Judge (Fresh Context) | All 16 `ρ` | Ours 14 `ρ` | Modern Fortis 12 `ρ` (Tier) | Modern Fortis 12 `ρ` (`min(G, P)`) | Exact Tiers | False `Strong` on `<=0` | `N7 > N9` Geo | `N7` Paint `<= 2` | A-035 Full-14 Bar (`>=0.80`) |
|---|---|---|---|---|---|---|---|---|---|
| `cleancheck / splotch / 60 mesh metrics` | — | `-0.05` (LOO) | ~0 | ~0 | — | FAIL | — | — | FAIL |
| `Astra` (`gpt-6.2-astra`, medium) | `-0.060` | `-0.141` | `+0.363` | `+0.454` | `3/16` | `0` | `True` | `True` | FAIL |
| `Opus-Fresh` (`claude-opus-5-5`, high) | `-0.067` | `-0.091` | `+0.245` | `+0.025` | `2/16` | `0` | `False` | `True` | FAIL |
| `Sonnet` (`claude-sonnet-5-5`, high) | `+0.410` | `+0.296` | `+0.673` | `+0.615` | `6/16` | `0` | `False` | `True` | FAIL |
| **`Neon-Fresh` (`gemini-4-neon`, high)** | **`+0.542`** | **`+0.478`** | **`+0.858`** | **`+0.887`** | **`6/16`** | **`0`** | **`True`** | **`True`** | **FAIL full-14; PASS modern-12 (`0.858 / 0.887`)** |

## Root-Cause Diagnosis

1. **Why Full-14 `ρ` Was Capped Below `0.80` For Every Model (Cross-Era Grading Drift):**
   - `Warden-General III` (graded `Strong` in Day-2 pre-Fortis sitting `30-a`) and `Warden-General IV` (`Close` in `30-e`) were rated **`Clearly below` (`G=2`)** by ALL THREE of `Sonnet`, `Opus-Fresh`, and `Neon-Fresh` (and `Clearly below`/`Usable` by `Astra`) when shown beside `Vorkath`, `Yama`, `Tekton`, and `Sol Heredit`.
   - Real `Branda` (a simpler mid-game Royal Titan) and `Branda rebuild` were likewise rated `Usable`/`Close` below the endgame raid anchors by all four models.
2. **Model Role Separation (Verified Empirically):**
   - **`Astra` (`ρ = -0.141`) and `Opus` (`ρ = -0.091`) are NOT reliable visual art judges.** Even blind, `Opus` rated `Valkyrion N9` as `Close` above `N7` and called real Jagex `Araxxor` `Usable` (`real_jagex: no`), explaining why Opus rejected `N7` in Sitting `m`. Keep `Opus` for research/math/engineering and `Astra` for implementation — **remove both from visual art gating.**
   - **Fresh-context `Gemini 4 Neon` (`Neon-Fresh`) is our ONLY visually calibrated judge (`ρ = +0.858` tier / `+0.887` `min(G, P)` on all 12 modern Fortis bosses, `0` false `Strong`, passed `N7 G > N9` and `N7 P <= 2`).**
3. **Why In-Thread Teacher Predictions Failed (`0/3` in Sitting `m`) While `Neon-Fresh` Succeeded (`ρ = +0.887`):**
   - **Context contamination / sunk-cost bias.** Reading build reports, effort logs, and `cleancheck 7/7` passes biased the in-thread Teacher upward. Stripping all context and judging unlabelled renders in a **fresh child thread** cured it immediately.
4. **Remaining Calibration Gap on `Neon-Fresh`:**
   - Zero-shot `Neon-Fresh` still over-rated `Ignithrax AI-N5v2` (`Strong 5/5` vs owner `Usable`) and `Kaelith v2` (`Strong 5/5` vs owner `Close`) because it saw only Real Jagex anchors and zero owner-graded `Usable`/`Close` anchors.
   - **Next Gate Design:** Every candidate must pass a **fresh-context `Neon-Fresh` blind judge** given: (a) the 4 Real Jagex anchors (`Vorkath`, `Yama`, `Tekton`, `Sol Heredit`), (b) explicit owner-graded calibration anchors (`Kragox [Strong]`, `Ignithrax/Charybdon [Usable]`, `Valkyrion N7 [Clearly below]`), (c) blind pairwise A/B against the prior baseline (`must clearly beat baseline on paint & hold/beat on geometry`), and (d) `jagex_crispness.py` cap-only checks (`offhue <= 0.056`, `speckle <= 0.025`, `PAINT_DEFICIT <= 1.5`).
