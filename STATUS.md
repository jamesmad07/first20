# FIRST20 — STATUS (audit 2026-12-30; SUBMITTED — editable until 13 Jan 2027 02:00 WIB)

## Verified results (full corpus, 2026-12-28, all 857 series)
- Suzuki approved processing the GRID starter clone explicitly
  2026-12-28 13:26 WIB after the hooks/filters risk explanation.
  Sparse-checkout completed in the sibling clone (857 feeds, 856
  ability supplements); raw data never entered this repo. First parse
  was killed by a service restart at 706/857 with no checkpoint;
  re-run used per-series checkpoint shards outside the repo
  (deleted after use) and completed 857/857.
- Full corpus: 42,798 rounds, 2,148 games, 13 maps, 29,085 planted
  (68.0% coverage).
- Held-out (257 test series, n=8,273): **61.1%** (Wilson 60.0–62.1%)
  vs per-map majority **49.8%** → **lift +11.3 pp**, series-cluster
  bootstrap 95% **[+9.9, +12.8] pp**. Strong-tell n=6,980: 62.4% vs
  49.7% (+12.7 pp). Multi-seed 1–10 lift mean **+12.3 pp**
  (11.3–13.0; seed 7 headline is the minimum).
- **Temporal split:** train earliest 600 series, test latest 257
  (n=8,635): **61.3% vs 48.5%, lift +12.9 pp**, bootstrap
  [+11.6, +14.2] pp.
- **Calibration:** promised → happened within 1.4 pp in every bin
  (41.9→43.1 n=2,137; 50.5→51.5 n=688; 61.0→59.6 n=1,482;
  71.0→69.8 n=2,692; 81.0→79.7 n=1,274).
- Plant-time: <35s +30.8 pp (84.5% vs 53.7%, n=2,112), 35–60s
  +9.8 pp (n=2,796), ≥60s +0.3 pp (n=3,365). Pistol +16.7 pp
  (n=826); attacker-Operator rounds +6.2 pp (n=534) vs no-Operator
  +11.6 pp (n=7,739).
- 3-site fake tell: Haven B-strong → A hit 43.4% vs B 21.4% (train
  n=2,849); Lotus B-strong → A 40.2% vs B 24.3% (n=2,487).
- Most readable team (descriptive n≥80): :3 66.8% (n=422).
  Cloud9 self-scout readability 46.2% (239/517). Operator pivot
  n=158, 61.4% vs 51.9% — reported, not headlined.
- Vs the 240-series submission numbers (62.2% vs 49.4%, +12.8 pp,
  n=2,477): headline rate is 1.1 pp lower but on 3.3× the held-out
  sample, with tighter intervals, stronger temporal lift, and
  calibration improving 3.5 pp → 1.4 pp worst bin. Full-corpus
  parity with competitors is now closed. README/UI/draft updated and
  (per parent record 2026-12-28) the Devpost text + video description
  were updated to full-corpus numbers; the video frames themselves
  still show 240-series numbers, disclosed in its description.
  Re-verify live Devpost/Pages after any push — public search cache on
  2026-12-30 still showed the old 240-series README, i.e. local commit
  82f11f1 may not be pushed yet.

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
  AI_WORKFLOW.md bonus story, LICENSE MIT, tests now 7/7.
- UI: tell picker, probability bars + Wilson whiskers + n, anti-strat
  card, strongest ability tells, all variants, temporal + calibration
  + strata, readable-teams table, one-page brief download/print,
  local .jsonl import counter, synthetic-mode warning banner.
- Public repo + GitHub Pages demo (see README), submission draft
  (docs/SUBMISSION-DRAFT.md), demo video file (see VIDEO-PLAN.md).

## Submitted (2026-12-28)
- Devpost: https://devpost.com/software/first20-early-utility-tell-reader
  (Category 1; full-corpus edit applied per parent record — verify
  live before deadline, do not blindly re-apply the edit doc).
- Demo video public: https://youtu.be/m1bA26sNxik
- Demo: https://jamesmad07.github.io/first20/ (data.json updated to
  full-corpus aggregates in this pass; verify Pages after push).

## Post-submit hardening (2026-12-28, this pass)
- `pipeline/verify_claims.py`: independent recompute of every headline
  number from ui/data.json counts (Wilson, lift, strata/calibration/
  per-map sums, fake-tell rates, multi-seed) — all pass. Caught one
  wording overclaim: calibration worst bin is 3.5 pp, not "within
  3 pp"; corrected in README/draft.
