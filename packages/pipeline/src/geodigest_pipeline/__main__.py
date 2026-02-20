"""Entry point: python -m geodigest_pipeline."""

from __future__ import annotations

import logging
import sys


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logger = logging.getLogger(__name__)
    logger.info("GeoDigest pipeline starting...")
    # Pipeline stages will be added in later tasks
    logger.info("GeoDigest pipeline complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
