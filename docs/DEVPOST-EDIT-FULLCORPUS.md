# Devpost edit — FIRST20 full-corpus numbers (APPLIED per parent record 2026-12-28; verify live, do not blindly re-apply)

## Optional add (2026-12-30 audit): Limitations paragraph
Add the "Limitations (stated, not buried)" paragraph from
docs/SUBMISSION-DRAFT.md to the story/methodology, plus the
retrospective plant-time sentence in insight 1. Nothing else changes.

Submission: https://devpost.com/software/first20-early-utility-tell-reader
Do not change category, repo/demo/video links, or bonus-prize fields.
Apply every replacement below in the project story AND in the
Methodology Write-up (Additional info) wherever the old text appears.

## Replace: anti-strat example
OLD: Stack 3 toward C — this tell converted to a C hit in 79.9% of 194 train rounds (Wilson 73.7–84.9%)
NEW: Stack 3 toward C — this tell converted to a C hit in 78.6% of 714 train rounds (Wilson 75.4–81.4%)

## Replace: sample paragraph
OLD: Sample: 240 official GRID series (all 28 Cloud9 series + deterministic sample), 12,152 rounds, 607 games, 13 maps; 8,268 planted rounds (68.0% label coverage; unplanted rounds excluded, never guessed).
NEW: Sample: the full official GRID corpus — all 857 series, 42,798 rounds, 2,148 games, 13 maps; 29,085 planted rounds (68.0% label coverage; unplanted rounds excluded, never guessed).

## Replace: insight 1
OLD: Held-out accuracy 62.2% (Wilson 60.3–64.1%, n=2,477 planted rounds) vs 49.4% per-map majority baseline — lift +12.8 pp, series-cluster bootstrap 95% [+10.2, +15.4] pp. But stratified by plant time: fast executes (plant <35s) lift +29.9 pp (82.7% vs 52.8%, n=659), while slow rounds (≥60s) lift only +3.6 pp (n=979).
NEW: Held-out accuracy 61.1% (Wilson 60.0–62.1%, n=8,273 planted rounds) vs 49.8% per-map majority baseline — lift +11.3 pp, series-cluster bootstrap 95% [+9.9, +12.8] pp. But stratified by plant time: fast executes (plant <35s) lift +30.8 pp (84.5% vs 53.7%, n=2,112), while slow rounds (≥60s) lift only +0.3 pp (n=3,365).

## Replace: insight 2
OLD: Haven B-strong early utility converted to an A hit 41.6% of the time vs B 19.0% (train n=786); Lotus B-strong → A 41.9% (n=853).
NEW: Haven B-strong early utility converted to an A hit 43.4% of the time vs B 21.4% (train n=2,849); Lotus B-strong → A 40.2% vs B 24.3% (n=2,487).

## Replace: insight 3
OLD: Pistol rounds leak most (+15.0 pp lift, n=233); rounds with an attacker Operator leak least (+5.9 pp, n=118). Most readable team: SK Nebula (dominant tell = plant site in 76.1% of 134 planted rounds). Cloud9's own tell matched its plant site in 46.4% of 517 planted attacker rounds
NEW: Pistol rounds leak most (+16.7 pp lift, n=826); rounds with an attacker Operator leak least (+6.2 pp, n=534). Most readable team: :3 (dominant tell = plant site in 66.8% of 422 planted rounds). Cloud9's own tell matched its plant site in 46.2% of 517 planted attacker rounds

## Replace: methodology validation numbers
OLD: seeds 1–10 mean lift +11.6 pp
NEW: seeds 1–10 mean lift +12.3 pp

OLD: train earliest 168 series, test latest 72: 60.6% vs 46.8%, lift +13.9 pp, bootstrap [+11.2, +16.6] pp, n=2,402
NEW: train earliest 600 series, test latest 257: 61.3% vs 48.5%, lift +12.9 pp, bootstrap [+11.6, +14.2] pp, n=8,635

OLD: calibration (promised vs happened within 3.5pp in every bin)
NEW: calibration (promised vs happened within 1.4pp in every bin)
(If the live text says "within 3.5 pp" with a space, replace that form.)

OLD: Operator pivot n=37
NEW: Operator pivot n=158

## Replace: what's next (if present)
OLD: Full 857-series corpus run, buy-type strata once economy fields are parsed, and per-opponent tell tables for match-week prep.
NEW: Buy-type strata once economy fields are parsed, and per-opponent tell tables for match-week prep.

## Video note (parent decision)
Demo video https://youtu.be/m1bA26sNxik was recorded with
240-series numbers. Either re-record with full-corpus numbers, or
add to the YouTube description: "Update 2026-12-28: FIRST20 now runs
on the full 857-series GRID corpus — held-out 61.1% vs 49.8%
baseline (+11.3 pp, n=8,273); see Devpost/demo for current numbers."
