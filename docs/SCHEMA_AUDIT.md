# GRID starter schema audit (README 2026-12-27; live audit 2026-12-28)

Source: `cloud9esports/stl-hackathon-2026-grid-starter`, cloned OUTSIDE
this repo (`../cloud9-grid-data`, sparse/selective checkout of the
240-series sample). Live `--audit` ran 2026-12-28 after explicit user
approval to process the GRID starter for FIRST20. Aggregates/key paths
only below — no raw records.

## Live audit findings (2026-12-28)
- Index verified: 857 VAL series, 2,081 VAL games in `meta/games.csv`,
  28 series involve Cloud9. Maps (games): haven 419, lotus 338,
  split 233, ascent 190, pearl 182, bind 140, sunset 140, icebox 119,
  fracture 94, corrode 86, breeze 81, abyss 56. `session_valid` false
  on 98/2,081 VAL game rows.
- Round marker order (audited series): `game-started-round` coincides
  with `round-started-freezetime`; freeze ≈29s; then
  `round-ended-freezetime`. Tell window therefore starts at freeze-end;
  buy-phase casts during freeze are excluded.
- `actor.state.side` is directly `attacker`/`defender` on ability and
  kill events (primary side source; team-state join is fallback).
  Team `side` values: attacker/defender/none; partial states may omit
  side/name/inventory, so joins must not overwrite known values.
- No raw plant-site label exists in the feed. Plant position is
  `actor.state.game.position` (present on all audited plants); site
  labels come from train-fitted plant clusters.
- Ability slug: supplement `ability`, also feed
  `target.state.name`. Supplement cast position present for all
  audited 0–20s casts.
- Inventory shape: `inventory.items[]`; Operator detection by item
  name substring. Kill weapon: `actor.state.round.weaponKills` is a
  weapon-slug→count dict; an Operator kill is an increment of its
  `operator` count for that player in that round.
- Map names in feed are lowercase (`lotus`, `fracture`, …);
  `map.bounds` is `{min:{x,y}, max:{x,y}}`.

## Corpus
- VALORANT: 857 series files, 2,081 games; 856 ability supplements.
- Full repo ~1.4 GB compressed; VALORANT ~160 GB uncompressed, single
  series up to ~1 GB. Streaming + byte prefilter is mandatory.
- Coverage: VCT Americas, Masters Toronto, Game Changers (NA/BR/LATAM/
  EMEA/JPN/KR/Pacific/SEA/Oceania + Championship), 2025–2026 seasons.
- Cloud9 appears as `Cloud9` (VCT Americas) and `Cloud9 GC`.

## Layout
- `val/series.csv` — series_id, event, stage, scheduled_start, teams,
  file, ability_supplement.
- `val/events_{seriesId}_grid.jsonl.zst` — one GRID series per file.
- `val-ability-supplements/{seriesId}.jsonl.zst` — cast position/aim.
- `meta/{tournaments,teams,players,characters,games,rosters}.csv` —
  IDs unique per title (`val`/`lol`); games.csv carries map, sides,
  scores, `session`, `session_valid`.

## Feed envelope
`{id, correlationId, occurredAt, seriesId, sequenceNumber, events[]}`;
event `{id, type, actor, action, target, seriesState, seriesStateDelta,
includesFullState}`; `type == {actor.type}-{action}-{target.type}`;
`!` action reverses an earlier event (e.g. `series-!started-game`).
`seriesState` is complete only when `includesFullState` is true (series/
map/round starts & ends, freeze time, plants); otherwise partial — merge
by ID, never treat missing as deleted. Positions are `{x,y}` centimetres;
each game has `map.bounds`.

Relevant event types for FIRST20: `round-ended-freezetime` (round live,
t0), `game-started-round`, `player-used-ability`, `player-completed-
plantBomb`, `player-killed-player`, `team-won-round`,
`series-!started-game` (rollback), `grid-started-feed` (session reset).

## Ability supplement
One JSON per cast: `{series_id, game_id, grid_event_id, in_grid,
occurred_at, player_id, ability (slug), slot, interpolated{position{x,y,z},
view, velocity, weight}, frame_before, frame_after, quality,
charges_consumed}`. Joins to feed `events[].id`. GRID gives cast
position + aim, not landing location. VCT Americas 2025 positions are
1 Hz (else ~5 Hz); quality flags cover interpolation gaps.

## Caveats baked into the pipeline
- Abandoned/restarted maps stay in-stream then roll back via
  `series-!started-game` → drop those game IDs.
- 3 files contain two feed sessions (sequence restarts) → reset state.
- 58 series end `valid:false` (40 VAL) → check `session_valid`.
- Series `2855902` invalidated, no supplement/games rows.
- Team names can repeat/change → join on IDs where available.
- Buy-phase casts (`in_grid:false` supplement rows) are not tells.

## Verified in live --audit (2026-12-28)
All items above. Remaining unknowns are coverage questions answered by
the pipeline diagnostics on the 240-series run (cast side/position
coverage, plant coverage, Operator inventory presence at freeze-end),
reported in STATUS.md.
