# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project purpose

`brefcomp` scrapes Baseball Reference team-season pages (e.g. `https://www.baseball-reference.com/teams/PHI/2026.shtml`) and produces scatter plots comparing **total batting (position player) WAR** against **total pitching WAR** for one or more teams across one or more seasons.

## CLI contract

The script accepts:
- `--teams`: single team code, comma-separated list, or omitted (default: all 30 current MLB teams).
- `--years`: single year, range like `2020-2026`, or omitted (default: current year).
- `--mode`: `separate` (one dot per team-year) or `averaged` (one dot per team, averaging across the year range). Default: `separate`.
- `--output-dir`: defaults to `./output/`.
- `--verbose` / `-v`: enable verbose logging. Off by default.

Output filename convention: `output/{YYYY-MM-DD}_{teams-slug}_{years-slug}_{mode}.png`
- Example: `output/2026-08-10_PHI-NYY_2024-2026_separate.png`
- Example: `output/2026-08-10_all_2026_separate.png`
- `teams-slug` = dash-joined team codes, or `all` when defaulted.
- `years-slug` = single year or `START-END`.

## Implementation outline

### 1. Data acquisition (`brefcomp/data.py`)
- **Primary path: `pybaseball.bwar_bat(return_all=True)` and `pybaseball.bwar_pitch(return_all=True)`.** These download BR's `war_daily_bat.txt` / `war_daily_pitch.txt` CSVs — one download covers every season in history. Player-level bWAR with columns including `team_ID`, `year_ID`, `WAR`. This is bWAR (not the fWAR that `pybaseball.team_batting` / `team_pitching` return, which come from FanGraphs).
- **Fallback path: direct scrape + local cache.** Used only when the CSVs are missing a requested (team, year) — e.g. mid-season 2026 before BR refreshes the CSVs. GET `https://www.baseball-reference.com/teams/{CODE}/{YEAR}.shtml` with a browser-like User-Agent, cache raw HTML under `cache/html/{CODE}_{YEAR}.html`, sleep 3s between requests. Parse `#players_standard_batting` and `#players_standard_pitching` and sum the `WAR` column (tables on current BR pages are not comment-wrapped, so no un-comment step needed — but check if BR ever changes that).
- Return a normalized DataFrame: `team_code, year, batting_war, pitching_war`.

### 2. WAR aggregation rule
- Primary path: group the CSV rows by `(team_ID, year_ID)` and sum `WAR`. Traded-mid-season players appear once per team stint, so this correctly attributes their WAR to each team.
- Fallback path (HTML): sum the `WAR` column of `#players_standard_batting` for batting and `#players_standard_pitching` for pitching, skipping BR's periodic in-body header rows.
- Take the column sum as reported — do NOT subtract pitcher batting contributions.
- Modern → historical team-code translation happens in `data.py` via `teams.resolve_code(code, year)` before the CSV filter or the HTML fetch.

### 3. Team handling (`brefcomp/teams.py`)
- Hard-code the 30 current MLB franchise codes (as of 2026).
- Provide a historical alias map (`MON -> WSN`, `FLA -> MIA`, `ANA -> LAA`, `TBD -> TBR`, `CAL -> ANA/LAA`, etc.) and **emit a warning** (not an error) when a requested year predates a rename. Do the request against the historically correct code for that year.
- Team primary colors and logo image URLs live in a table here — used by the plotting layer.

### 4. Plotting (`brefcomp/plot.py`)
- `matplotlib` scatter, x = batting WAR, y = pitching WAR.
- Each dot uses the team's primary color.
- Overlay the team logo at the dot position (`matplotlib.offsetbox.OffsetImage` + `AnnotationBbox`). Cache downloaded logos under `cache/logos/{CODE}.png`.
- In `separate` mode: one dot per team-year; annotate with team code + year if the plot has ≤30 dots, otherwise just team code.
- In `averaged` mode: one dot per team; label with team code only.
- Title reflects the year range and mode. Save as PNG at 150 dpi.

### 5. Logging
- Use the `logging` module, configured once in the entry point.
- **Default (INFO)**: log every major step — "resolving team list", "fetching {CODE} {YEAR}", "cache hit/miss", "aggregating WARs", "writing plot to {path}". These should always appear so the user can see progress.
- **`--verbose` (DEBUG)**: additionally log per-request URLs, sleep durations, parsed table shapes, raw WAR sums per player group, historical-code remapping decisions, and logo download/cache activity.
- Format: `%(asctime)s %(levelname)s %(name)s: %(message)s`. Send to stderr so stdout stays clean for the final output path.

### 6. Entry point (`brefcomp/__main__.py` or `brefcomp.py`)
- Parse args with `argparse`.
- Assemble the (team, year) list, fetch data, aggregate if `averaged`, plot, save.
- Print the output path.

## Development commands

Project is Python-only. Recommended setup:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .   # or: pip install pybaseball pandas matplotlib beautifulsoup4 requests pillow lxml
```

Run:
```bash
python -m brefcomp                                  # all teams, current year, separate
python -m brefcomp --teams PHI,NYY --years 2020-2026 --mode averaged
```

No test framework is set up yet. If tests are added, prefer `pytest` and put them under `tests/`.

## Notes for future work

- Baseball Reference rate limits are strict — always prefer cached data on re-runs.
- BR occasionally reshuffles table IDs; if scraping breaks, first check whether the target table is wrapped in an HTML comment (their common anti-scrape pattern).
- `pybaseball`'s WAR values come from BR but the exact rounding may differ from summing individuals on the page. If precision matters for a comparison, cross-check against the fallback scrape.
