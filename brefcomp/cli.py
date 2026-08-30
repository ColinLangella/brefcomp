"""Argument parsing and (team, year) list assembly."""

from __future__ import annotations

import argparse
import datetime as dt
import logging
from dataclasses import dataclass
from pathlib import Path

from .teams import CURRENT_TEAMS, canonicalize_user_code

log = logging.getLogger(__name__)


@dataclass
class Config:
    teams: list[str]
    years: list[int]
    mode: str            # "separate" | "averaged"
    output_dir: Path
    verbose: bool
    teams_defaulted: bool


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="brefcomp",
        description="Scatter plot batting bWAR vs pitching bWAR for MLB team-seasons (Baseball Reference).",
    )
    p.add_argument("--teams", help="Team code or comma-separated list (default: all 30 current teams).")
    p.add_argument("--years", help="Year YYYY or range YYYY-YYYY (default: current year).")
    p.add_argument("--mode", choices=["separate", "averaged"], default="separate",
                   help="separate = one dot per team-year; averaged = one dot per team averaged over the year range.")
    p.add_argument("--output-dir", default="output", help="Directory to write the PNG (default: ./output).")
    p.add_argument("-v", "--verbose", action="store_true", help="Enable DEBUG-level logging.")
    return p


def parse_config(argv: list[str] | None = None) -> Config:
    args = build_parser().parse_args(argv)

    teams_defaulted = args.teams is None
    if teams_defaulted:
        teams = sorted(CURRENT_TEAMS.keys())
    else:
        raw = [t.strip().upper() for t in args.teams.split(",") if t.strip()]
        teams = [canonicalize_user_code(t) for t in raw]
        unknown = [t for t in teams if t not in CURRENT_TEAMS]
        if unknown:
            raise SystemExit(
                f"Unknown team code(s): {', '.join(unknown)}.\n"
                f"Expected one of: {', '.join(sorted(CURRENT_TEAMS))}"
            )

    if args.years is None:
        years = [dt.date.today().year]
    else:
        years = _parse_years(args.years)

    return Config(
        teams=teams,
        years=years,
        mode=args.mode,
        output_dir=Path(args.output_dir),
        verbose=args.verbose,
        teams_defaulted=teams_defaulted,
    )


def _parse_years(raw: str) -> list[int]:
    raw = raw.strip()
    if "-" in raw:
        start_s, end_s = raw.split("-", 1)
        start, end = int(start_s), int(end_s)
        if end < start:
            raise SystemExit(f"Year range end {end} is before start {start}.")
        return list(range(start, end + 1))
    return [int(raw)]


def team_years(cfg: Config) -> list[tuple[str, int]]:
    return [(t, y) for t in cfg.teams for y in cfg.years]


def output_path(cfg: Config) -> Path:
    today = dt.date.today().isoformat()
    teams_slug = "all" if cfg.teams_defaulted else "-".join(cfg.teams)
    if len(cfg.years) == 1:
        years_slug = str(cfg.years[0])
    else:
        years_slug = f"{cfg.years[0]}-{cfg.years[-1]}"
    fname = f"{today}_{teams_slug}_{years_slug}_{cfg.mode}.png"
    return cfg.output_dir / fname


def years_label(cfg: Config) -> str:
    if len(cfg.years) == 1:
        return str(cfg.years[0])
    return f"{cfg.years[0]}–{cfg.years[-1]}"
