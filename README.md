# FIRST20 — Early-Utility Tell Reader

**Cloud9 × JetBrains Sky's The Limit 2026 · Category 1 (VALORANT scouting)**

**Live demo:** https://jamesmad07.github.io/first20/ · **Repo:** https://github.com/jamesmad07/first20
· **Devpost:** https://devpost.com/software/first20-early-utility-tell-reader
· **Demo video:** https://youtu.be/m1bA26sNxik

One coach question, answered visually in 10 seconds:

> From utility cast in the first 20 seconds of a round, which site will
> they hit — and how much should we trust that signal?

Competitors map *where* utility is. FIRST20 predicts *where the round is
going* from the earliest signal, with accuracy measured on held-out series
(split by match, never by round), every rate shown with its sample size
and a Wilson 95% interval. If the tell does not beat a per-map majority
baseline on held-out data, the tool says so — and the Operator-timing
tell is evaluated as the pivot.

## Measured result (real GRID data, re-verified 2026-12-28)

240-series sample (all 28 Cloud9 series + deterministic random rest,
seed 7): 12,152 rounds, 607 games, 13 maps, 8,268 planted rounds
(68.0% label coverage). Held-out test = 72 series, 2,477 planted rounds.
Site letters are calibrated to real callouts (see Method) — an earlier
schematic labelling had A/B swapped on 9 of 13 maps; accuracy was
unaffected, anti-strat directions would have been wrong, now fixed.

| Model | Held-out acc | Wilson 95% | Baseline | Lift |
|---|---|---|---|---|
| **Per-map tell pattern (headline)** | **62.2%** | 60.3–64.1% | 49.4% | **+12.8 pp** |
| Strong-tell subset (n=2,112) | 64.4% | 62.4–66.5% | 50.0% | +14.5 pp |
| Temporal split (train earlier, test later, n=2,402) | 60.6% | 58.6–62.6% | 46.8% | +13.9 pp |
| Dominant cast site only (no strength) | 62.4% | — | 49.4% | +13.0 pp |
| Pooled all-map pattern | 56.9% | — | 49.4% | +7.6 pp |
| First-cast site only | 55.8% | — | 49.4% | +6.4 pp |
| 0–10s window only | 59.1% | — | 49.4% | +9.7 pp |
| Recon/smoke casts only | 60.7% | — | 49.4% | +11.3 pp |
| Operator-kill zone (n=37 subset) | 59.5% | — | 54.1% | +5.4 pp |

Lift bootstrap 95% (resampling whole test series): **[+10.2, +15.4] pp**
headline, **[+11.2, +16.6] pp** temporal — both exclude 0. Across
split seeds 1–10 headline lift averaged **+11.6 pp** (range +9.6 to
+13.9). The dominant-site-only variant edges the headline by 0.2 pp
(4 test rounds); the pattern model stays the headline because it was
the pre-registered question and it powers the weak/strong coach call —
reported here so the choice is not cherry-picking. Probability
calibration (promised → happened, worst bin off by 3.5 pp): 41.7%→43.9%
(n=690), 51.8%→52.1% (n=213), 60.4%→57.4% (n=378), 70.3%→70.6%
(n=705), 80.4%→83.9% (n=491).

Honesty stratification: the tell is a **fast-execute signal** — plant
<35s: 82.7% vs 52.8% (**+29.9 pp**, n=659); 35–60s: +10.3 pp (n=839);
slow rounds ≥60s: only +3.6 pp (n=979) as defaults rotate away.
Pistol rounds are the most readable phase (+15.0 pp, n=233); rounds
with an attacker Operator are less readable (+5.9 pp, n=118) than
rounds without (+13.2 pp, n=2,359). On 3-site maps, strong early
utility toward B usually fakes: Haven B-strong converted to an A hit
41.6% vs B 19.0% (train n=786); Lotus B-strong → A 41.9% (n=853).
Most readable attacking team (descriptive, n≥80): SK Nebula, dominant
tell = plant site in 76.1% of 134 planted rounds. Cloud9 self-scout:
C9's dominant early tell matched its plant site in 46.4% of 517
planted attacker rounds with a tell. The Operator pivot is not needed:
its subset is tiny (n=37) and weaker.

## What it shows

- Original schematic map (no Riot art), tell selector (early utility
  concentrated toward A/B/C, weak/strong), hit-probability bars with
  Wilson whiskers and `n` rounds.
- One-sentence anti-strat call ("Stack 3 toward A… 68% of n=47 rounds")
  — or an honest "hold the default, this tell is not trustworthy enough".
- Held-out accuracy vs majority baseline, lift with a series-cluster
  bootstrap interval, strong-tell subset, log loss.
- Temporal validation (train earlier series, test later), probability
  calibration (promised vs happened), round-phase and Operator strata.
- Most-readable attacking teams table and a downloadable one-page
  brief (.md) / print view for match prep.
