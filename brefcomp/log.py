"""Logging setup. Called once from the entry point."""

from __future__ import annotations

import logging
import sys


def setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )
    if not verbose:
        # pybaseball is chatty at INFO; keep our own step-log clean.
        logging.getLogger("pybaseball").setLevel(logging.WARNING)

    # matplotlib and PIL emit thousands of DEBUG lines when we bump the root to DEBUG;
    # they drown out our own step-logs. Cap them at INFO regardless of --verbose.
    for noisy in ("matplotlib", "PIL", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.INFO)
