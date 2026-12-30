# JetBrains tooling evidence — FIRST20

Run on 2026-12-28, before submission.

## IDE and licence route
- **WebStorm 2026.3.2** (build WS-263.9005.87), official download,
  SHA-256 verified. Same anonymous 30-day trial as our Category 3
  entry (activated 2026-12-28, valid through 2027-01-26; trial terms
  allow commercial use). No JetBrains account or login was used, and
  no GRID data was touched by the IDE — the data clone lives outside
  this repo and was never opened in it.

## What was actually done in the IDE
1. Project opened in the WebStorm GUI; IDE-generated shared `.idea/`
   settings are in the repo (`.idea/.gitignore`, `cloud9-scouting.iml`,
   `modules.xml`, `vcs.xml`). Personal `workspace.xml` is gitignored.
2. Screenshot: `docs/webstorm-first20.png` (trial badge visible).
3. **Code inspections** via CLI (`inspect.sh`, Project Default
   profile, JSON): 57 problems, triaged below.
4. **Formatter** via CLI (`format.sh -allowDefaults`) over
   `ui/index.html` (now 397 lines, readable). The Python pipeline is
   outside WebStorm's language scope; it is covered by its own tests.
5. Re-verified after formatting: `python3 pipeline/test_first20.py`
   → 3/3 tests passed at that time (suite later grew; see STATUS.md for
   the current count). UI behaviour unchanged (layout only).

## Inspection triage (honest)
- One real fix: the Map `<select>` had a visual label with no `for`
  association (`HtmlFormInputWithoutLabel`) — now `<label for="map">`.
- 32 "unresolved variable" notes (`per_map`, `held_out`, `patterns`,
  …): fields of the `ui/data.json` aggregates object, resolved at
  runtime from JSON the static analysis does not model. Expected.
- CSS notes (unknown element/pseudo-selector artefacts, float px,
  unused selectors): reviewed; selectors are used by JS-rendered
  markup or are harmless. Left as-is rather than churned.
- "Duplicated jQuery selector": false positive — no jQuery in the
  project; `$` is a local helper.
- Grazie spelling-style notes (British vs American suffixes) in docs:
  cosmetic, left as-is.

No finding indicated a runtime or data bug. The statistical claims in
the README rest on the held-out evaluation in `STATUS.md`, not on IDE
output.
