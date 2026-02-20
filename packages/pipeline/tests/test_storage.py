"""Tests for storage layer. Requires DATABASE_URL env var pointing to a test database."""

from __future__ import annotations

import os

import pytest

# Skip all tests if no database URL is set
pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="DATABASE_URL not set -- skipping integration tests",
)


def test_db_module_imports() -> None:
    from geodigest_pipeline.storage.db import ArticleStore

    assert ArticleStore is not None
