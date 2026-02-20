"""Entry point: python -m geodigest_pipeline."""

from __future__ import annotations

import logging
import sys


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    from geodigest_pipeline.pipeline import Pipeline

    pipeline = Pipeline()
    pipeline.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
