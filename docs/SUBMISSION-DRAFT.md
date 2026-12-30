# Devpost submission draft — FIRST20 (Category 1) — copy-paste ready

Account: kantor-muse · Category: 1 (VAL/GC) VALORANT Tactical Scouting
SUBMITTED 2026-12-28 (editable until official deadline 13 Jan 2027 02:00 WIB)
Live: https://devpost.com/software/first20-early-utility-tell-reader

## Project name
FIRST20 — Early-Utility Tell Reader

## Tagline (≤140 chars)
From utility cast in the first 20 seconds, which site will they hit — and how much should a coach trust it? Held-out validated on GRID data.

## Links
- Working demo: https://jamesmad07.github.io/first20/
- Code repository: https://github.com/jamesmad07/first20
- Demo video (YouTube, public, ≤3 min): https://youtu.be/m1bA26sNxik

## Built with
JetBrains WebStorm, Python, JavaScript, HTML/CSS, GRID official data,
valorant-api.com (map callouts)

## Inspiration / problem
Coaches drown in VOD review, but the highest-leverage defensive
decision happens in the first 20 seconds: stack a site or hold the
default. Early utility is the earliest signal of where a round is
going — yet nobody tells the coach how much that signal can be
trusted, or when it lies. FIRST20 answers one question visually in
10 seconds: from utility cast in the first 20 seconds, which site
will they hit, and how trustworthy is the tell?

## What it does
- Pick a map and the early-utility pattern you just saw (concentrated
  toward A/B/C, weak/strong). FIRST20 shows hit probabilities per site
  with Wilson 95% whiskers and exact sample sizes.
- One-sentence anti-strat call: "Stack 3 toward C — this tell
  converted to a C hit in 78.6% of 714 train rounds (Wilson
  75.4–81.4%)" — or an honest refusal: "Hold the default, this tell
  is not trustworthy enough to over-rotate."
- Strongest ability tells (map × ability × cast zone × timing),
  ranked by Wilson lower bound, minimum n=20.
- Most-readable attacking teams table, Cloud9 self-scout, and a
  downloadable one-page match-prep brief (print/PDF too).
- Judges/coaches can count a GRID .jsonl feed locally in the browser
  (client-side counter, never uploaded; it does not recompute the
  model) or re-run the pipeline on their own clone of the official
  starter data.

## The data-backed tactical insight (Category 1 requirement)
Sample: the full official GRID corpus — all 857 series, 42,798
rounds, 2,148 games, 13 maps; 29,085 planted rounds
(68.0% label coverage; unplanted rounds excluded, never guessed).

1. **The early-utility tell is real, and it is a fast-execute signal.**
   Held-out accuracy 61.1% (Wilson 60.0–62.1%, n=8,273 planted rounds)
   vs 49.8% per-map majority baseline — lift +11.3 pp, series-cluster
   bootstrap 95% [+9.9, +12.8] pp. But stratified by plant time:
   fast executes (plant <35s) lift **+30.8 pp** (84.5% vs 53.7%,
   n=2,112), while slow rounds (≥60s) lift only +0.3 pp (n=3,365).
   Coaching rule: stack on a strong early tell only with live fast-tempo
   confirmation; on slow defaults the tell rotates away. (Plant time
   itself is retrospective — known only later — so this stratum
   diagnoses when the tell held rather than serving as a 20s input.)
2. **Mid utility on 3-site maps is usually a fake.** Haven B-strong
   early utility converted to an A hit 43.4% of the time vs B 21.4%
   (train n=2,849); Lotus B-strong → A 40.2% vs B 24.3% (n=2,487).
   Don't stack B on
   B utility.
3. **Pistol rounds leak most** (+16.7 pp lift, n=826); rounds with an
   attacker Operator leak least (+6.2 pp, n=534). Most readable team:
   :3 (dominant tell = plant site in 66.8% of 422 planted
   rounds). Cloud9's own tell matched its plant site in 46.2% of 517
   planted attacker rounds — comparatively hard to read.

## Methodology
- Tell: attacking-team ability casts 0–20s after freeze-time ends
  (positions from the official ability supplement, joined on
  grid_event_id), each cast assigned to the nearest plant-site cluster
  for that map; pattern = dominant cast site × strength.
- Site hit: plant site. The feed carries no site label, so plant
  positions are k-means clustered per map on train data only (raw
  centimetres), and cluster letters are calibrated to real callouts
  via valorant-api.com site anchors (distances 8–24 m, all 13 maps).
  This caught a real bug: schematic labelling had A/B swapped on
  9 of 13 maps — accuracy unaffected, anti-strat directions wrong.
- Model: per-map conditional table P(hit | map, pattern), Laplace
  smoothing. Baseline: per-map majority site.
- Validation: 70/30 split **by series, never by round** (seed 7
  headline; seeds 1–10 mean lift +12.3 pp), **plus a temporal split**
  (train earliest 600 series, test latest 257: 61.3% vs 48.5%, lift
  +12.9 pp, bootstrap [+11.6, +14.2] pp, n=8,635), probability
  calibration (promised vs happened within 1.4 pp in every bin),
  Wilson intervals on headline rates, and every model variant reported
  (pooled, first-cast, 0–10s, recon/smoke-only, Operator pivot
  n=158) — including the weak ones.
- License discipline: raw GRID data lives in a sibling clone outside
  the repo and is never committed; the repo/demo carry only small
  derived aggregates (counts/rates). Original schematic map art, no
  Riot assets. Not endorsed by Riot Games.

## JetBrains tooling explanation
Built and verified in **JetBrains WebStorm 2026.3.2**: project opened
in the IDE with shared `.idea/` settings committed, code inspections
run and triaged in writing (one real accessibility fix applied — a
form label association), formatter applied to the UI, and the Python
pipeline test suite re-run green afterwards (suite now 7/7). Evidence:
docs/JETBRAINS.md and docs/webstorm-first20.png in the repo. The AI
workflow story (bonus prize) is in AI_WORKFLOW.md.

## Challenges / what we learned
- Freeze-phase casts leaked into the 0–20s window until we anchored
  the window at `round-ended-freezetime`.
- Per-axis coordinate normalisation collapsed cast zones on maps
  whose sites line up on one axis (headline lift went negative);
  clustering in raw centimetres fixed it.
- Site-letter calibration (above) — the most dangerous bug was the
  one accuracy couldn't see.
- Bootstrap intervals jittered between runs until rounds were sorted
  before evaluation; re-runs are now byte-identical.

## Limitations (stated, not buried)
Accuracy is conditional on a plant (68.0% label coverage; unplanted
rounds excluded). Cast position is throw origin, not landing spot, and
zones are nearest plant-site clusters. The model is league-pooled per
map, not opponent-specific. Pattern bars are train conversions;
headline/temporal numbers are held-out. The stack/hold rule is a fixed
evidence threshold, not a validated round-win policy. Strongest
ability tells and team readability are exploratory/descriptive.

## What's next
Buy-type strata once economy fields are parsed, and per-opponent tell
tables (with shrinkage to the league table) for match-week prep.
