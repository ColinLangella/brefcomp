# brefcomp

Scrapes Baseball Reference team-season data and plots total batting (position player) bWAR against total pitching bWAR for one or more MLB teams across one or more seasons.

Data comes primarily from `pybaseball`'s bulk bWAR downloads (Baseball Reference's `war_daily_bat.txt` / `war_daily_pitch.txt`), with a direct-scrape fallback for teams/years not yet covered by those files (e.g. mid-season for the current year). This project is not affiliated with Baseball Reference, Sports Reference, or pybaseball.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Usage

```bash
python -m brefcomp                                  # all 30 current teams, current year, separate mode
python -m brefcomp --teams PHI,NYY --years 2020-2026 --mode averaged
python -m brefcomp --teams WSN --years 2003 -v
```

Flags:

| Flag | Description |
| --- | --- |
| `--teams` | Team code, comma-separated list of codes, or omitted (default: all 30 current MLB teams). |
| `--years` | A single year (`2024`) or a range (`2020-2026`); default: current year. |
| `--mode` | `separate` (one dot per team-year) or `averaged` (one dot per team, averaged across the year range). Default: `separate`. |
| `--output-dir` | Directory to write the PNG. Default: `./output/`. |
| `-v`, `--verbose` | Enable DEBUG-level logging. |

Each run prints the path to the generated PNG, named:

```
output/{YYYY-MM-DD}_{teams-slug}_{years-slug}_{mode}.png
```

e.g. `output/2026-08-10_PHI-NYY_2024-2026_separate.png`, or `output/2026-08-10_all_2026_separate.png` when teams are defaulted.

## Notes

- Historical team codes (e.g. `MON`, `FLA`, `ANA`, `TBD`, `CAL`) are automatically translated to the current franchise code for a given year, with a warning logged when this happens.
- Downloaded logos and scraped HTML are cached under `cache/` to avoid re-hitting Baseball Reference on repeat runs.
- No automated test suite yet.
