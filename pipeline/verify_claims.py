#!/usr/bin/env python3
"""Independent claim verifier for FIRST20 published aggregates.

Recomputes every headline number in README.md / the Devpost submission
from the counts stored in ui/data.json (derived aggregates only — this
script never reads raw GRID data). Exits non-zero on any mismatch, so a
stale or hand-edited number cannot ship unnoticed.

Usage: python3 pipeline/verify_claims.py
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAILURES = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILURES.append(name)


def wilson(k, n, z=1.959964):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((centre - margin) / den, (centre + margin) / den)


def close(a, b, tol=0.0006):
    return abs(a - b) <= tol


def verify_block(name, h):
    """acc / baseline / lift / Wilson must follow from the raw counts."""
    check(f"{name}: acc = correct/n", close(h["acc"], h["correct"] / h["n"]),
          f"{h['correct']}/{h['n']} = {h['correct']/h['n']:.4f} vs {h['acc']}")
    check(f"{name}: baseline = baseline_correct/n",
          close(h["baseline_acc"], h["baseline_correct"] / h["n"]))
    check(f"{name}: lift_pp", close(h["lift_pp"],
          100 * (h["correct"] - h["baseline_correct"]) / h["n"], tol=0.06),
          f"{h['lift_pp']} pp")
    lo, hi = wilson(h["correct"], h["n"])
    check(f"{name}: Wilson 95%", close(h["wilson95"][0], lo, 0.0015)
          and close(h["wilson95"][1], hi, 0.0015),
          f"[{lo:.3f}, {hi:.3f}] vs {h['wilson95']}")


def main():
    d = json.loads((ROOT / "ui" / "data.json").read_text())
    readme = (ROOT / "README.md").read_text()
    m, h = d["meta"], d["held_out"]

    check("data is real, not synthetic", d["synthetic"] is False)
    verify_block("headline all_planted", h["all_planted"])
    verify_block("with_tell", h["with_tell"])
    verify_block("strong_tell", h["strong_tell"])
    verify_block("temporal", d["temporal"]["held_out"]["all_planted"])
    for group in ("by_plant_time", "by_round_phase", "by_operator"):
        total = sum(v["n"] for v in h[group].values())
        check(f"{group}: strata sum to headline n", total == h["all_planted"]["n"],
              f"{total} vs {h['all_planted']['n']}")
        for k, v in h[group].items():
            verify_block(f"{group}/{k}", v)

    cal_n = sum(c["n"] for c in h["calibration"])
    check("calibration bins sum to headline n", cal_n == h["all_planted"]["n"])
    worst = max(abs(c["mean_promised"] - c["actual_rate"]) for c in h["calibration"])
    check("calibration within 1.5pp in every bin", worst <= 0.015, f"worst {worst:.3f}")

    check("per-map rounds sum", sum(v["rounds"] for v in d["per_map"].values())
          == m["rounds_total"])
    check("per-map planted sum", sum(v["planted"] for v in d["per_map"].values())
          == m["planted_rounds"])
    check("per-map games sum", sum(v["games"] for v in d["per_map"].values())
          == m["games_total"])
    check("per-map test n sum", sum(v["test_n"] for v in d["per_map"].values())
          == h["all_planted"]["n"])
    check("13 maps", len(d["per_map"]) == 13 == len(m["maps"]))
    check("label coverage 68.0%", close(m["planted_rounds"] / m["rounds_total"],
          0.680, 0.001), f"{m['planted_rounds']}/{m['rounds_total']}")
    check("train+test series", m["train_series"] + m["test_series"]
          == m["series_total"] == 857)

    bad = [p for p in d["patterns"] if sum(p["dist"].values()) != p["n"]]
    check("every pattern dist sums to its n", not bad, f"{len(d['patterns'])} patterns")
    train_planted = sum(p["n"] for p in d["patterns"])
    check("train patterns + test = planted", train_planted + h["all_planted"]["n"]
          == m["planted_rounds"], f"{train_planted} + {h['all_planted']['n']}")

    for map_name, expect_a in (("haven", 0.434), ("lotus", 0.402)):
        p = next(p for p in d["patterns"]
                 if p["map"] == map_name and p["pattern"] == "B-strong")
        check(f"{map_name} B-strong -> A fake rate",
              close(p["dist"]["A"] / p["n"], expect_a, 0.001),
              f"{p['dist']['A']}/{p['n']}")

    ms = d["multi_seed"]
    check("multi-seed mean/min/max",
          close(ms["lift_pp_mean"], sum(ms["lift_pp_by_seed"]) / len(ms["lift_pp_by_seed"]), 0.01)
          and ms["lift_pp_min"] == min(ms["lift_pp_by_seed"])
          and ms["lift_pp_max"] == max(ms["lift_pp_by_seed"]))
    check("headline seed is in multi-seed list",
          any(close(h["all_planted"]["lift_pp"], x, 0.01) for x in ms["lift_pp_by_seed"]))

    c9 = d["cloud9_self_scout"]
    check("Cloud9 self-scout rate",
          close(c9["readable_rate"], c9["dominant_tell_equals_hit"] / c9["with_tell"]),
          f"{c9['dominant_tell_equals_hit']}/{c9['with_tell']}")
    top_team = d["team_readability"][0]
    check("most readable team rate",
          close(top_team["readable_rate"], top_team["readable"] / top_team["n"]),
          f"{top_team['team']} {top_team['readable']}/{top_team['n']}")

    wrong = sum(v["schematic_was_wrong"] for v in d["site_calibration"].values())
    check("schematic letters wrong on 9/13 maps", wrong == 9, f"{wrong}/13")
    dists = [x for v in d["site_calibration"].values()
             for x in v["anchor_distance_m"].values()]
    check("anchor distances 8-24 m", 8 <= min(dists) and max(dists) <= 24,
          f"{min(dists):.1f}-{max(dists):.1f} m")

    for token in ("61.1%", "49.8%", "+11.3 pp", "61.3%", "+30.8 pp",
                  "42,798", "8,273", "857"):
        check(f"README carries {token}", token in readme)

    # --- audit extension (2026-12-30): recompute secondary aggregates and
    # fail on stale pre-full-corpus tokens returning to judge-facing text.
    for name, v in d["variants"].items():
        check(f"variant {name}: lift from rates",
              close(v["lift_pp"], 100 * (v["acc"] - v["baseline_acc"]), 0.06),
              f"{v['lift_pp']} pp, n={v['n']}")
        if "correct" in v:  # exact counts stored on future pipeline reruns
            check(f"variant {name}: acc = correct/n",
                  close(v["acc"], v["correct"] / v["n"]))
    check("headline variant matches headline block",
          d["variants"]["per_map_pattern"]["acc"] == h["all_planted"]["acc"]
          and d["variants"]["per_map_pattern"]["n"] == h["all_planted"]["n"])
    bad = []
    for pat in d["patterns"]:
        top = max(pat["dist"].values())
        lo, hi = wilson(top, pat["n"])
        if not (close(pat["top_rate"], top / pat["n"], 0.001)
                and close(pat["wilson95"][0], lo, 0.0015)
                and close(pat["wilson95"][1], hi, 0.0015)):
            bad.append((pat["map"], pat["pattern"]))
    check("every pattern top_rate/Wilson recomputes", not bad, str(bad[:3]))
    bad = [t["ability"] for t in d["top_tells"]
           if t["n"] < 20 or not close(t["wilson95"][0],
                                       wilson(round(t["rate"] * t["n"]),
                                              t["n"])[0], 0.01)]
    check("top tells n>=20 with plausible Wilson lower bounds", not bad)
    bad = [t["team"] for t in d["team_readability"]
           if not close(t["readable_rate"], t["readable"] / t["n"], 0.001)]
    check("team readability rates recompute", not bad)
    op = d["operator_pivot"]
    check("operator pivot rate recomputes",
          close(op["acc"], op["zone_predicts_hit"] / op["n"], 0.001),
          f"{op['zone_predicts_hit']}/{op['n']}")
    check("per-map lift positive on all 13 maps (rounded rates)",
          all(v["test_acc"] > v["test_base_acc"]
              for v in d["per_map"].values()))
    check("plant-time fast stratum share",
          close(h["by_plant_time"]["plant<35s"]["n"] / h["all_planted"]["n"],
                0.255, 0.002))
    judge_text = readme + (ROOT / "ui" / "index.html").read_text() \
        + (ROOT / "AI_WORKFLOW.md").read_text() \
        + (ROOT / "docs" / "SUBMISSION-DRAFT.md").read_text()
    for stale in ("Summit n=20", "Breeze n=69", "subset n=37",
                  "pre-registered question", "Wilson intervals on every rate",
                  "Every probability ships"):
        check(f"no stale token: {stale!r}", stale not in judge_text)
    for token in ("Retrospective diagnostic", "not opponent-specific",
                  "conditional on a plant", "train-set conversions"):
        check(f"judge text carries caveat: {token!r}", token in judge_text)

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILURE(S): {FAILURES}")
        return 1
    print("All published claims recompute from ui/data.json counts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