- Strongest ability tells (map × ability × cast zone × 0–10s/10–20s),
  ranked by Wilson lower bound, minimum n=20.
- Cloud9 self-scout: how readable Cloud9's own early utility is.
- Operator mini-mode: early Operator-kill zone as a competing predictor.

## Run it

```bash
# 1. Clone the official GRID starter NEXT TO this repo (never inside git).
#    Sparse checkout keeps it to the VALORANT data:
git clone --filter=blob:none --sparse \
  https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git ../cloud9-grid-data
cd ../cloud9-grid-data && git sparse-checkout set val val-ability-supplements meta && cd -

# 2. Schema audit (event types + key paths only, no raw records printed)
python3 pipeline/first20.py --audit

# 3. Build aggregates (deterministic 240-series sample, all 28 Cloud9
#    series forced in; --limit-series 0 for the full corpus once the
#    whole val/ tree is checked out). --jobs parallelises series parsing;
#    --cache keeps parsed rounds in scratch OUTSIDE the repo for fast
#    re-evaluation (delete it after use; never commit it).
python3 pipeline/first20.py --limit-series 240 --jobs 4 \
  --cache /tmp/first20-rounds.pkl

# 4. View the static UI
cd ui && python3 -m http.server 8765   # http://127.0.0.1:8765/
```

No dependencies beyond Python 3.10+ and the `zstd` CLI. Feeds are
streamed with a byte prefilter (only envelopes containing relevant event
types are JSON-parsed), because the uncompressed corpus is ~160 GB.

UI development without data: `python3 pipeline/first20.py --synthetic-demo`
writes clearly-labelled synthetic aggregates; the UI shows a warning
banner whenever synthetic data is loaded. Tests: `python3 pipeline/test_first20.py`. Claim audit:
`python3 pipeline/verify_claims.py` recomputes every headline number
above from the counts in `ui/data.json` (aggregates only, no raw GRID
data) and fails loudly on any mismatch.

## Method

- **Tell:** attacking-team ability casts 0–20s after freeze-time ends
  (`round-ended-freezetime`), positions from the ability supplement
  (joined on `grid_event_id`), each cast assigned to the nearest
  plant-site cluster for that map. Pattern = dominant cast site ×
  strength (strong: ≥2 casts and ≥60% share; else weak; none: no casts).
- **Site hit:** plant site — the feed carries no raw site label
  (audited), so a k-means cluster of *train-set* plant positions in raw
  centimetres (k=3 Haven/Lotus, else 2), with cluster letters
  calibrated to real callouts: each centroid is matched to the nearest
  site anchor from the community valorant-api.com callouts
  (`pipeline/fetch_callouts.py` → `docs/site_anchors.json`, anchor
  distances 8–24 m on all 13 maps; schematic x-order alone had A/B
  swapped on 9 maps). Clustering in raw coordinates matters: per-axis
  normalisation
  by plant range distorts geometry when sites line up on one axis and
  collapsed cast zones. Rounds without a plant count toward coverage
  and are excluded from accuracy — never guessed.
- **Model:** per-map conditional table P(hit site | map, tell pattern),
  Laplace smoothing — pooling patterns across maps mixes site semantics
  and halves the lift. **Baseline:** per-map majority site from train.
- **Validation:** 70/30 split **by series** (seed 7 headline, seeds
  1–10 reported) plus a temporal split (train earliest 70% of series
  by scheduled start, test latest 30%); lift intervals from a bootstrap
  that resamples whole test series; Wilson intervals on every rate;
  probability calibration and plant-time/round-phase/Operator strata
  reported so fast-exec strength is not oversold. Rounds are sorted
  before evaluation, so re-runs reproduce `ui/data.json` byte-for-byte.
- Rolled-back games (`series-!started-game`) are dropped; two-session
  feeds reset round state at `grid-started-feed`.

## Data license

GRID data is proprietary, licensed only for building/demonstrating this
hackathon project. Raw `.zst`/`.jsonl` files, `meta/` copies and extracts
are **never** committed (see `.gitignore`); this repo contains code plus
small derived aggregates (counts/rates) only. Judges can point the
pipeline at their own local clone, or import a `.jsonl` feed in the
browser (parsed locally, never uploaded). The MIT license covers FIRST20
code and original UI only. Not endorsed by Riot Games.

## JetBrains tooling

Opened and verified in **WebStorm 2026.3.2** (anonymous 30-day trial;
trial terms allow commercial use): committed `.idea/` settings, code
inspections run (one real accessibility fix applied, the rest triaged
in writing), formatter applied to `ui/index.html`, pipeline tests
re-run green (5/5) afterwards. Evidence: `docs/JETBRAINS.md`,
screenshot `docs/webstorm-first20.png`. GRID data was never opened in
the IDE; it stays outside this repo.

## Status

Submitted on Devpost (Category 1) with public demo video; editable
until the deadline, 13 Jan 2027 02:00 WIB. See [STATUS.md](STATUS.md)
for build state and what remains.
