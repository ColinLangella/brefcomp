"""MLB team metadata: current franchise codes, historical aliases, colors, logo URLs."""

from __future__ import annotations

import logging
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Team:
    code: str          # Baseball Reference current-franchise code
    name: str
    color: str         # primary hex color
    espn_code: str     # ESPN CDN slug (may differ from BR code)


def _t(code: str, name: str, color: str, espn_code: str) -> tuple[str, Team]:
    return code, Team(code=code, name=name, color=color, espn_code=espn_code)


CURRENT_TEAMS: dict[str, Team] = dict([
    _t("ARI", "Arizona Diamondbacks",  "#A71930", "ari"),
    _t("ATL", "Atlanta Braves",        "#CE1141", "atl"),
    _t("BAL", "Baltimore Orioles",     "#DF4601", "bal"),
    _t("BOS", "Boston Red Sox",        "#BD3039", "bos"),
    _t("CHC", "Chicago Cubs",          "#0E3386", "chc"),
    _t("CHW", "Chicago White Sox",     "#27251F", "chw"),
    _t("CIN", "Cincinnati Reds",       "#C6011F", "cin"),
    _t("CLE", "Cleveland Guardians",   "#00385D", "cle"),
    _t("COL", "Colorado Rockies",      "#333366", "col"),
    _t("DET", "Detroit Tigers",        "#0C2340", "det"),
    _t("HOU", "Houston Astros",        "#EB6E1F", "hou"),
    _t("KCR", "Kansas City Royals",    "#004687", "kc"),
    _t("LAA", "Los Angeles Angels",    "#BA0021", "laa"),
    _t("LAD", "Los Angeles Dodgers",   "#005A9C", "lad"),
    _t("MIA", "Miami Marlins",         "#00A3E0", "mia"),
    _t("MIL", "Milwaukee Brewers",     "#12284B", "mil"),
    _t("MIN", "Minnesota Twins",       "#002B5C", "min"),
    _t("NYM", "New York Mets",         "#002D72", "nym"),
    _t("NYY", "New York Yankees",      "#132448", "nyy"),
    _t("ATH", "Athletics",             "#003831", "ath"),
    _t("PHI", "Philadelphia Phillies", "#E81828", "phi"),
    _t("PIT", "Pittsburgh Pirates",    "#FDB827", "pit"),
    _t("SDP", "San Diego Padres",      "#2F241D", "sd"),
    _t("SEA", "Seattle Mariners",      "#0C2C56", "sea"),
    _t("SFG", "San Francisco Giants",  "#FD5A1E", "sf"),
    _t("STL", "St. Louis Cardinals",   "#C41E3A", "stl"),
    _t("TBR", "Tampa Bay Rays",        "#092C5C", "tb"),
    _t("TEX", "Texas Rangers",         "#003278", "tex"),
    _t("TOR", "Toronto Blue Jays",     "#134A8E", "tor"),
    _t("WSN", "Washington Nationals",  "#AB0003", "wsh"),
])


# (current_code, historical_code, inclusive year range when the historical code applies)
HISTORICAL_ALIASES: list[tuple[str, str, tuple[int, int]]] = [
    ("WSN", "MON", (1969, 2004)),  # Montreal Expos
    ("MIA", "FLA", (1993, 2011)),  # Florida Marlins
    ("LAA", "ANA", (1997, 2004)),  # Anaheim Angels
    ("LAA", "CAL", (1965, 1996)),  # California Angels
    ("TBR", "TBD", (1998, 2007)),  # Tampa Bay Devil Rays
    ("ATH", "OAK", (1968, 2024)),  # Oakland Athletics (renamed 2025)
]

# Codes users may still type that we translate to the current franchise code.
USER_CODE_ALIASES: dict[str, str] = {
    "OAK": "ATH",  # A's dropped "Oakland" for 2025+
}


def logo_url(team: Team) -> str:
    return f"https://a.espncdn.com/i/teamlogos/mlb/500/{team.espn_code}.png"


def canonicalize_user_code(code: str) -> str:
    """Translate a deprecated user-input code (e.g. OAK) to the current franchise code (ATH)."""
    code = code.upper()
    if code in USER_CODE_ALIASES:
        canonical = USER_CODE_ALIASES[code]
        log.warning("Team code %s is deprecated; using %s.", code, canonical)
        return canonical
    return code


def resolve_code(current_code: str, year: int) -> str:
    """Return the code BR uses for this franchise in this year.

    Emits a WARNING when a historical remap happens so the user sees it even without --verbose.
    """
    code = current_code.upper()
    if code not in CURRENT_TEAMS:
        raise ValueError(
            f"Unknown team code {code!r}. Expected one of: {', '.join(sorted(CURRENT_TEAMS))}"
        )
    for cur, hist, (start, end) in HISTORICAL_ALIASES:
        if cur == code and start <= year <= end:
            log.warning("Remapping %s -> %s for %d (historical franchise code).", code, hist, year)
            return hist
    return code