- UI: "When to trust" plant-time card promoted above the fold,
  per-map held-out table (all 13 maps, lift + n), Devpost/video/repo
  links, and an n≥30 minimum for a stack call (Summit B-strong 8/9
  previously triggered "stack 3" on n=9).
- Full-corpus pass: verify_claims.py updated to full-corpus counts,
  all checks pass; tests then 5/5, now 7/7.

## Audit + maximize pass (2026-12-30, local only — not pushed)
- Competitor refresh (public search): new/stronger Cat1 entries since
  28 Dec check — **Tells** (r1chofficial, 27 Dec: VOD reader, team
  dossier, rounds behind every number), **Skyline Scout** (817 series,
  evidence-graded prep slots, validated 66.9% vs 40.0% naive, published
  NO-SHIP rejections), **Bull Run** (video 29 Dec: forecast + game plan
  + watch-the-rounds), **Utility Lens** (team×map×side heatmaps,
  methodology/limitations on-page). Bar moved to opponent-specific,
  evidence-behind-the-call, limitations on-page. FIRST20 remains
  league-pooled — now stated explicitly everywhere instead of implied.
- Stale/overclaim fixes: UI per-map note had wrong small-n labels
  (Summit n=20/Breeze n=69 → dynamic from data; actual test n=16/333);
  AI_WORKFLOW Operator subset n=37 → n=158; "every rate / every
  probability" and "pre-registered" softened to what is true; STATUS
  Devpost-pending text corrected (above).
- Honesty framing: plant-time strata labelled retrospective diagnostic
  (not knowable at 20s) in UI/README/draft/brief; pattern bars labelled
  train conversions with Laplace model probability shown; stack rule
  labelled fixed threshold, not validated round-win policy; ability
  tells = selection-biased exploratory; team readability = descriptive,
  map-mix unadjusted; limitations section added (planted-only 68.0%,
  cast origin ≠ landing, league-pooled, Summit tiny). No synthetic
  claim anywhere.
- UI judge path + KPI lift value/Wilson, share-of-held-out in trust
  table, brief export now carries caveats + links, import counter
  capped/labelled as counter-only, aria-pressed/live, focus-visible,
  print CSS, mobile KPIs, noscript headline, meta description,
  dynamic-text escaping.
- Pipeline: future reruns store exact per-map/variant correct counts
  (current data.json untouched — no hand-edited aggregates); tests
  5/5 → 7/7 (tell buckets incl. defender-cast exclusion, Wilson
  shrinkage); verify_claims extended (variants, patterns, top tells,
  teams, operator pivot, stale-token + caveat-token guards) — all pass.

## Remaining (exact)
1. Parent: push local commits (82f11f1 full-corpus + this audit diff)
   or judges keep seeing the 240-series repo/Pages; then verify Pages
   demo + Devpost text + video description live after reload.
2. Optional Devpost edit: add the Limitations paragraph from
   docs/SUBMISSION-DRAFT.md; do not re-apply the full-corpus edit doc
   blindly. Decide re-record vs description disclosure for video.
3. Biggest remaining product gap vs Tells/Skyline/SHIFT: opponent-
   specific tables. Needs a full-corpus reparse (memory-tight on
   2026-12-30, not attempted) + shrinkage to league table + held-out
   evaluation before any claim. Buy-type strata likewise unparsed.
4. Before deadline: final parent check Devpost = pushed numbers.

## Honest odds (2026-12-28)
Category 1 cash prize (winner $6,000 / runner-up $2,000): **4–6%** if
pushed + live-verified (full-corpus parity, calibration 1.4 pp,
temporal +12.9 pp; audit pass removes stale-number/overclaim risk but
does not close the opponent-specific gap vs Tells/Skyline/SHIFT, and
the field strengthened since 28 Dec). Category win <1%. If the local
full-corpus/audit commits stay unpushed and judges see 240-series
repo/Pages, drop to ~3–5%.

## Slice 30 Des log-loss display (lokal, belum push)
- Celah klaim: README menyebut log loss ditampilkan, UI tidak
  menampilkannya. Ditutup dari agregat existing (tanpa GRID mentah):
  log loss 0.7468 headline / 0.7555 temporal kini di kartu validasi +
  brief export, apa adanya. Tes 7/7, verify_claims PASS.
- Peluang cash tetap 4-6% bila ter-push+terverifikasi; juara <1%.
  Gap terbesar tetap opponent-specific (butuh reparse, belum dikerjakan).
