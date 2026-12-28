# FIRST20 — STATUS (2026-12-28, submit-ready except video upload + Devpost submit)

## Verified results (re-run from raw GRID feeds 2026-12-28, 240 series)
- Independent re-run reproduced every point estimate from the previous
  run exactly; bootstrap CI endpoints jittered ±0.2 pp because parallel
  parsing returned series out of order. Fixed: rounds are sorted before
  evaluation and bootstrap series ids are sorted — re-runs now produce
  byte-identical `ui/data.json` (md5 verified twice).
- Sample: 240/857 series (all 28 Cloud9 + deterministic random rest),
  12,152 rounds, 607 games, 13 maps, 8,268 planted (68.0% coverage).
- Held-out (72 test series, n=2,477): **62.2%** (Wilson 60.3–64.1%) vs
  per-map majority **49.4%** → **lift +12.8 pp**, series-cluster
  bootstrap 95% **[+10.2, +15.4] pp**. Strong-tell n=2,112: 64.4% vs
  50.0% (+14.5 pp). Multi-seed 1–10 lift mean **+11.6 pp** (9.6–13.9).
- **Temporal split (new):** train earliest 168 series, test latest 72
  (n=2,402): **60.6% vs 46.8%, lift +13.9 pp**, bootstrap
  [+11.2, +16.6] pp. The tell survives meta drift.
- **Calibration (new):** promised → happened within ~3 pp in every bin
  (41.7→43.9 n=690; 51.8→52.1 n=213; 60.4→57.4 n=378; 70.3→70.6
  n=705; 80.4→83.9 n=491).
- Plant-time: <35s +29.9 pp (n=659), 35–60s +10.3 pp (n=839),
  ≥60s +3.6 pp (n=979). Pistol +15.0 pp (n=233); attacker-Operator
  rounds +5.9 pp (n=118) vs no-Operator +13.2 pp (n=2,359).
- 3-site fake tell: Haven B-strong → A hit 41.6% vs B 19.0% (train
  n=786); Lotus B-strong → A 41.9% (n=853).
- Most readable team (descriptive n≥80): SK Nebula 76.1% (n=134).
  Cloud9 self-scout readability 46.4% (n=517). Operator pivot n=37,
  59.5% vs 54.1% — weak, reported, not headlined.
- Correction vs previous claims: headline 62.5%/+13.1 pp became
  62.2%/+12.8 pp after callout calibration (tie-breaking under correct
  labels; 6 test rounds). Pooled variant rose 55.5%→56.9% because
  site letters now mean the same site on every map.

## Callout calibration (was remaining item 1 — DONE, and it mattered)
Schematic x-order cluster letters had **A/B swapped on 9 of 13 maps**
(A/C reversed on Haven/Lotus); only Bind/Breeze/Icebox/Summit were
correct. Accuracy was unaffected, but anti-strat directions would have
sent stacks to the wrong site. Now each train centroid is matched to
the nearest valorant-api.com site anchor (`pipeline/fetch_callouts.py`,
`docs/site_anchors.json`); anchor distances 8–24 m on all 13 maps,
runner-up site always >30 m. UI/README carry calibrated letters.

## Competitor reality check (2026-12-28, public pages)
SHIFT already ships attack tells with temporal validation and callout
calibration (1,397 cues, promised 67% / happened 68%); Strata9,
ValoSight, Sightline, SiteSight lead on breadth/polish. FIRST20's
surviving edge: plant-time stratification (fast-execute signal),
probability calibration, per-map table + bootstrap + multi-seed, and
one 10-second stack/hold decision with an explicit trust threshold.
Details in internal docs/COMPETITORS.md (not in public repo).

## Done for submission
- JetBrains WebStorm evidence (docs/JETBRAINS.md, .idea/ committed),
  AI_WORKFLOW.md bonus story, LICENSE MIT, tests 5/5.
- UI: tell picker, probability bars + Wilson whiskers + n, anti-strat
  card, strongest ability tells, all variants, temporal + calibration
  + strata, readable-teams table, one-page brief download/print,
  local .jsonl import counter, synthetic-mode warning banner.
- Public repo + GitHub Pages demo (see README), submission draft
  (docs/SUBMISSION-DRAFT.md), demo video file (see VIDEO-PLAN.md).

## Remaining (exact, toward submit ≤3 Jan)
1. Upload demo video to YouTube **public** ≤3 min (Kamala Clips),
   paste link into Devpost + README. Video file is built locally;
   upload is a human/account step.
2. Submit on Devpost from kantor-muse, Category 1, with draft text.
3. Optional if time: full-corpus 857-series run. Local data has only
   240 series (1.8 GB); remaining ~617 series ≈ +4.6 GB download and
   parse measured 15m12s for 240 series on this VM → ~54 min parse.
   Expect lift near multi-seed mean +11.6 pp. Re-run:
   sparse-checkout full val/ + supplements (sibling clone), then
   `python3 pipeline/first20.py --limit-series 0 --jobs 4 --cache
   /tmp/first20-full.pkl`, update README/UI numbers, re-record video
   numbers if they move. Buy-type filter still needs economy fields
   parsed from feeds (not in current features); round-phase and
   Operator strata cover part of that question honestly.

## Honest odds (2026-12-28)
Category 1 cash prize (winner $6,000 / runner-up $2,000): **3–6%**
once video + submission are in (unchanged: calibration/temporal/
calibration-curve close the rigor gap vs SHIFT, but breadth leaders
remain ahead). Category win <1%.
