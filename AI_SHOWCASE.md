# AI Showcase — FIRST20: Repeat Radar
## Best AI-Powered Workflow Story

> Status: final draft, 1 Jan 2027. Every JetBrains moment below is from the real
> PyCharm + Junie sessions of 30 Dec 2026 (screenshots and the Junie task
> transcript kept with the project evidence). Nothing here is reconstructed.

## The problem

FIRST20 measures how predictable a VALORANT team's utility placement is, across the
full GRID corpus: **857 series, 2,081 games, 1,512,206 ability casts**. The dataset
is large, zstd-compressed, and license-restricted (aggregates only may ship), so the
whole pipeline had to stream and never materialize event-level data in the repo.

## Real moments

### 1. The prompt that worked
The Junie task that actually ran in this repo (30 Dec 2026, Junie CLI 26.12.2,
authenticated): review the codebase, run the tests, and make one small safe
improvement. Junie opened the README for the documented test command, ran
`python3 tests/test_aggregates.py` (passed: 857 series, 1,512,206 casts,
backtest top-1 0.0629 vs baseline 0.0065), reviewed `tools/build_v2.py` and
`app/index.html`, then made its one change — splitting the combined stdlib
imports in `tests/test_aggregates.py` and removing the unused `sys` import —
and re-ran the test to green. Small change, deliberately: the prompt bounded
the agent to one safe improvement, and it stayed inside that bound.

The working spec behind the pipeline itself, verbatim in spirit: "Stream every GRID ability
supplement, bin caster position into 500-unit cells, rank team+map setups by Shannon
entropy, and prove predictability with a chronological 70/30 backtest against a
global baseline. Aggregates out only — no event rows anywhere." That single
constraint set produced `tools/build_v2.py` and the numbers in the demo.

### 2. The bug / dead end an agent caught
Our first UI ran on synthetic data with a synthetic-data label. Honest, but useless
for judging: a Devpost organizer flagged on 29 Dec 2026 that the demo video did not
show the project actually working. The fix: rewire the UI to the real aggregate,
delete the synthetic label, make map/team/ability filters and the
most-predictable board clickable, add the Cloud9 self-scout and the backtest-proof
tab, verify with `node --check`, a data-policy test
(`tests/test_aggregates.py` fails if event-level GRID fields leak into the bundle),
and a headless-Chrome screenshot of the live UI — then re-record the demo as a
screen recording of the working app.
The JetBrains part of verifying that fix: the project was opened in PyCharm
2026.3.2 (build PY-263.9005.85), which read the committed
`.idea/runConfigurations` and generated `.idea/.gitignore`; the aggregate test
was run from PyCharm's built-in terminal to the same green result
(`OK aggregates: 857 series, 1512206 casts, backtest top1 0.0629 vs baseline
0.0065`, screenshot kept with the project evidence). Honest limit: the run
configuration itself could not be launched from the IDE until a Python
interpreter is configured there, so the test ran in the IDE terminal, not the
Run button.

### 3. The change we rejected, and why
We rejected three things. (a) Shipping the synthetic demo. (b) Reporting backtest
numbers without a baseline — the claim is the gap, **6.29% top-cell / 14.0% top-3
vs 0.65% baseline**, not the raw number. (c) The "smarter" team-conditioned cell
predictor: it tested *worse* than map+ability (5.79% vs 6.29% top-1), so we kept
the simpler model and reported the negative result in-app instead of hiding it.
One boundary we set with Junie specifically: its task was capped at one small
safe improvement with tests green before and after. It proposed nothing
larger, and we did not let a late-stage agent refactor the pipeline that
produces the judged numbers — the import cleanup is the whole diff, by design.

## What AI actually sped up
- Streaming aggregation over 857 compressed files with entropy, Wilson CIs and a
  leakage-free backtest in one script, instead of hand-rolled notebook passes.
- The zero-dependency single-file UI (filters, canvas heatmap, anti-strat cards,
  self-scout table, copy/print coach brief) iterated against real aggregates.
- Verification: JS syntax check, aggregate/data-policy test, screenshot proof.
- Junie's bounded review pass: full repo read + test run + one verified cleanup
  in a single task, instead of a manual line-by-line audit of the test harness.

## Result
Working scouting UI on real GRID data (857 series / 2,081 games / 1,512,206 casts),
submitted on Devpost, editable until 13 Jan 2027 02:00 WIB. This file lives in the
repo as `AI_SHOWCASE.md`; its link goes in the bonus-prize field of the submission.

## JetBrains session, 30 Dec 2026 (verified, screenshots in evidence folder)
PyCharm 2026.3.2 (build PY-263.9005.85, free core) opened this project, read the
committed `.idea/runConfigurations`, and generated `.idea/.gitignore`. The
aggregate test was run from PyCharm's built-in terminal:
`OK aggregates: 857 series, 1512206 casts, backtest top1 0.0629 vs baseline 0.0065`.
Junie CLI 26.12.2 (4327.12) was installed from the official installer with
checksum verification and registered as the Junie Terminal agent in JetBrains
Air inside PyCharm. After JetBrains account sign-in (`JBA Successfully logged
in`, 30 Dec 2026), a real Junie agent task ran in this repo as described in
section 1 above: codebase review, tests green before and after, one import
cleanup in `tests/test_aggregates.py`. Full transcript kept with the project
evidence (`junie-task-2026-12-30.out`).
