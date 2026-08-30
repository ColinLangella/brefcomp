"""Download and cache team logos."""

from __future__ import annotations

import logging
from pathlib import Path

import requests

from .teams import CURRENT_TEAMS, logo_url

log = logging.getLogger(__name__)

CACHE_DIR = Path("cache/logos")


def get_logo(code: str) -> Path | None:
    """Return a local path to the team's logo PNG, downloading on cache miss.

    Returns None if the download fails — the caller should fall back to a plain colored dot.
    """
    code = code.upper()
    team = CURRENT_TEAMS.get(code)
    if team is None:
        log.debug("No logo mapping for code %s", code)
        return None

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{code}.png"
    if path.exists():
        log.debug("Logo cache hit: %s", path)
        return path

    url = logo_url(team)
    log.debug("Logo cache miss; downloading %s", url)
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "brefcomp/0.1"})
        r.raise_for_status()
    except requests.RequestException as e:
        log.warning("Failed to download logo for %s from %s: %s", code, url, e)
        return None
    path.write_bytes(r.content)
    log.debug("Wrote logo to %s (%d bytes)", path, len(r.content))
    return path
