"""Data acquisition: Baseball Reference bWAR at the team-season level.

Primary source: pybaseball's bwar_bat() / bwar_pitch(), which download BR's
war_daily_bat.txt / war_daily_pitch.txt CSVs (one download covers all seasons
in history). We filter by year and group by (team_ID, year_ID).

Fallback: scrape the team-season HTML page and sum the WAR column of the
standard batting / pitching tables. Only used when the CSVs are missing a
requested (team, year), e.g. during an in-progress season where the CSV lags.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Iterable

import pandas as pd
import pybaseball
import requests
from bs4 import BeautifulSoup

from .teams import resolve_code

pybaseball.cache.enable()

log = logging.getLogger(__name__)

BR_URL = "https://www.baseball-reference.com/teams/{code}/{year}.shtml"
HTML_CACHE_DIR = Path("cache/html")
FALLBACK_SLEEP_SEC = 3.0


def fetch(team_years: list[tuple[str, int]]) -> pd.DataFrame:
    """Fetch bWAR for a list of (modern_team_code, year) pairs.

    Returns a DataFrame with columns: team_code (modern), year, batting_war, pitching_war.
    Rows where no data is available for a pair are dropped with a warning.
    """
    if not team_years:
        return pd.DataFrame(columns=["team_code", "year", "batting_war", "pitching_war"])

    resolved = [(resolve_code(t, y), t, y) for t, y in team_years]
    years = sorted({y for _, _, y in resolved})

    log.info("Fetching bWAR CSVs from Baseball Reference (via pybaseball)")
    bat_agg = _team_year_sums(_load_bwar("bat"), years, label="batting")
    pit_agg = _team_year_sums(_load_bwar("pitch"), years, label="pitching")

    rows: list[dict] = []
    missing: list[tuple[str, str, int]] = []
    for hist_code, modern_code, year in resolved:
        bwar = _lookup(bat_agg, hist_code, year)
        pwar = _lookup(pit_agg, hist_code, year)
        if bwar is None and pwar is None:
            missing.append((hist_code, modern_code, year))
            continue
        rows.append({
            "team_code": modern_code,
            "year": year,
            "batting_war": bwar if bwar is not None else 0.0,
            "pitching_war": pwar if pwar is not None else 0.0,
        })

    if missing:
        log.info("Primary source has no data for %d pair(s); trying HTML fallback", len(missing))
        for hist_code, modern_code, year in missing:
            fallback = _fetch_fallback(hist_code, year)
            if fallback is None:
                log.warning("No data available for %s (%s) %d — skipping", modern_code, hist_code, year)
                continue
            bwar, pwar = fallback
            rows.append({
                "team_code": modern_code,
                "year": year,
                "batting_war": bwar,
                "pitching_war": pwar,
            })

    df = pd.DataFrame(rows)
    log.info("Assembled %d team-season row(s)", len(df))
    return df


def _load_bwar(kind: str) -> pd.DataFrame:
    """Load and normalize BR's war_daily_bat.txt or war_daily_pitch.txt via pybaseball."""
    log.debug("Loading bwar_%s from pybaseball", kind)
    if kind == "bat":
        df = pybaseball.bwar_bat(return_all=True)
    elif kind == "pitch":
        df = pybaseball.bwar_pitch(return_all=True)
    else:
        raise ValueError(kind)

    df = df.copy()
    df["year_ID"] = pd.to_numeric(df["year_ID"], errors="coerce").astype("Int64")
    df["WAR"] = pd.to_numeric(df["WAR"], errors="coerce").fillna(0.0)
    log.debug("Loaded bwar_%s: %d rows, %d columns", kind, len(df), df.shape[1])
    return df


def _team_year_sums(df: pd.DataFrame, years: Iterable[int], *, label: str) -> pd.DataFrame:
    subset = df[df["year_ID"].isin(list(years))]
    agg = subset.groupby(["team_ID", "year_ID"], as_index=False)["WAR"].sum()
    log.debug("%s WAR: %d (team,year) buckets for %d requested year(s)", label, len(agg), len(list(years)))
    return agg


def _lookup(agg: pd.DataFrame, team_code: str, year: int) -> float | None:
    hit = agg[(agg["team_ID"] == team_code) & (agg["year_ID"] == year)]
    if hit.empty:
        return None
    return float(hit["WAR"].iloc[0])


# ---- HTML fallback ----------------------------------------------------------


def _fetch_fallback(code: str, year: int) -> tuple[float, float] | None:
    """Scrape a team-season page and sum WAR from the standard batting/pitching tables."""
    html = _get_html(code, year)
    if html is None:
        return None

    soup = BeautifulSoup(html, "lxml")
    bwar = _sum_war_column(soup, "players_standard_batting")
    pwar = _sum_war_column(soup, "players_standard_pitching")
    if bwar is None and pwar is None:
        return None
    log.debug("Fallback %s %d: batting=%.1f pitching=%.1f", code, year, bwar or 0, pwar or 0)
    return (bwar or 0.0, pwar or 0.0)


def _get_html(code: str, year: int) -> str | None:
    HTML_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = HTML_CACHE_DIR / f"{code}_{year}.html"
    if cache_path.exists():
        log.debug("HTML cache hit: %s", cache_path)
        return cache_path.read_text(encoding="utf-8")

    url = BR_URL.format(code=code, year=year)
    log.debug("HTML cache miss; GET %s (sleeping %.1fs first to respect rate limit)", url, FALLBACK_SLEEP_SEC)
    time.sleep(FALLBACK_SLEEP_SEC)
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "brefcomp/0.1 (research)"})
        r.raise_for_status()
    except requests.RequestException as e:
        log.warning("Failed to fetch %s: %s", url, e)
        return None
    cache_path.write_text(r.text, encoding="utf-8")
    log.debug("Wrote %d bytes to %s", len(r.text), cache_path)
    return r.text


def _sum_war_column(soup: BeautifulSoup, table_id: str) -> float | None:
    """Sum the WAR column of a BR player table, excluding footer/summary rows."""
    table = soup.find("table", id=table_id)
    if table is None:
        log.debug("Table #%s not found", table_id)
        return None
    # Find the column index for WAR from the header.
    header = table.find("thead")
    if header is None:
        return None
    war_idx: int | None = None
    for i, th in enumerate(header.find_all("th")):
        if th.get("data-stat") == "WAR" or th.get_text(strip=True) == "WAR":
            war_idx = i
            break
    if war_idx is None:
        log.debug("No WAR column in #%s", table_id)
        return None

    tbody = table.find("tbody")
    if tbody is None:
        return None
    total = 0.0
    n = 0
    for tr in tbody.find_all("tr"):
        if "thead" in (tr.get("class") or []):
            continue  # BR interleaves header rows every N players
        cells = tr.find_all(["th", "td"])
        if len(cells) <= war_idx:
            continue
        raw = cells[war_idx].get_text(strip=True)
        if not raw:
            continue
        try:
            total += float(raw)
            n += 1
        except ValueError:
            continue
    log.debug("Summed WAR across %d rows in #%s = %.1f", n, table_id, total)
    return total
