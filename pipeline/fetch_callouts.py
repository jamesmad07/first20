#!/usr/bin/env python3
"""Fetch public map callouts (valorant-api.com) and derive site anchors.

The GRID feed carries plant positions but no site label, so FIRST20
clusters plant positions per map. Cluster letters ordered by centroid x
are only schematic until checked against real callouts. This script
pulls the community valorant-api.com map list (public, no auth; the
same source competitor SHIFT credits), keeps ONLY the mean world
coordinate of callouts whose superRegionName is a site (A/B/C), and
writes that small calibration table to docs/site_anchors.json.
No GRID data is involved; callout names/coords are game metadata.

Usage: python3 pipeline/fetch_callouts.py
"""
from __future__ import annotations

import json
import urllib.request
from collections import defaultdict
from pathlib import Path

URL = "https://valorant-api.com/v1/maps"
OUT = Path(__file__).resolve().parent.parent / "docs" / "site_anchors.json"
SITES = {"A", "B", "C"}


def main() -> None:
    req = urllib.request.Request(URL, headers={"User-Agent": "FIRST20-calibration/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    anchors: dict[str, dict[str, list[float]]] = {}
    for m in payload.get("data", []):
        name = (m.get("displayName") or "").lower()
        callouts = m.get("callouts") or []
        if not name or not callouts:
            continue
        by_site: dict[str, list[tuple[float, float]]] = defaultdict(list)
        for c in callouts:
            site = (c.get("superRegionName") or "").strip().upper()
            loc = c.get("location") or {}
            if site in SITES and "x" in loc and "y" in loc:
                by_site[site].append((float(loc["x"]), float(loc["y"])))
        # Keep only real 2/3-site competitive maps.
        if len(by_site) >= 2:
            anchors[name] = {
                s: [round(sum(p[0] for p in pts) / len(pts), 1),
                    round(sum(p[1] for p in pts) / len(pts), 1)]
                for s, pts in sorted(by_site.items())
            }
    OUT.write_text(json.dumps({
        "source": "valorant-api.com /v1/maps callouts (community API, game metadata)",
        "method": "mean world coordinate of callouts with superRegionName in {A,B,C}",
        "anchors": anchors,
    }, indent=1) + "\n")
    print(f"wrote {OUT} maps={sorted(anchors)}")


if __name__ == "__main__":
    main()
