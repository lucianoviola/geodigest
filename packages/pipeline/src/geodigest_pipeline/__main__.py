"""Entry point: python -m geodigest_pipeline."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from dotenv import load_dotenv


def main() -> int:
    # Load .env from project root (two levels up from packages/pipeline/)
    env_path = Path(__file__).resolve().parents[4] / ".env"
    load_dotenv(env_path)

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
