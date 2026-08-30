"""Entry point: brefcomp CLI."""

from __future__ import annotations

import logging

from . import cli, data, plot
from .log import setup_logging

log = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    cfg = cli.parse_config(argv)
    setup_logging(cfg.verbose)

    log.info(
        "Config: teams=%s years=%s mode=%s output_dir=%s",
        "all" if cfg.teams_defaulted else ",".join(cfg.teams),
        f"{cfg.years[0]}-{cfg.years[-1]}" if len(cfg.years) > 1 else cfg.years[0],
        cfg.mode,
        cfg.output_dir,
    )

    pairs = cli.team_years(cfg)
    log.info("Resolved %d team-year pair(s)", len(pairs))

    df = data.fetch(pairs)
    if df.empty:
        log.error("No data available for any requested team-year. Nothing to plot.")
        return 1

    if cfg.mode == "averaged":
        log.info("Averaging across years")
        df = (
            df.groupby("team_code", as_index=False)[["batting_war", "pitching_war"]]
            .mean()
        )
        df["year"] = ""  # unused in averaged mode

    out = cli.output_path(cfg)
    plot.render(df, mode=cfg.mode, years_label=cli.years_label(cfg), output_path=out)

    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
