"""Scatter plot rendering."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from PIL import Image

from .logos import get_logo
from .teams import CURRENT_TEAMS

log = logging.getLogger(__name__)

LOGO_ZOOM = 0.06  # tuned so 30 logos on one plot are legible without overlapping too much


def render(df: pd.DataFrame, mode: str, years_label: str, output_path: Path) -> Path:
    """Render df to a PNG at output_path. df has columns: team_code, year, batting_war, pitching_war."""
    if df.empty:
        raise ValueError("No data to plot.")

    log.info("Rendering scatter plot: %d point(s), mode=%s", len(df), mode)
    fig, ax = plt.subplots(figsize=(12, 9))

    label_with_year = mode == "separate" and len(df) <= 30

    for _, row in df.iterrows():
        code = row["team_code"]
        x, y = row["batting_war"], row["pitching_war"]
        team = CURRENT_TEAMS.get(code)
        color = team.color if team else "#666666"

        ax.scatter([x], [y], s=60, c=color, edgecolors="white", linewidths=1.0, zorder=2)

        logo_path = get_logo(code)
        if logo_path is not None:
            try:
                img = Image.open(logo_path).convert("RGBA")
                ab = AnnotationBbox(
                    OffsetImage(img, zoom=LOGO_ZOOM),
                    (x, y),
                    frameon=False,
                    pad=0.0,
                    zorder=3,
                )
                ax.add_artist(ab)
            except Exception as e:
                log.debug("Could not overlay logo for %s: %s", code, e)

        label = f"{code} {row['year']}" if label_with_year else code
        ax.annotate(
            label,
            (x, y),
            xytext=(8, -8),
            textcoords="offset points",
            fontsize=8,
            color=color,
            zorder=4,
        )

    ax.set_xlabel("Total position-player bWAR (batting)")
    ax.set_ylabel("Total pitcher bWAR (pitching)")
    ax.set_title(f"MLB team bWAR — {years_label} ({mode})")
    ax.grid(True, linestyle=":", alpha=0.4, zorder=1)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    log.info("Wrote plot to %s", output_path)
    return output_path
