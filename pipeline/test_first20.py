#!/usr/bin/env python3
"""Unit tests for FIRST20 metrics (synthetic only, no GRID data)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from first20 import (Round, SiteModel, evaluate, split_series,
                     split_series_temporal, synthetic_rounds, wilson)


def test_wilson():
    lo, hi = wilson(68, 100)
    assert 0.58 < lo < 0.68 < hi < 0.77, (lo, hi)
    assert wilson(0, 0) == (0.0, 0.0)


def test_split_by_series_no_leak():
    rounds = synthetic_rounds(40)
    train, test, test_ids = split_series(rounds)
    assert not ({r.series_id for r in train} & test_ids)
    assert {r.series_id for r in test} == test_ids


def test_synthetic_signal_beats_baseline():
    res = evaluate(synthetic_rounds(120))
    h = res["held_out"]["all_planted"]
    assert h["n"] > 300, h
    assert h["acc"] > h["baseline_acc"], h  # planted signal must be found
    assert res["patterns"] and res["per_map"]


def test_anchor_calibration_swaps_schematic_letters():
    # Plant clusters ordered by x, but real A anchor is at high x:
    # calibration must swap the letters (the real-corpus failure mode).
    rounds = []
    for i in range(40):
        rounds.append(Round(series_id="s1", game_id="g", map_name="ascent",
                            round_idx=i + 1, plant_x=-3600.0, plant_y=-7300.0))
        rounds.append(Round(series_id="s1", game_id="g", map_name="ascent",
                            round_idx=i + 1, plant_x=5700.0, plant_y=-7000.0))
    sm = SiteModel(anchors={"ascent": {"A": [5153.8, -6115.1],
                                       "B": [-2575.8, -5635.7]}})
    sm.fit(rounds)
    assert sm.label_point("ascent", 5700.0, -7000.0) == "A"
    assert sm.label_point("ascent", -3600.0, -7300.0) == "B"
    assert sm.calibration["ascent"]["schematic_was_wrong"] is True


def test_temporal_split_orders_by_date():
    rounds = synthetic_rounds(40)
    dates = {f"synthetic-{i}": f"2026-{(i % 12) + 1:02d}-01"
             for i in range(40)}
    train, test, test_ids = split_series_temporal(rounds, dates)
    assert not ({r.series_id for r in train} & test_ids)
    assert len(test_ids) == 12


if __name__ == "__main__":
    test_wilson(); test_split_by_series_no_leak()
    test_synthetic_signal_beats_baseline()
    test_anchor_calibration_swaps_schematic_letters()
    test_temporal_split_orders_by_date()
    print("5/5 tests passed")
