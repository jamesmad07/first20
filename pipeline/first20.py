#!/usr/bin/env python3
"""FIRST20 — Early-Utility Tell Reader (Cloud9 Category 1).

Question: from utility cast in the first 20 seconds of a round, which site
will the attacking team hit, and how trustworthy is that signal?

Data contract (official GRID starter README, audited 2026-12-27):
  - val/events_{seriesId}_grid.jsonl.zst   one GRID series per file
  - val-ability-supplements/{seriesId}.jsonl.zst  cast position/aim,
    joins to the feed on grid_event_id == events[].id
  - val/series.csv, meta/games.csv         indexes
Raw GRID data is proprietary: it is read from a sibling clone, streamed,
never copied into this repo. Only small derived aggregates are written.

Method (honest by construction):
  - Tell = attacking-team ability casts 0-20s after freeze-time ends,
    each assigned to the nearest plant-site cluster for that map.
  - Site hit = plant site (raw label if the feed carries one, else a
    k-means cluster of train-set plant positions; k=3 Haven/Lotus else 2).
    Rounds without a plant are counted for coverage, excluded from accuracy.
  - Split is by SERIES (match), never by round, so no round leaks.
  - Model = conditional probability table P(hit site | tell pattern)
    with Laplace smoothing; headline rates ship with n and intervals.
  - Baseline = per-map majority site from train. Lift must beat it on
    held-out series or we say so and pivot to the Operator timing tell.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import random
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

TELL_WINDOW_S = 20.0
THREE_SITE_MAPS = {"haven", "lotus"}
# Byte prefilter: uncompressed feeds are ~160 GB total; only lines that can
# contain a relevant event are JSON-parsed. Everything else is skipped raw.
MARKERS = (
    b"round-ended-freezetime", b"round-started-freezetime",
    b"game-started-round", b"player-used-ability", b"plantBomb",
    b"team-won-round", b"game-ended-round", b"series-started-game",
    b"player-killed-player", b"grid-started-feed",
)
RECON = ("recon", "owl-drone", "shock-dart", "haunt", "prowler", "seeker",
         "guiding-light", "trailblazer", "camera", "trapwire", "sonic-sensor",
         "alarmbot", "turret", "nano", "barrier-mesh", "trademark", "razorvine")
SMOKE = ("smoke", "cloudburst", "dark-cover", "nebula", "toxic-screen",
         "poison-cloud", "cyber-cage", "barrier-orb", "slow-orb", "wall",
         "cover", "smokescreen", "high-tide", "cove")
FLASH = ("flash", "curveball", "blindside", "fault-line", "aftershock",
         "stun", "relay-bolt", "paranoia", "dizzy", "meddle", "gravity-well")


def ability_category(slug: str) -> str:
    s = (slug or "").lower()
    if any(k in s for k in RECON):
        return "recon/info"
    if any(k in s for k in SMOKE):
        return "smoke/wall"
    if any(k in s for k in FLASH):
        return "flash/stun"
    return "other"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def parse_ts(s: str) -> float:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


@dataclass
class Cast:
    t_rel: float
    ability: str
    x: float | None
    y: float | None
    side: str  # attacker / defender / unknown


@dataclass
class Round:
    series_id: str
    game_id: str
    map_name: str
    round_idx: int
    attacker_team: str = ""
    casts: list = field(default_factory=list)
    plant_x: float | None = None
    plant_y: float | None = None
    plant_site_raw: str = ""
    plant_t_rel: float | None = None
    winner_side: str = ""
    operator_attacker: bool = False
    first_op_kill: dict | None = None  # {t_rel, x, y}
    bounds: tuple | None = None  # (minx, miny, maxx, maxy)


# ---------------------------------------------------------------- streaming
def zstd_lines(path: Path, markers: tuple | None = None):
    """Stream a .jsonl.zst file line by line; optionally byte-prefilter."""
    proc = subprocess.Popen(["zstd", "-dc", str(path)],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    assert proc.stdout is not None
    for raw in proc.stdout:
        if markers and not any(m in raw for m in markers):
            continue
        yield raw
    proc.wait()


def load_supplement(path: Path) -> dict:
    """grid_event_id -> {ability, x, y, player_id, game_id}"""
    out = {}
    if not path.exists():
        return out
    for raw in zstd_lines(path):
        try:
            c = json.loads(raw)
        except Exception:
            continue
        if not c.get("in_grid", True):
            continue
        pos = ((c.get("interpolated") or {}).get("position") or {})
        out[c.get("grid_event_id", "")] = {
            "ability": c.get("ability", ""), "x": pos.get("x"),
            "y": pos.get("y"), "player_id": c.get("player_id", ""),
            "game_id": c.get("game_id", ""),
        }
    return out


def _pos(obj) -> tuple:
    if isinstance(obj, dict):
        p = obj.get("position")
        if isinstance(p, dict) and "x" in p and "y" in p:
            return (float(p["x"]), float(p["y"]))
        for v in obj.values():
            r = _pos(v)
            if r[0] is not None:
                return r
    return (None, None)


def _find_key(obj, needle: str, depth: int = 0):
    if depth > 5 or not isinstance(obj, dict):
        return None
    for k, v in obj.items():
        if needle in k.lower() and isinstance(v, (str, int)):
            return str(v)
    for v in obj.values():
        r = _find_key(v, needle, depth + 1)
        if r:
            return r
    return None


def _bounds(game: dict):
    b = ((game.get("map") or {}).get("bounds") or {})
    try:
        if "min" in b and "max" in b:
            return (float(b["min"]["x"]), float(b["min"]["y"]),
                    float(b["max"]["x"]), float(b["max"]["y"]))
        return (float(b["minX"]), float(b["minY"]),
                float(b["maxX"]), float(b["maxY"]))
    except Exception:
        return None


def _side_norm(s: str) -> str:
    s = (s or "").lower()
    if "att" in s:
        return "attacker"
    if "def" in s:
        return "defender"
    return s or "unknown"


def parse_series(feed: Path, supplement: Path, series_id: str) -> list[Round]:
    casts_by_event = load_supplement(supplement)
    rounds: list[Round] = []
    player_team: dict[str, tuple[str, str]] = {}  # pid -> (team_name, side)
    team_side: dict[str, str] = {}
    invalid_games: set[str] = set()
    cur: Round | None = None
    t0: float | None = None
    awaiting_freeze_end = False
    round_counter: Counter = Counter()
    op_kills_seen: dict = {}
    cur_map, cur_game, cur_bounds = "", "", None

    for raw in zstd_lines(feed, MARKERS):
        try:
            env = json.loads(raw)
        except Exception:
            continue
        ts = parse_ts(env.get("occurredAt", ""))
        for ev in env.get("events", []):
            etype = ev.get("type", "")
            state = ev.get("seriesState") or {}
            games = state.get("games") or []
            game = games[-1] if games else {}
            if game:
                cur_game = str(game.get("id", cur_game))
                mname = (game.get("map") or {}).get("name")
                if mname:
                    cur_map = mname
                cur_bounds = _bounds(game) or cur_bounds
                for team in game.get("teams") or []:
                    side = _side_norm(team.get("side", ""))
                    if side in ("attacker", "defender"):
                        team_side[str(team.get("id", ""))] = side
                    for p in team.get("players") or []:
                        pid = str(p.get("id", ""))
                        old_name, old_side = player_team.get(
                            pid, ("", "unknown"))
                        player_team[pid] = (
                            team.get("name") or old_name,
                            side if side in ("attacker", "defender")
                            else old_side)

            if etype == "series-!started-game":
                gid = str((ev.get("target") or {}).get("id", "") or cur_game)
                invalid_games.add(gid)
                continue
            if etype == "grid-started-feed":
                cur, t0, awaiting_freeze_end = None, None, False
                continue
            if etype == "round-ended-freezetime" and cur is not None \
                    and awaiting_freeze_end:
                # game-started-round opened the round during freeze time
                # (audited order: started-round = freeze start, ~29s
                # freeze, then ended-freezetime); tell window starts here.
                t0, awaiting_freeze_end = ts, False
                for team in game.get("teams") or []:
                    if _side_norm(team.get("side", "")) != "attacker":
                        continue
                    if team.get("name"):
                        cur.attacker_team = team["name"]
                    for p in team.get("players") or []:
                        if "operator" in json.dumps(
                                p.get("inventory") or []).lower():
                            cur.operator_attacker = True
                continue
            if etype in ("round-ended-freezetime", "game-started-round"):
                if etype == "game-started-round" and cur is not None \
                        and t0 is not None \
                        and not (awaiting_freeze_end and ts - t0 > 120):
                    continue  # freeze-end already opened this round
                round_counter[cur_game] += 1
                att = next((n for n, s in
                            ((v[0], v[1]) for v in player_team.values())
                            if s == "attacker"), "")
                # attacker team name from game teams if present
                for team in game.get("teams") or []:
                    if _side_norm(team.get("side", "")) == "attacker":
                        att = team.get("name", att)
                cur = Round(series_id=series_id, game_id=cur_game,
                            map_name=cur_map,
                            round_idx=round_counter[cur_game],
                            attacker_team=att, bounds=cur_bounds)
                # Operator in attacker inventory at round live?
                for team in game.get("teams") or []:
                    if _side_norm(team.get("side", "")) != "attacker":
                        continue
                    for p in team.get("players") or []:
                        inv = json.dumps(p.get("inventory") or []).lower()
                        if "operator" in inv:
                            cur.operator_attacker = True
                rounds.append(cur)
                t0 = ts
                awaiting_freeze_end = etype == "game-started-round"
                continue
            if cur is None or t0 is None or awaiting_freeze_end:
                continue  # buy-phase casts are not tells
            t_rel = ts - t0
            if etype == "player-used-ability" and 0 <= t_rel <= TELL_WINDOW_S:
                actor = ev.get("actor") or {}
                astate = actor.get("state") or {}
                pid = str(actor.get("id", ""))
                sup = casts_by_event.get(ev.get("id", ""), {})
                if sup.get("player_id"):
                    pid = pid or str(sup["player_id"])
                side = _side_norm(astate.get("side", ""))
                if side not in ("attacker", "defender"):
                    _, side = player_team.get(pid, ("", "unknown"))
                ability = sup.get("ability") or (
                    ((ev.get("target") or {}).get("state") or {})
                    .get("name")) or "unknown"
                x, y = sup.get("x"), sup.get("y")
                if x is None:
                    pos = (astate.get("game") or {}).get("position") or {}
                    x, y = pos.get("x"), pos.get("y")
                cur.casts.append(Cast(t_rel=t_rel, ability=ability,
                                      x=x, y=y, side=side))
            elif etype == "player-completed-plantBomb":
                astate = (ev.get("actor") or {}).get("state") or {}
                pos = (astate.get("game") or {}).get("position") or {}
                x, y = pos.get("x"), pos.get("y")
                if x is None:
                    x, y = _pos(astate)
                cur.plant_x, cur.plant_y = x, y
                cur.plant_t_rel = t_rel
                # audited feed carries no raw plant-site label; cluster
                # labelling is used (kept defensive if a label appears)
                cur.plant_site_raw = _find_key(ev, "site") or ""
            elif etype == "player-killed-player":
                actor = ev.get("actor") or {}
                astate = actor.get("state") or {}
                wk = (astate.get("round") or {}).get("weaponKills") or {}
                op_now = wk.get("operator", 0) if isinstance(wk, dict) else 0
                key = (cur.game_id, cur.round_idx, str(actor.get("id", "")))
                is_op_kill = op_now > op_kills_seen.get(key, 0)
                if isinstance(wk, dict) and wk:
                    op_kills_seen[key] = max(op_kills_seen.get(key, 0),
                                             op_now)
                elif b"operator" in raw.lower():
                    is_op_kill = True  # fallback if weaponKills absent
                if cur.first_op_kill is None and is_op_kill:
                    side = _side_norm(astate.get("side", ""))
                    if side not in ("attacker", "defender"):
                        _, side = player_team.get(
                            str(actor.get("id", "")), ("", "unknown"))
                    if side == "attacker":
                        pos = (astate.get("game") or {}).get(
                            "position") or {}
                        cur.first_op_kill = {"t_rel": t_rel,
                                             "x": pos.get("x"),
                                             "y": pos.get("y")}
            elif etype == "team-won-round":
                actor = ev.get("actor") or {}
                cur.winner_side = team_side.get(str(actor.get("id", "")), "")
    return [r for r in rounds if r.game_id not in invalid_games and r.map_name]


# ------------------------------------------------------------------ sites
def kmeans(points: list[tuple], k: int, iters: int = 60) -> list[tuple]:
    if len(points) < k:
        return points[:]
    pts = sorted(points)
    cents = [pts[int((i + 0.5) * len(pts) / k)] for i in range(k)]
    for _ in range(iters):
        groups = defaultdict(list)
        for p in points:
            j = min(range(k), key=lambda i: (p[0] - cents[i][0]) ** 2
                    + (p[1] - cents[i][1]) ** 2)
            groups[j].append(p)
        new = [(sum(p[0] for p in groups[i]) / len(groups[i]),
                sum(p[1] for p in groups[i]) / len(groups[i]))
               if groups[i] else cents[i] for i in range(k)]
        if new == cents:
            break
        cents = new
    return sorted(cents)  # label A/B/C by centroid x (schematic order)


def load_site_anchors() -> dict:
    """Real site callout anchors (docs/site_anchors.json, generated by
    pipeline/fetch_callouts.py from valorant-api.com). {} if absent."""
    p = Path(__file__).resolve().parent.parent / "docs" / "site_anchors.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("anchors", {})
    except Exception:
        return {}


# A plant centroid further than this from every callout anchor is not
# trusted as that site (observed real distances: 8-23 m; the runner-up
# site is always >30 m away). Synthetic/demo coordinates fail this
# check and keep schematic letters, as they should.
ANCHOR_MAX_DIST_CM = 3500.0


class SiteModel:
    """Per-map plant-site clusters fitted on TRAIN plants only."""

    def __init__(self, anchors: dict | None = None):
        self.centroids: dict[str, list[tuple]] = {}
        self.raw_labels: dict[str, list[str]] = {}
        self.label_map: dict[str, dict[str, str]] = {}
        self.scale: dict[str, tuple] = {}
        self.anchors = load_site_anchors() if anchors is None else anchors
        self.calibration: dict[str, dict] = {}

    def fit(self, rounds: list[Round]):
        by_map = defaultdict(list)
        raw_by_map = defaultdict(Counter)
        for r in rounds:
            if r.plant_x is not None:
                by_map[r.map_name].append((r.plant_x, r.plant_y))
            if r.plant_site_raw:
                raw_by_map[r.map_name][r.plant_site_raw] += 1
        for m, pts in by_map.items():
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            self.scale[m] = (min(xs), min(ys), max(xs) - min(xs) or 1,
                             max(ys) - min(ys) or 1)
            k = 3 if m.lower() in THREE_SITE_MAPS else 2
            # Cluster/assign in RAW centimetres (isotropic). Normalising
            # each axis by the plant range badly distorts geometry when
            # sites line up along one axis (Haven plant y-range is ~1/7
            # of its x-range): cast zones collapsed and no C-dominant
            # pattern ever occurred. _norm is display-only now.
            self.centroids[m] = kmeans(pts, k)
        for m, c in raw_by_map.items():
            labels = [s for s, n in c.most_common() if n >= 5]
            if len(labels) >= 2:
                self.raw_labels[m] = sorted(labels)
        # Align cluster letters to raw feed labels (majority vote on train
        # plants carrying both), so a cast "toward A" means the same A as
        # a raw-labelled A plant. Without this the table still learns, but
        # the UI semantics could be inverted.
        votes: dict[str, dict[str, Counter]] = defaultdict(
            lambda: defaultdict(Counter))
        for r in rounds:
            if r.map_name in self.raw_labels and r.plant_x is not None \
                    and r.plant_site_raw in self.raw_labels[r.map_name]:
                cluster = self._cluster_letter(r.map_name, r.plant_x, r.plant_y)
                if cluster:
                    votes[r.map_name][cluster][r.plant_site_raw] += 1
        for m, per_cluster in votes.items():
            mapping, used = {}, set()
            for cluster, c in sorted(per_cluster.items(),
                                     key=lambda kv: -kv[1].most_common(1)[0][1]):
                for label, _ in c.most_common():
                    if label not in used:
                        mapping[cluster] = label
                        used.add(label)
                        break
            if len(mapping) == len(self.centroids.get(m, [])):
                self.label_map[m] = mapping
        # Calibrate cluster letters to REAL callouts. Ordering clusters
        # by centroid x is only schematic: on the real corpus it swaps
        # A/B on most maps (and reverses A/C on Haven/Lotus), which
        # leaves accuracy untouched but would send an anti-strat stack
        # to the wrong site. Match each train centroid to the nearest
        # valorant-api.com site anchor (greedy, unique, distance-gated).
        for m, cents in self.centroids.items():
            if m in self.label_map:
                continue
            anch = self.anchors.get(m.lower()) or {}
            if len(anch) != len(cents):
                continue
            pairs = sorted(
                (math.hypot(cx - ax, cy - ay), i, site)
                for i, (cx, cy) in enumerate(cents)
                for site, (ax, ay) in anch.items())
            mapping, used_i, used_s, dists = {}, set(), set(), {}
            for dist, i, site in pairs:
                if i in used_i or site in used_s:
                    continue
                mapping["ABC"[i]] = site
                dists[site] = dist
                used_i.add(i)
                used_s.add(site)
            if len(mapping) == len(cents) and \
                    max(dists.values()) <= ANCHOR_MAX_DIST_CM:
                self.label_map[m] = mapping
                self.calibration[m] = {
                    "cluster_to_site": dict(sorted(mapping.items())),
                    "anchor_distance_m": {
                        s: round(d / 100, 1) for s, d in sorted(dists.items())},
                    "max_anchor_distance_m": round(
                        max(dists.values()) / 100, 1),
                    "schematic_was_wrong": any(
                        c != s for c, s in mapping.items()),
                }

    def _norm(self, m, x, y):
        minx, miny, w, h = self.scale.get(m, (0, 0, 1, 1))
        return ((x - minx) / w, (y - miny) / h)

    def sites(self, m: str) -> list[str]:
        if m in self.raw_labels:
            return self.raw_labels[m]
        return ["A", "B", "C"][:len(self.centroids.get(m, []))] or ["A", "B"]

    def _cluster_letter(self, m: str, x, y) -> str | None:
        cents = self.centroids.get(m)
        if not cents or x is None:
            return None
        j = min(range(len(cents)),
                key=lambda i: (x - cents[i][0]) ** 2 + (y - cents[i][1]) ** 2)
        return ["A", "B", "C"][j]

    def centroid_norm(self, m: str, cent: tuple) -> list:
        """Display-only normalised centroid (plant-range scale)."""
        nx, ny = self._norm(m, cent[0], cent[1])
        return [round(nx, 3), round(ny, 3)]

    def label_point(self, m: str, x, y) -> str | None:
        cluster = self._cluster_letter(m, x, y)
        if cluster is None:
            return None
        return self.label_map.get(m, {}).get(cluster, cluster)

    def hit_site(self, r: Round) -> str | None:
        if r.map_name in self.raw_labels and r.plant_site_raw in self.raw_labels[r.map_name]:
            return r.plant_site_raw
        if r.plant_x is None:
            return None
        return self.label_point(r.map_name, r.plant_x, r.plant_y)


def tell_pattern(r: Round, sm: SiteModel, casts=None) -> tuple[str, dict]:
    """Dominant early-cast site + strength bucket, with feature detail."""
    counts = Counter()
    cats = Counter()
    first_site, first_t = None, None
    for c in sorted(r.casts if casts is None else casts,
                    key=lambda c: c.t_rel):
        if c.side != "attacker":
            continue
        site = sm.label_point(r.map_name, c.x, c.y)
        if site is None:
            continue
        counts[site] += 1
        cats[ability_category(c.ability)] += 1
        if first_site is None:
            first_site, first_t = site, c.t_rel
    n = sum(counts.values())
    if n == 0:
        return "none", {"n_casts": 0, "counts": {}, "categories": dict(cats)}
    dom, dom_n = counts.most_common(1)[0]
    share = dom_n / n
    bucket = "strong" if (dom_n >= 2 and share >= 0.6) else "weak"
    return f"{dom}-{bucket}", {
        "n_casts": n, "counts": dict(counts), "dominant": dom,
        "share": round(share, 3), "first_site": first_site,
        "first_t": round(first_t, 1) if first_t is not None else None,
        "categories": dict(cats)}


# -------------------------------------------------------------- evaluation
def split_series(rounds: list[Round], seed: int = 7, test_frac: float = 0.3):
    ids = sorted({r.series_id for r in rounds})
    rng = random.Random(seed)
    rng.shuffle(ids)
    n_test = max(1, int(len(ids) * test_frac))
    test_ids = set(ids[:n_test])
    train = [r for r in rounds if r.series_id not in test_ids]
    test = [r for r in rounds if r.series_id in test_ids]
    return train, test, test_ids


def split_series_temporal(rounds: list[Round], series_dates: dict,
                          test_frac: float = 0.3):
    """Train on the earliest series, test on the latest (by scheduled
    start). Random splits can flatter a tell if the meta drifts; this
    is the stricter, coach-realistic check."""
    ids = sorted({r.series_id for r in rounds},
                 key=lambda s: (series_dates.get(s, ""), s))
    n_test = max(1, int(len(ids) * test_frac))
    test_ids = set(ids[-n_test:])
    train = [r for r in rounds if r.series_id not in test_ids]
    test = [r for r in rounds if r.series_id in test_ids]
    return train, test, test_ids


def evaluate(rounds: list[Round], seed: int = 7,
             series_dates: dict | None = None,
             temporal: bool = False) -> dict:
    if temporal and series_dates:
        train, test, test_ids = split_series_temporal(rounds, series_dates)
    else:
        train, test, test_ids = split_series(rounds, seed)
    sm = SiteModel()
    sm.fit(train)

    def labeled(rs):
        out = []
        for r in rs:
            hit = sm.hit_site(r)
            if hit:
                pat, feat = tell_pattern(r, sm)
                out.append((r, hit, pat, feat))
        return out

    tr, te = labeled(train), labeled(test)
    # Conditional table P(hit | map, pattern), Laplace alpha=1. Per-map is
    # the headline model: cluster letters are ordered per map, so pooling
    # patterns across maps mixes different site semantics (the pooled
    # variant is still reported in `variants` for honesty).
    table: dict[tuple, Counter] = defaultdict(Counter)
    map_majority: dict[str, str] = {}
    per_map_tr = defaultdict(Counter)
    for r, hit, pat, _ in tr:
        table[(r.map_name, pat)][hit] += 1
        per_map_tr[r.map_name][hit] += 1
    for m, c in per_map_tr.items():
        map_majority[m] = c.most_common(1)[0][0]
    overall_majority = Counter(h for _, h, _, _ in tr).most_common(1)[0][0] if tr else "A"

    def predict(r, pat):
        sites = sm.sites(r.map_name)
        c = table.get((r.map_name, pat), Counter())
        probs = {s: (c.get(s, 0) + 1) / (sum(c.values()) + len(sites))
                 for s in sites}
        return max(probs, key=probs.get), probs

    rows = []
    for r, hit, pat, feat in te:
        pred, probs = predict(r, pat)
        base = map_majority.get(r.map_name, overall_majority)
        rows.append({"series": r.series_id, "map": r.map_name, "hit": hit,
                     "pred": pred, "base": base, "pattern": pat,
                     "probs": probs, "feat": feat, "round": r,
                     "plant_t": r.plant_t_rel})

    def acc(key, subset):
        return (sum(1 for x in subset if x[key] == x["hit"]),
                len(subset))

    mk, n = acc("pred", rows)
    bk, _ = acc("base", rows)
    tell_rows = [x for x in rows if x["pattern"] != "none"]
    tmk, tn = acc("pred", tell_rows)
    tbk, _ = acc("base", tell_rows)
    strong = [x for x in rows if x["pattern"].endswith("strong")]
    smk, sn = acc("pred", strong)
    sbk, _ = acc("base", strong)

    # cluster bootstrap (resample test SERIES) for lift CI
    rng = random.Random(seed + 1)
    by_series = defaultdict(list)
    for x in rows:
        by_series[x["series"]].append(x)
    sids = sorted(by_series)  # deterministic bootstrap
    lifts = []
    for _ in range(1000 if sids else 0):
        sample = [x for _ in sids for x in by_series[rng.choice(sids)]]
        if sample:
            lifts.append((sum(x["pred"] == x["hit"] for x in sample)
                          - sum(x["base"] == x["hit"] for x in sample))
                         / len(sample))
    lifts.sort()
    lift_ci = (lifts[int(0.025 * len(lifts))], lifts[int(0.975 * len(lifts))]) \
        if lifts else (0.0, 0.0)

    logloss = (-sum(math.log(max(x["probs"].get(x["hit"], 1e-9), 1e-9))
                    for x in rows) / n) if n else 0.0

    # pattern table for UI (train counts + Wilson on dominant outcome)
    patterns = []
    for (map_name, pat), c in sorted(
            table.items(), key=lambda kv: -sum(kv[1].values())):
        tot = sum(c.values())
        top, top_n = c.most_common(1)[0]
        lo, hi = wilson(top_n, tot)
        patterns.append({"map": map_name, "pattern": pat, "n": tot,
                         "dist": {s: c.get(s, 0) for s in sorted(c)},
                         "top_site": top, "top_rate": round(top_n / tot, 3),
                         "wilson95": [round(lo, 3), round(hi, 3)]})

    # top ability tells (train): ability + cast zone + timing bucket
    ability_table: dict[tuple, Counter] = defaultdict(Counter)
    for r, hit, pat, feat in tr:
        seen = set()
        for c in r.casts:
            if c.side != "attacker":
                continue
            zone = sm.label_point(r.map_name, c.x, c.y)
            if not zone:
                continue
            key = (r.map_name, c.ability, zone,
                   "0-10s" if c.t_rel <= 10 else "10-20s")
            if key in seen:
                continue
            seen.add(key)
            ability_table[key][hit] += 1
    top_tells = []
    for (m, ab, zone, tb), c in ability_table.items():
        tot = sum(c.values())
        if tot < 20:
            continue
        top, top_n = c.most_common(1)[0]
        lo, hi = wilson(top_n, tot)
        top_tells.append({"map": m, "ability": ab, "zone": zone,
                          "timing": tb, "n": tot, "hit_site": top,
                          "rate": round(top_n / tot, 3),
                          "wilson95": [round(lo, 3), round(hi, 3)],
                          "category": ability_category(ab)})
    top_tells.sort(key=lambda d: (d["wilson95"][0], d["n"]), reverse=True)

    # Operator timing pivot (held-out subset with early op kill)
    op_rows = []
    for x in rows:
        r = x["round"]
        if r.first_op_kill and r.first_op_kill["t_rel"] <= 40:
            zone = sm.label_point(r.map_name, r.first_op_kill["x"],
                                  r.first_op_kill["y"])
            if zone:
                op_rows.append((zone == x["hit"], x["base"] == x["hit"]))
    op_acc = (sum(a for a, _ in op_rows), len(op_rows))
    op_base = sum(b for _, b in op_rows)

    # Cloud9 self-scout (all rounds, descriptive): how readable is C9?
    c9 = [r for r in rounds if "cloud9" in (r.attacker_team or "").lower()]
    c9_lab = [(r, sm.hit_site(r)) for r in c9]
    c9_lab = [(r, h) for r, h in c9_lab if h]
    c9_readable = 0
    c9_with_tell = 0
    for r, h in c9_lab:
        pat, feat = tell_pattern(r, sm)
        if pat != "none":
            c9_with_tell += 1
            if feat.get("dominant") == h:
                c9_readable += 1

    per_map = {}
    for m in sorted({r.map_name for r in rounds}):
        mr = [r for r in rounds if r.map_name == m]
        mt = [x for x in rows if x["map"] == m]
        per_map[m] = {
            "rounds": len(mr), "games": len({(r.series_id, r.game_id) for r in mr}),
            "planted": sum(1 for r in mr if r.plant_x is not None),
            "test_n": len(mt),
            "test_correct": sum(x["pred"] == x["hit"] for x in mt),
            "test_baseline_correct": sum(x["base"] == x["hit"] for x in mt),
            "test_acc": round(sum(x["pred"] == x["hit"] for x in mt) / len(mt), 3) if mt else None,
            "test_base_acc": round(sum(x["base"] == x["hit"] for x in mt) / len(mt), 3) if mt else None,
            "sites": sm.sites(m),
            # centroids reordered to match sites[] order (label alignment)
            "centroids_norm": [
                sm.centroid_norm(m, cent) for cent in (
                    [sm.centroids[m][["A", "B", "C"].index(cluster)]
                     for cluster in sorted(
                         sm.label_map.get(m, {}),
                         key=lambda c: sm.sites(m).index(
                             sm.label_map[m][c]))]
                    if m in sm.label_map and sm.centroids.get(m)
                    else sm.centroids.get(m, []))],
        }

    def block(k, nn, bk_):
        lo, hi = wilson(k, nn)
        return {"n": nn, "correct": k,
                "acc": round(k / nn, 4) if nn else None,
                "wilson95": [round(lo, 3), round(hi, 3)],
                "baseline_correct": bk_,
                "baseline_acc": round(bk_ / nn, 4) if nn else None,
                "lift_pp": round(100 * (k - bk_) / nn, 2) if nn else None}

    def strata(predicate_by_label):
        return {label: block(*acc("pred", sub), acc("base", sub)[0])
                for label, sub in predicate_by_label}

    # Round-phase strata (pistol/half from round index; buy type is not
    # in the parsed features, so Operator presence is reported as its
    # own economy-adjacent stratum, never relabelled as buy type).
    by_round_phase = strata((
        ("pistol_rounds_1_13", [x for x in rows
                                if x["round"].round_idx in (1, 13)]),
        ("first_half_non_pistol", [x for x in rows
                                   if 2 <= x["round"].round_idx <= 12]),
        ("second_half_non_pistol", [x for x in rows
                                    if 14 <= x["round"].round_idx <= 24]),
        ("overtime_25_plus", [x for x in rows
                              if x["round"].round_idx >= 25]),
    ))
    by_operator = strata((
        ("attacker_operator_present", [x for x in rows
                                       if x["round"].operator_attacker]),
        ("no_attacker_operator", [x for x in rows
                                  if not x["round"].operator_attacker]),
    ))

    # Probability calibration: promised P(predicted site) vs happened.
    calibration = []
    for lo_b, hi_b in ((0.3, 0.45), (0.45, 0.55), (0.55, 0.65),
                       (0.65, 0.75), (0.75, 1.01)):
        sub = [x for x in rows
               if lo_b <= x["probs"].get(x["pred"], 0) < hi_b]
        if sub:
            calibration.append({
                "bin": f"{lo_b:.2f}-{min(hi_b, 1.0):.2f}",
                "mean_promised": round(
                    sum(x["probs"][x["pred"]] for x in sub) / len(sub), 3),
                "actual_rate": round(
                    sum(x["pred"] == x["hit"] for x in sub) / len(sub), 3),
                "n": len(sub)})

    # Per-team readability (descriptive, all rounds): how often the
    # dominant early tell already equals the plant site.
    team_stats: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in rounds:
        hit = sm.hit_site(r)
        if not hit or not r.attacker_team:
            continue
        pat, feat = tell_pattern(r, sm)
        if pat == "none":
            continue
        team_stats[r.attacker_team][1] += 1
        if feat.get("dominant") == hit:
            team_stats[r.attacker_team][0] += 1
    team_readability = []
    for team, (k, nn) in team_stats.items():
        if nn < 80:
            continue
        lo, hi = wilson(k, nn)
        team_readability.append({
            "team": team, "readable": k, "n": nn,
            "readable_rate": round(k / nn, 3),
            "wilson95": [round(lo, 3), round(hi, 3)]})
    team_readability.sort(key=lambda d: -d["readable_rate"])

    return {
        "meta": {
            "rounds_total": len(rounds),
            "series_total": len({r.series_id for r in rounds}),
            "games_total": len({(r.series_id, r.game_id) for r in rounds}),
            "maps": sorted({r.map_name for r in rounds}),
            "planted_rounds": sum(1 for r in rounds if r.plant_x is not None),
            "train_series": len({r.series_id for r in train}),
            "test_series": len(test_ids),
            "split": ("temporal by series: train earliest 70%, test latest 30%"
                      if temporal else "by series (match), 70/30, seed 7"),
            "tell_window_s": TELL_WINDOW_S,
            "label": "plant site (raw feed label if present, else train-fitted plant cluster)",
        },
        "held_out": {
            "all_planted": block(mk, n, bk),
            "with_tell": block(tmk, tn, tbk),
            "strong_tell": block(smk, sn, sbk),
            "lift_bootstrap95_pp": [round(100 * lift_ci[0], 2),
                                    round(100 * lift_ci[1], 2)],
            "log_loss": round(logloss, 4),
            # Honesty stratification: the tell is strongest on fast
            # executes; slow/default rounds rotate away from it.
            "by_plant_time": {
                label: block(*acc("pred", sub), acc("base", sub)[0])
                for label, sub in (
                    ("plant<35s", [x for x in rows
                                   if x["plant_t"] is not None
                                   and x["plant_t"] < 35]),
                    ("plant35-60s", [x for x in rows
                                     if x["plant_t"] is not None
                                     and 35 <= x["plant_t"] < 60]),
                    ("plant>=60s", [x for x in rows
                                    if x["plant_t"] is not None
                                    and x["plant_t"] >= 60]),
                )},
            "by_round_phase": by_round_phase,
            "by_operator": by_operator,
            "calibration": calibration,
        },
        "team_readability": team_readability[:12],
        "site_calibration": sm.calibration,
        "patterns": patterns,
        "top_tells": top_tells[:25],
        "operator_pivot": {
            "subset": "held-out planted rounds, attacker Operator kill <=40s with position",
            "n": op_acc[1], "zone_predicts_hit": op_acc[0],
            "acc": round(op_acc[0] / op_acc[1], 3) if op_acc[1] else None,
            "baseline_acc_same_subset": round(op_base / op_acc[1], 3) if op_acc[1] else None,
        },
        "cloud9_self_scout": {
            "attacker_rounds_planted": len(c9_lab),
            "with_tell": c9_with_tell,
            "dominant_tell_equals_hit": c9_readable,
            "readable_rate": round(c9_readable / c9_with_tell, 3) if c9_with_tell else None,
        },
        "per_map": per_map,
        "variants": evaluate_variants(rounds, seed),
    }


def evaluate_variants(rounds: list[Round], seed: int = 7) -> dict:
    """Predeclared tell variants on the SAME held-out split.

    Reported all together (no silent cherry-picking): if the headline
    all-map pattern fails, these show whether a per-map table, a shorter
    window, first-cast, or recon/smoke-only casts rescue the concept.
    """
    train, test, _ = split_series(rounds, seed)
    sm = SiteModel()
    sm.fit(train)

    def pat_all(r):
        return tell_pattern(r, sm)[0]

    def pat_first(r):
        _, feat = tell_pattern(r, sm)
        return feat.get("first_site") or "none"

    def pat_dom(r):
        _, feat = tell_pattern(r, sm)
        return feat.get("dominant") or "none"

    def pat_10s(r):
        return tell_pattern(r, sm, [c for c in r.casts if c.t_rel <= 10])[0]

    def pat_recon_smoke(r):
        return tell_pattern(r, sm, [c for c in r.casts if ability_category(
            c.ability) in ("recon/info", "smoke/wall")])[0]

    variants = {
        "all_map_pattern": (pat_all, False),
        "per_map_pattern": (pat_all, True),
        "per_map_first_cast_site": (pat_first, True),
        "per_map_dominant_site": (pat_dom, True),
        "per_map_pattern_0_10s": (pat_10s, True),
        "per_map_pattern_recon_smoke": (pat_recon_smoke, True),
    }
    labeled = {}
    for name, rs in (("train", train), ("test", test)):
        labeled[name] = [(r, sm.hit_site(r)) for r in rs]
        labeled[name] = [(r, h) for r, h in labeled[name] if h]
    per_map_tr = defaultdict(Counter)
    for r, hit in labeled["train"]:
        per_map_tr[r.map_name][hit] += 1
    majority = {m: c.most_common(1)[0][0] for m, c in per_map_tr.items()}
    overall = Counter(h for _, h in labeled["train"]).most_common(1)[0][0]

    out = {}
    for name, (fn, per_map) in variants.items():
        table: dict = defaultdict(Counter)
        for r, hit in labeled["train"]:
            key = (r.map_name, fn(r)) if per_map else fn(r)
            table[key][hit] += 1
        rows = []
        for r, hit in labeled["test"]:
            key = (r.map_name, fn(r)) if per_map else fn(r)
            c = table.get(key, Counter())
            sites = sm.sites(r.map_name)
            probs = {s: (c.get(s, 0) + 1) / (sum(c.values()) + len(sites))
                     for s in sites}
            rows.append((r.series_id, max(probs, key=probs.get) == hit,
                         majority.get(r.map_name, overall) == hit))
        n = len(rows)
        mk = sum(a for _, a, _ in rows)
        bk = sum(b for _, _, b in rows)
        rng = random.Random(seed + 1)
        by_series = defaultdict(list)
        for row in rows:
            by_series[row[0]].append(row)
        sids = sorted(by_series)  # deterministic bootstrap
        lifts = []
        for _ in range(1000 if sids else 0):
            sample = [x for _ in sids for x in by_series[rng.choice(sids)]]
            lifts.append((sum(a for _, a, _ in sample)
                          - sum(b for _, _, b in sample)) / len(sample))
        lifts.sort()
        lo, hi = wilson(mk, n)
        out[name] = {
            "n": n, "correct": mk, "baseline_correct": bk,
            "acc": round(mk / n, 4) if n else None,
            "wilson95": [round(lo, 3), round(hi, 3)],
            "baseline_acc": round(bk / n, 4) if n else None,
            "lift_pp": round(100 * (mk - bk) / n, 2) if n else None,
            "lift_bootstrap95_pp": [
                round(100 * lifts[int(0.025 * len(lifts))], 2),
                round(100 * lifts[int(0.975 * len(lifts))], 2)] if lifts else None,
        }
    return out


# ------------------------------------------------------------------ audit
def audit(data_dir: Path, limit: int = 3) -> dict:
    """Schema audit: event-type counts + key paths. No raw records printed."""
    series = [r for r in read_series_index(data_dir)
              if (data_dir / r["file"]).exists()][:limit]
    type_counts: Counter = Counter()
    key_paths: dict[str, set] = defaultdict(set)

    def walk(obj, prefix, out, depth=0):
        if depth > 3 or len(out) > 80:
            return
        if isinstance(obj, dict):
            for k, v in obj.items():
                out.add(f"{prefix}.{k}")
                walk(v, f"{prefix}.{k}", out, depth + 1)
        elif isinstance(obj, list) and obj:
            walk(obj[0], prefix + "[]", out, depth + 1)

    for row in series:
        feed = data_dir / row["file"]
        seen_types = set()
        for raw in zstd_lines(feed, MARKERS):
            try:
                env = json.loads(raw)
            except Exception:
                continue
            for ev in env.get("events", []):
                t = ev.get("type", "")
                type_counts[t] += 1
                if t not in seen_types:
                    seen_types.add(t)
                    walk(ev, t, key_paths[t])
        sup = data_dir / row.get("ability_supplement", "")
        if sup.exists():
            for raw in zstd_lines(sup):
                c = json.loads(raw)
                walk(c, "supplement", key_paths["supplement"])
                break
    return {"series_audited": [r["series_id"] for r in series],
            "filtered_event_counts": dict(type_counts.most_common()),
            "key_paths": {k: sorted(v) for k, v in sorted(key_paths.items())}}


def read_series_index(data_dir: Path) -> list[dict]:
    idx = data_dir / "val" / "series.csv"
    if not idx.exists():
        raise SystemExit(
            f"Missing {idx}. Sparse-checkout the data first:\n"
            f"  cd {data_dir} && git sparse-checkout set val "
            "val-ability-supplements meta")
    with open(idx, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def select_series(rows: list[dict], limit: int, seed: int) -> list[dict]:
    c9 = [r for r in rows if "cloud9" in r.get("teams", "").lower()]
    rest = [r for r in rows if r not in c9]
    random.Random(seed).shuffle(rest)
    picked = c9 + rest[:max(0, limit - len(c9))]
    return picked[:limit] if limit else rows


# ------------------------------------------------------- synthetic (dev UI)
def synthetic_rounds(n_series: int = 120, seed: int = 3) -> list[Round]:
    """Clearly-labelled synthetic rounds ONLY to develop/test UI+metrics.
    Signal is planted by construction; never present as GRID results."""
    rng = random.Random(seed)
    maps = {"Ascent": [("A", 0.18, 0.75), ("B", 0.82, 0.25)],
            "Haven": [("A", 0.15, 0.8), ("B", 0.5, 0.5), ("C", 0.85, 0.2)],
            "Lotus": [("A", 0.15, 0.75), ("B", 0.5, 0.45), ("C", 0.85, 0.25)],
            "Bind": [("A", 0.2, 0.7), ("B", 0.8, 0.3)]}
    abilities = ["recon-bolt", "smokescreen", "owl-drone", "curveball",
                 "toxic-screen", "shock-dart", "dark-cover", "haunt"]
    rounds = []
    for s in range(n_series):
        m = rng.choice(list(maps))
        sites = maps[m]
        for rnd in range(1, 21):
            hit = rng.choices(sites, weights=[0.55, 0.45] if len(sites) == 2
                              else [0.4, 0.25, 0.35])[0]
            r = Round(series_id=f"synthetic-{s}", game_id="g1", map_name=m,
                      round_idx=rnd,
                      attacker_team="Cloud9" if s % 9 == 0 else "Opponent")
            if rng.random() < 0.62:  # planted
                r.plant_x = hit[1] * 10000 + rng.gauss(0, 250)
                r.plant_y = hit[2] * 10000 + rng.gauss(0, 250)
            for _ in range(rng.randint(0, 4)):
                zone = hit if rng.random() < 0.68 else rng.choice(sites)
                r.casts.append(Cast(
                    t_rel=rng.uniform(1, 19), ability=rng.choice(abilities),
                    x=zone[1] * 10000 + rng.gauss(0, 900),
                    y=zone[2] * 10000 + rng.gauss(0, 900), side="attacker"))
            r.operator_attacker = rng.random() < 0.3
            if r.operator_attacker and rng.random() < 0.35:
                zone = hit if rng.random() < 0.6 else rng.choice(sites)
                r.first_op_kill = {"t_rel": rng.uniform(8, 38),
                                   "x": zone[1] * 10000, "y": zone[2] * 10000}
            rounds.append(r)
    return rounds


def multi_seed_lift(rounds: list[Round], seeds=range(1, 11)) -> dict:
    """Headline-variant lift across split seeds (robustness, not tuning)."""
    lifts, accs = [], []
    for seed in seeds:
        v = evaluate_variants(rounds, seed=seed)["per_map_pattern"]
        lifts.append(v["lift_pp"])
        accs.append(v["acc"])
    return {"seeds": list(seeds), "lift_pp_by_seed": lifts,
            "lift_pp_mean": round(sum(lifts) / len(lifts), 2),
            "lift_pp_min": min(lifts), "lift_pp_max": max(lifts),
            "acc_mean": round(sum(accs) / len(accs), 4)}


def _parse_job(job):
    feed, sup, series_id = job
    return series_id, parse_series(Path(feed), Path(sup), series_id)


def diagnostics(rounds: list[Round]) -> dict:
    """Aggregate-only parse-quality counters (no raw records)."""
    casts = [c for r in rounds for c in r.casts]
    return {
        "rounds": len(rounds),
        "rounds_attacker_team_known": sum(1 for r in rounds if r.attacker_team),
        "rounds_with_plant_pos": sum(1 for r in rounds if r.plant_x is not None),
        "rounds_with_plant_raw_label": sum(1 for r in rounds if r.plant_site_raw),
        "plant_raw_labels": dict(Counter(
            r.plant_site_raw for r in rounds if r.plant_site_raw).most_common(10)),
        "casts_0_20s": len(casts),
        "casts_by_side": dict(Counter(c.side for c in casts)),
        "casts_with_pos": sum(1 for c in casts if c.x is not None),
        "casts_attacker_with_pos": sum(
            1 for c in casts if c.side == "attacker" and c.x is not None),
        "rounds_attacker_operator": sum(1 for r in rounds if r.operator_attacker),
        "rounds_first_op_kill": sum(1 for r in rounds if r.first_op_kill),
        "rounds_by_map": dict(Counter(r.map_name for r in rounds).most_common()),
    }


def _sort_rounds(rounds):
    # Parallel parsing returns series out of order; sort so every
    # downstream number (incl. bootstrap CIs) is reproducible.
    rounds.sort(key=lambda r: (r.series_id, r.game_id, r.round_idx))
    return rounds


def _temporal_block(rounds, dates):
    """Trimmed temporal-split result for the UI (meta + held-out)."""
    if not dates:
        return None
    res = evaluate(rounds, series_dates=dates, temporal=True)
    return {"meta": res["meta"], "held_out": res["held_out"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", default=os.environ.get(
        "STL_DATA_DIR",
        str(Path(__file__).resolve().parent.parent.parent / "cloud9-grid-data")))
    ap.add_argument("--limit-series", type=int, default=240,
                    help="deterministic sample (all Cloud9 series forced in); 0 = all")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--jobs", type=int, default=4,
                    help="parallel series parsers (streaming, low memory)")
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--synthetic-demo", action="store_true",
                    help="UI/dev only: labelled synthetic aggregates")
    ap.add_argument("--cache", default="",
                    help="scratch pickle of parsed rounds OUTSIDE the repo "
                         "(e.g. /tmp/first20-rounds.pkl); delete after use")
    ap.add_argument("--out", default="derived/aggregates.json")
    ap.add_argument("--ui-out", default="ui/data.json")
    args = ap.parse_args()
    root = Path(__file__).resolve().parent.parent

    if args.synthetic_demo:
        result = evaluate(synthetic_rounds())
        result["synthetic"] = True
        result["meta"]["source"] = "SYNTHETIC demo data (UI development only — not GRID)"
    elif args.audit:
        result = audit(Path(args.data_dir))
        print(json.dumps(result, indent=2))
        return
    else:
        data_dir = Path(args.data_dir)
        index = read_series_index(data_dir)
        dates = {r["series_id"]: r.get("scheduled_start", "")
                 for r in index}
        rows = select_series(index, args.limit_series, args.seed)
        cache = Path(args.cache) if args.cache else None
        if cache and root in cache.resolve().parents:
            raise SystemExit("--cache must be outside the repo (raw-derived "
                             "per-round features are never committed)")
        if cache and cache.exists():
            import pickle
            rounds = _sort_rounds(pickle.loads(cache.read_bytes()))
            print(f"loaded {len(rounds)} cached rounds from {cache}",
                  file=sys.stderr)
            result = evaluate(rounds, seed=args.seed, series_dates=dates)
            result["temporal"] = _temporal_block(rounds, dates)
            result["synthetic"] = False
            result["meta"]["source"] = "GRID starter (derived aggregates only)"
            result["meta"]["series_sampled"] = len(rows)
            result["diagnostics"] = diagnostics(rounds)
            result["multi_seed"] = multi_seed_lift(rounds)
            for rel in (args.out, args.ui_out):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(result, indent=2), encoding="utf-8")
                print(f"wrote {p} ({p.stat().st_size} bytes)")
            print(json.dumps({"meta": result["meta"],
                              "held_out": result["held_out"],
                              "variants": result["variants"],
                              "operator_pivot": result["operator_pivot"],
                              "cloud9_self_scout":
                                  result["cloud9_self_scout"],
                              "diagnostics": result["diagnostics"]},
                             indent=2))
            return
        jobs = []
        for row in rows:
            feed = data_dir / row["file"]
            sup = data_dir / row.get("ability_supplement", "")
            if not feed.exists():
                print(f"missing {feed} (sparse checkout?)", file=sys.stderr)
                continue
            jobs.append((str(feed), str(sup), row["series_id"]))
        rounds: list[Round] = []
        if args.jobs > 1 and len(jobs) > 1:
            import multiprocessing as mp
            with mp.Pool(min(args.jobs, len(jobs))) as pool:
                for i, (sid, got) in enumerate(
                        pool.imap_unordered(_parse_job, jobs), 1):
                    rounds.extend(got)
                    print(f"[{i}/{len(jobs)}] series {sid}: "
                          f"{len(got)} rounds", file=sys.stderr, flush=True)
        else:
            for i, job in enumerate(jobs, 1):
                sid, got = _parse_job(job)
                rounds.extend(got)
                print(f"[{i}/{len(jobs)}] series {sid}: "
                      f"{len(got)} rounds", file=sys.stderr, flush=True)
        if not rounds:
            raise SystemExit("No rounds parsed — run --audit and check schema.")
        if cache:
            import pickle
            cache.write_bytes(pickle.dumps(rounds))
            print(f"cached {len(rounds)} rounds to {cache} (scratch only)",
                  file=sys.stderr)
        _sort_rounds(rounds)
        result = evaluate(rounds, seed=args.seed, series_dates=dates)
        result["temporal"] = _temporal_block(rounds, dates)
        result["synthetic"] = False
        result["meta"]["source"] = "GRID starter (derived aggregates only)"
        result["meta"]["series_sampled"] = len(rows)
        result["diagnostics"] = diagnostics(rounds)
        result["multi_seed"] = multi_seed_lift(rounds)

    for rel in (args.out, args.ui_out):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"wrote {p} ({p.stat().st_size} bytes)")
    print(json.dumps({"meta": result["meta"],
                      "held_out": result["held_out"],
                      "variants": result.get("variants"),
                      "operator_pivot": result["operator_pivot"],
                      "cloud9_self_scout": result["cloud9_self_scout"],
                      "diagnostics": result.get("diagnostics")},
                     indent=2))


if __name__ == "__main__":
    main()
