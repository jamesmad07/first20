# FIRST20 — Early-Utility Tell Reader

**Cloud9 × JetBrains Sky's The Limit 2026 · Category 1 (VALORANT scouting)**

**Live demo:** https://jamesmad07.github.io/first20/ · **Repo:** https://github.com/jamesmad07/first20
· **Devpost:** https://devpost.com/software/first20-early-utility-tell-reader
· **Demo video:** https://youtu.be/m1bA26sNxik

One coach question, answered visually in 10 seconds:

> From utility cast in the first 20 seconds of a round, which site will
> they hit — and how much should we trust that signal?

Competitors map *where* utility is. FIRST20 predicts *where the round is
going* from the earliest signal, with headline accuracy measured on
held-out series (split by match, never by round). Pattern bars in the UI
are train-set conversions and are labelled as such; headline rates ship
with sample sizes and Wilson/bootstrap intervals. If the tell does not beat a per-map majority
baseline on held-out data, the tool says so — and the Operator-timing
tell is evaluated as the pivot.

**Judge path (60 seconds):** live demo KPIs → “When to trust” caveat →
pick a tell / anti-strat call → temporal validation & calibration →
limitations below. League-pooled per map, not opponent-specific.

## Measured result (real GRID data, re-verified 2026-12-28)

Full official corpus: all 857 GRID series, 42,798 rounds, 2,148 games,
13 maps, 29,085 planted rounds (68.0% label coverage). Held-out test =
257 series, 8,273 planted rounds (seed 7).
Site letters are calibrated to real callouts (see Method) — an earlier
schematic labelling had A/B swapped on 9 of 13 maps; accuracy was
unaffected, anti-strat directions would have been wrong, now fixed.

| Model | Held-out acc | Wilson 95% | Baseline | Lift |
|---|---|---|---|---|
| **Per-map tell pattern (headline)** | **61.1%** | 60.0–62.1% | 49.8% | **+11.3 pp** |
| Strong-tell subset (n=6,980) | 62.4% | 61.3–63.5% | 49.7% | +12.7 pp |
| Temporal split (train earlier, test later, n=8,635) | 61.3% | 60.3–62.4% | 48.5% | +12.9 pp |
| Dominant cast site only (no strength) | 61.0% | — | 49.8% | +11.2 pp |
| Pooled all-map pattern | 55.0% | — | 49.8% | +5.2 pp |
| First-cast site only | 56.2% | — | 49.8% | +6.4 pp |
| 0–10s window only | 57.4% | — | 49.8% | +7.6 pp |
| Recon/smoke casts only | 59.8% | — | 49.8% | +10.0 pp |
| Operator-kill zone (n=158 subset) | 61.4% | — | 51.9% | +9.5 pp |

Lift bootstrap 95% (resampling whole test series): **[+9.9, +12.8] pp**
headline, **[+11.6, +14.2] pp** temporal — both exclude 0. Across
split seeds 1–10 headline lift averaged **+12.3 pp** (range +11.3 to
+13.0; seed 7 is the minimum, reported as-is). The pattern model stays
the headline because it is the original coach question and it powers
the weak/strong coach call; simpler variants are reported in the table
rather than substituted after seeing the test split. Probability calibration (promised →
happened, worst bin off by 1.4 pp): 41.9%→43.1% (n=2,137),
50.5%→51.5% (n=688), 61.0%→59.6% (n=1,482), 71.0%→69.8% (n=2,692),
81.0%→79.7% (n=1,274).

Honesty stratification: the tell is a **fast-execute signal** — plant
<35s: 84.5% vs 53.7% (**+30.8 pp**, n=2,112); 35–60s: +9.8 pp
(n=2,796); slow rounds ≥60s: only +0.3 pp (n=3,365) as defaults rotate
away — on slow rounds the honest call is hold. **Plant time is
retrospective:** it is not known at 20 seconds, so this stratum
diagnoses when the tell held; a live coach must pair it with observable
tempo cues, not treat “fast plant” as a 20s input. Pistol rounds are the
most readable phase (+16.7 pp, n=826); rounds with an attacker
Operator are less readable (+6.2 pp, n=534) than rounds without
(+11.6 pp, n=7,739). On 3-site maps, strong early utility toward B
usually fakes: Haven B-strong converted to an A hit 43.4% vs B 21.4%
(train n=2,849); Lotus B-strong → A 40.2% vs B 24.3% (n=2,487). Most
readable attacking team (descriptive, n≥80): :3, dominant tell =
plant site in 66.8% of 422 planted rounds. Cloud9 self-scout: C9's
dominant early tell matched its plant site in 46.2% of 517 planted
attacker rounds with a tell. The Operator pivot is not needed: its
subset is small (n=158).

## What it shows

- Original schematic map (no Riot art), tell selector (early utility
  concentrated toward A/B/C, weak/strong), hit-probability bars with
  Wilson whiskers and `n` rounds.
- One-sentence anti-strat call ("Stack 3 toward C" on Haven C-strong,
  78.6% of n=714 train rounds) — or an honest "hold the default, this
  tell is not trustworthy enough". The stack rule is a fixed evidence
  threshold for site-hit probability, not a validated round-win policy.
- Held-out accuracy vs majority baseline, lift with a series-cluster
  bootstrap interval, strong-tell subset, log loss.
- Temporal validation (train earlier series, test later), probability
  calibration (promised vs happened), round-phase and Operator strata.
- Most-readable attacking teams table and a downloadable one-page
  brief (.md) / print view for match prep.
- Strongest ability tells (map × ability × cast zone × 0–10s/10–20s),
  ranked by Wilson lower bound, minimum n=20 — exploratory train-set
  leads with selection bias, not held-out per-cell promises.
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

# 3. Build aggregates on the full corpus (--limit-series 240 for the
#    deterministic sample with all Cloud9 series forced in). --jobs
#    parallelises series parsing; --cache keeps parsed rounds in scratch
#    OUTSIDE the repo for fast re-evaluation (delete it after use).
python3 pipeline/first20.py --limit-series 0 --jobs 4 \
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
  that resamples whole test series; Wilson intervals on headline rates;
  probability calibration and plant-time/round-phase/Operator strata
  reported so fast-exec strength is not oversold. Rounds are sorted
  before evaluation, so re-runs reproduce `ui/data.json` byte-for-byte.
- Rolled-back games (`series-!started-game`) are dropped; two-session
  feeds reset round state at `grid-started-feed`.

## Limitations

- Accuracy is **conditional on a plant**: 29,085/42,798 rounds (68.0%)
  have a plant label; unplanted rounds are excluded, never guessed, so
  this is not “predicts every round”.
- Cast position is where utility was **thrown from, not where it
  landed**; zones are nearest plant-site clusters, so “toward A” is
  coarse and can misread mid-map utility.
- The model is **league-pooled per map, not opponent-specific**. A known
  opponent's habits can differ; per-opponent tables are future work,
  not a current claim.
- Plant-time strata are retrospective (above); team readability and
  strongest ability tells are descriptive/exploratory, not held-out.
- Summit is tiny in this corpus (test n=16); read its lift as noise.
- No synthetic numbers are used in any published claim; synthetic mode
  exists only for UI development and is banner-labelled.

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
re-run green afterwards (suite now 7/7). Evidence: `docs/JETBRAINS.md`,
screenshot `docs/webstorm-first20.png`. GRID data was never opened in
the IDE; it stays outside this repo.

## Status

Submitted on Devpost (Category 1) with public demo video; editable
until the deadline, 13 Jan 2027 02:00 WIB. See [STATUS.md](STATUS.md)
for build state and what remains.
