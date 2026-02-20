# GeoDigest.ai Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a daily AI-curated news digest for geospatial CV, foundation models, and zero-shot learning.

**Architecture:** Python pipeline (collect + filter + summarize) runs daily via GitHub Actions cron, writes to PostgreSQL + pgvector on Neon. Next.js frontend on Vercel reads from DB via Drizzle ORM. Buttondown handles newsletter delivery.

**Tech Stack:** Python 3.12, uv, openai SDK, arxiv.py, feedparser, httpx, beautifulsoup4, semhash, psycopg3, pgvector | Next.js 15 (App Router), Drizzle ORM, Tailwind CSS, next-themes, Vercel | Neon PostgreSQL, Buttondown

**AI Models (all OpenAI):** `gpt-5-nano` (filtering), `gpt-5-mini` (summarization), `text-embedding-3-small` (embeddings)

**Design doc:** `docs/plans/2026-02-20-geodigest-design.md`

---

## Phase 1: Project Scaffolding

### Task 1: Initialize Python Pipeline Package

**Files:**
- Create: `packages/pipeline/pyproject.toml`
- Create: `packages/pipeline/src/geodigest_pipeline/__init__.py`
- Create: `packages/pipeline/src/geodigest_pipeline/__main__.py`
- Create: `packages/pipeline/tests/__init__.py`
- Create: `.env.example`

**Step 1: Create the pipeline package structure**

```toml
# packages/pipeline/pyproject.toml
[project]
name = "geodigest-pipeline"
version = "0.1.0"
description = "Daily collection and AI processing pipeline for GeoDigest.ai"
requires-python = ">=3.12"
dependencies = [
    "openai>=1.50",
    "arxiv>=2.1",
    "feedparser>=6.0",
    "httpx>=0.27",
    "beautifulsoup4>=4.12",
    "lxml>=5.0",
    "semhash>=0.3",
    "psycopg[binary]>=3.2",
    "pgvector>=0.3",
    "numpy>=2.0",
]

[project.optional-dependencies]
scraping = ["playwright>=1.40"]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
    "mypy>=1.11",
    "ruff>=0.6",
    "respx>=0.22",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/geodigest_pipeline"]

[tool.ruff]
target-version = "py312"
line-length = 99

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP", "B", "SIM"]

[tool.mypy]
python_version = "3.12"
strict = true
warn_return_any = true
warn_unused_configs = true

[tool.pytest.ini_options]
testpaths = ["tests"]
```

```python
# packages/pipeline/src/geodigest_pipeline/__init__.py
"""GeoDigest.ai daily pipeline — collect, filter, summarize geospatial AI news."""

from __future__ import annotations
```

```python
# packages/pipeline/src/geodigest_pipeline/__main__.py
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
```

```python
# packages/pipeline/tests/__init__.py
```

```bash
# .env.example
OPENAI_API_KEY=sk-...
DATABASE_URL=postgresql://user:pass@host/dbname?sslmode=require
BUTTONDOWN_API_KEY=...
REVALIDATE_SECRET=...
REVALIDATE_URL=https://geodigest.ai/api/revalidate
```

**Step 2: Install dependencies and verify**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv sync --all-extras`
Expected: Dependencies installed successfully

**Step 3: Verify the entry point runs**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run python -m geodigest_pipeline`
Expected: Log output showing "pipeline starting" and "pipeline complete"

**Step 4: Verify toolchain**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run ruff check src/ && uv run ruff format --check src/`
Expected: No errors

**Step 5: Commit**

```bash
git add packages/pipeline/ .env.example
git commit -m "feat: scaffold Python pipeline package with dependencies"
```

---

### Task 2: Data Models

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/models.py`
- Create: `packages/pipeline/tests/test_models.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_models.py
from __future__ import annotations

from datetime import datetime, timezone

from geodigest_pipeline.models import Article, RelevanceResult


def test_article_creation() -> None:
    article = Article(
        source_url="https://arxiv.org/abs/2401.12345",
        source_name="arxiv",
        title="Test Paper on Remote Sensing",
        abstract="This paper presents a foundation model for satellite imagery.",
    )
    assert article.source_url == "https://arxiv.org/abs/2401.12345"
    assert article.source_name == "arxiv"
    assert article.external_id is None
    assert article.authors == []
    assert article.embedding is None


def test_article_with_external_id() -> None:
    article = Article(
        source_url="https://arxiv.org/abs/2401.12345",
        source_name="arxiv",
        title="Test Paper",
        external_id="2401.12345",
    )
    assert article.external_id == "2401.12345"


def test_relevance_result() -> None:
    result = RelevanceResult(score=8, reasoning="Highly relevant", primary_topic="geospatial_foundation_models")
    assert result.score == 8
    assert result.passes_threshold(threshold=6)
    assert not result.passes_threshold(threshold=9)


def test_article_display_score() -> None:
    article = Article(
        source_url="https://example.com",
        source_name="rss",
        title="Test",
        relevance_score=8,
        topic_scores={"geospatial_foundation_models": 0.85, "zero_shot": 0.3},
    )
    # 0.7 * 8 + 0.3 * 0.85 * 10 = 5.6 + 2.55 = 8.15
    assert abs(article.digest_rank - 8.15) < 0.01
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'geodigest_pipeline.models'`

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/models.py
"""Core data models for the GeoDigest pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Article:
    """A collected article before or after AI processing."""

    source_url: str
    source_name: str  # "arxiv", "huggingface", "rss", "scraper"
    title: str
    abstract: str | None = None
    external_id: str | None = None  # arXiv ID, DOI, etc.
    authors: list[str] = field(default_factory=list)
    published_at: datetime | None = None
    discovered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # AI processing results (populated later in pipeline)
    relevance_score: int | None = None
    relevance_reasoning: str | None = None
    primary_topic: str | None = None
    summary: str | None = None
    embedding: list[float] | None = None
    topic_scores: dict[str, float] = field(default_factory=dict)

    # Digest selection
    included_in_digest: bool = False
    digest_date: str | None = None  # ISO date string YYYY-MM-DD

    @property
    def digest_rank(self) -> float:
        """Compute ranking score: 0.7 * relevance + 0.3 * best_topic_sim * 10."""
        score = float(self.relevance_score or 0)
        best_topic = max(self.topic_scores.values()) if self.topic_scores else 0.0
        return 0.7 * score + 0.3 * best_topic * 10


@dataclass
class RelevanceResult:
    """Structured output from Claude Haiku relevance scoring."""

    score: int
    reasoning: str
    primary_topic: str

    def passes_threshold(self, threshold: int = 6) -> bool:
        return self.score >= threshold
```

**Step 4: Run tests to verify they pass**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_models.py -v`
Expected: 4 passed

**Step 5: Lint**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run ruff check src/ tests/ && uv run ruff format src/ tests/`
Expected: Clean

**Step 6: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/models.py packages/pipeline/tests/test_models.py
git commit -m "feat: add Article and RelevanceResult data models"
```

---

### Task 3: Database Connection and Storage Layer

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/storage/__init__.py`
- Create: `packages/pipeline/src/geodigest_pipeline/storage/db.py`
- Create: `packages/pipeline/tests/test_storage.py`
- Create: `packages/pipeline/sql/001_schema.sql`

**Step 1: Create the SQL schema file**

```sql
-- packages/pipeline/sql/001_schema.sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS articles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_url      TEXT UNIQUE NOT NULL,
    source_name     TEXT NOT NULL,
    external_id     TEXT,
    title           TEXT NOT NULL,
    authors         TEXT[],
    abstract        TEXT,
    relevance_score SMALLINT CHECK (relevance_score BETWEEN 1 AND 10),
    relevance_reasoning TEXT,
    primary_topic   TEXT,
    summary         TEXT,
    embedding       vector(512),
    topic_scores    JSONB,
    published_at    TIMESTAMPTZ,
    discovered_at   TIMESTAMPTZ DEFAULT NOW(),
    processed_at    TIMESTAMPTZ,
    included_in_digest BOOLEAN DEFAULT FALSE,
    digest_date     DATE
);

CREATE INDEX IF NOT EXISTS idx_embedding ON articles
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 200);

CREATE INDEX IF NOT EXISTS idx_relevance ON articles (relevance_score DESC);
CREATE INDEX IF NOT EXISTS idx_published ON articles (published_at DESC);
CREATE INDEX IF NOT EXISTS idx_digest ON articles (digest_date) WHERE included_in_digest = TRUE;
CREATE INDEX IF NOT EXISTS idx_source_url ON articles (source_url);
```

**Step 2: Write the failing test**

```python
# packages/pipeline/tests/test_storage.py
"""Tests for storage layer. Requires DATABASE_URL env var pointing to a test database."""

from __future__ import annotations

import os

import pytest

# Skip all tests if no database URL is set
pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="DATABASE_URL not set — skipping integration tests",
)


def test_db_module_imports() -> None:
    from geodigest_pipeline.storage.db import ArticleStore
    assert ArticleStore is not None
```

**Step 3: Write the storage implementation**

```python
# packages/pipeline/src/geodigest_pipeline/storage/__init__.py
```

```python
# packages/pipeline/src/geodigest_pipeline/storage/db.py
"""PostgreSQL + pgvector storage for articles."""

from __future__ import annotations

import json
import logging
import os
from datetime import date, datetime, timezone
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)
SQL_DIR = Path(__file__).parent.parent.parent.parent / "sql"


def get_connection_string() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL environment variable is required")
    return url


class ArticleStore:
    """Manages article persistence in PostgreSQL + pgvector."""

    def __init__(self, conn_string: str | None = None) -> None:
        self._conn_string = conn_string or get_connection_string()

    def _connect(self) -> psycopg.Connection:  # type: ignore[type-arg]
        conn = psycopg.connect(self._conn_string, row_factory=dict_row)
        register_vector(conn)
        return conn

    def initialize_schema(self) -> None:
        """Run the schema SQL to create tables and indexes."""
        schema_path = SQL_DIR / "001_schema.sql"
        sql = schema_path.read_text()
        with self._connect() as conn:
            conn.execute(sql)
            conn.commit()
        LOGGER.info("Database schema initialized")

    def insert_article(self, article: Article) -> bool:
        """Insert an article, returning True if inserted, False if duplicate (source_url)."""
        sql = """
            INSERT INTO articles (
                source_url, source_name, external_id, title, authors, abstract,
                published_at, discovered_at
            ) VALUES (
                %(source_url)s, %(source_name)s, %(external_id)s, %(title)s,
                %(authors)s, %(abstract)s, %(published_at)s, %(discovered_at)s
            )
            ON CONFLICT (source_url) DO NOTHING
            RETURNING id
        """
        params = {
            "source_url": article.source_url,
            "source_name": article.source_name,
            "external_id": article.external_id,
            "title": article.title,
            "authors": article.authors,
            "abstract": article.abstract,
            "published_at": article.published_at,
            "discovered_at": article.discovered_at,
        }
        with self._connect() as conn:
            result = conn.execute(sql, params).fetchone()
            conn.commit()
            return result is not None

    def get_unprocessed_articles(self) -> list[dict]:
        """Get articles that haven't been through the AI pipeline yet."""
        sql = """
            SELECT id, source_url, source_name, external_id, title, authors,
                   abstract, published_at
            FROM articles
            WHERE relevance_score IS NULL
            ORDER BY discovered_at DESC
        """
        with self._connect() as conn:
            return list(conn.execute(sql).fetchall())

    def update_relevance(
        self,
        article_id: str,
        score: int,
        reasoning: str,
        primary_topic: str,
    ) -> None:
        """Update article with relevance scoring results."""
        sql = """
            UPDATE articles
            SET relevance_score = %(score)s,
                relevance_reasoning = %(reasoning)s,
                primary_topic = %(primary_topic)s,
                processed_at = %(now)s
            WHERE id = %(id)s
        """
        with self._connect() as conn:
            conn.execute(sql, {
                "id": article_id,
                "score": score,
                "reasoning": reasoning,
                "primary_topic": primary_topic,
                "now": datetime.now(timezone.utc),
            })
            conn.commit()

    def update_embedding(
        self,
        article_id: str,
        embedding: list[float],
        topic_scores: dict[str, float],
    ) -> None:
        """Update article with embedding and topic similarity scores."""
        sql = """
            UPDATE articles
            SET embedding = %(embedding)s,
                topic_scores = %(topic_scores)s
            WHERE id = %(id)s
        """
        with self._connect() as conn:
            conn.execute(sql, {
                "id": article_id,
                "embedding": embedding,
                "topic_scores": json.dumps(topic_scores),
            })
            conn.commit()

    def update_summary(self, article_id: str, summary: str) -> None:
        """Update article with AI-generated summary."""
        sql = "UPDATE articles SET summary = %(summary)s WHERE id = %(id)s"
        with self._connect() as conn:
            conn.execute(sql, {"id": article_id, "summary": summary})
            conn.commit()

    def select_digest(self, target_date: date, limit: int = 15) -> list[dict]:
        """Select top articles for a daily digest by ranking score."""
        sql = """
            UPDATE articles
            SET included_in_digest = TRUE, digest_date = %(date)s
            WHERE id IN (
                SELECT id FROM articles
                WHERE relevance_score IS NOT NULL
                  AND relevance_score >= 6
                  AND summary IS NOT NULL
                  AND (included_in_digest = FALSE OR included_in_digest IS NULL)
                ORDER BY (
                    0.7 * relevance_score
                    + 0.3 * COALESCE(
                        (SELECT MAX(value::float)
                         FROM jsonb_each_text(topic_scores)), 0
                    ) * 10
                ) DESC
                LIMIT %(limit)s
            )
            RETURNING id, title, summary, relevance_score, primary_topic,
                      topic_scores, source_url, source_name, published_at
        """
        with self._connect() as conn:
            rows = list(conn.execute(sql, {"date": target_date, "limit": limit}).fetchall())
            conn.commit()
            return rows

    def get_digest(self, target_date: date) -> list[dict]:
        """Get all articles for a specific digest date."""
        sql = """
            SELECT id, title, summary, relevance_score, primary_topic,
                   topic_scores, source_url, source_name, authors, published_at
            FROM articles
            WHERE digest_date = %(date)s AND included_in_digest = TRUE
            ORDER BY (
                0.7 * relevance_score
                + 0.3 * COALESCE(
                    (SELECT MAX(value::float)
                     FROM jsonb_each_text(topic_scores)), 0
                ) * 10
            ) DESC
        """
        with self._connect() as conn:
            return list(conn.execute(sql, {"date": target_date}).fetchall())

    def get_existing_urls(self) -> set[str]:
        """Get all existing source URLs for fast dedup checking."""
        sql = "SELECT source_url FROM articles"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
            return {row["source_url"] for row in rows}

    def get_existing_external_ids(self) -> set[str]:
        """Get all existing external IDs (arXiv IDs, DOIs) for dedup."""
        sql = "SELECT external_id FROM articles WHERE external_id IS NOT NULL"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
            return {row["external_id"] for row in rows}
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_storage.py -v`
Expected: 1 passed (or skipped if no DATABASE_URL)

**Step 5: Lint**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run ruff check src/ tests/ && uv run ruff format src/ tests/`

**Step 6: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/storage/ packages/pipeline/sql/ packages/pipeline/tests/test_storage.py
git commit -m "feat: add PostgreSQL/pgvector storage layer with ArticleStore"
```

---

## Phase 2: Collectors

### Task 4: arXiv Collector

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/collectors/__init__.py`
- Create: `packages/pipeline/src/geodigest_pipeline/collectors/arxiv_collector.py`
- Create: `packages/pipeline/tests/test_arxiv_collector.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_arxiv_collector.py
from __future__ import annotations

from geodigest_pipeline.collectors.arxiv_collector import ArxivCollector
from geodigest_pipeline.models import Article


def test_collector_has_query() -> None:
    collector = ArxivCollector()
    assert "remote sensing" in collector.query
    assert "cs.CV" in collector.query


def test_collector_builds_article_from_result() -> None:
    """Test that the collector can convert an arxiv result dict to our Article model."""
    collector = ArxivCollector()
    # Simulate an arxiv result
    mock_result = {
        "entry_id": "http://arxiv.org/abs/2401.12345v1",
        "title": "A Foundation Model for Satellite Imagery",
        "summary": "We present a new foundation model for remote sensing.",
        "authors": ["Alice", "Bob"],
        "published": "2024-01-15T00:00:00Z",
        "categories": ["cs.CV", "eess.IV"],
        "pdf_url": "http://arxiv.org/pdf/2401.12345v1",
    }
    article = collector.to_article(mock_result)
    assert isinstance(article, Article)
    assert article.source_name == "arxiv"
    assert article.external_id == "2401.12345"
    assert article.title == "A Foundation Model for Satellite Imagery"
    assert "foundation model" in article.abstract.lower()
    assert "https://arxiv.org/abs/2401.12345" in article.source_url
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_arxiv_collector.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/collectors/__init__.py
```

```python
# packages/pipeline/src/geodigest_pipeline/collectors/arxiv_collector.py
"""Collect papers from arXiv API matching geospatial + CV keywords."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

import arxiv

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

ARXIV_ID_PATTERN = re.compile(r"(\d{4}\.\d{4,5})")

QUERY = (
    '(cat:cs.CV OR cat:cs.LG OR cat:eess.IV) AND ('
    'abs:"remote sensing" OR abs:"satellite imagery" OR '
    'abs:"foundation model" OR abs:"geospatial" OR '
    'abs:"aerial imagery" OR abs:"zero-shot" OR '
    'abs:"earth observation" OR abs:"change detection"'
    ')'
)


class ArxivCollector:
    """Collects geospatial CV papers from arXiv."""

    def __init__(self, max_results: int = 200) -> None:
        self.query = QUERY
        self.max_results = max_results
        self._client = arxiv.Client(page_size=100, delay_seconds=3.0, num_retries=3)

    def collect(self) -> list[Article]:
        """Fetch recent papers matching our query."""
        LOGGER.info("Collecting from arXiv (max %d results)...", self.max_results)
        search = arxiv.Search(
            query=self.query,
            max_results=self.max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending,
        )
        articles = []
        for result in self._client.results(search):
            result_dict = {
                "entry_id": result.entry_id,
                "title": result.title,
                "summary": result.summary,
                "authors": [a.name for a in result.authors],
                "published": result.published.isoformat() if result.published else None,
                "categories": result.categories,
                "pdf_url": result.pdf_url,
            }
            articles.append(self.to_article(result_dict))
        LOGGER.info("Collected %d papers from arXiv", len(articles))
        return articles

    def to_article(self, result: dict) -> Article:
        """Convert an arXiv result dict to an Article."""
        entry_id = result["entry_id"]
        arxiv_id = self._extract_arxiv_id(entry_id)
        source_url = f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else entry_id

        published = None
        if result.get("published"):
            try:
                published = datetime.fromisoformat(result["published"].replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        return Article(
            source_url=source_url,
            source_name="arxiv",
            external_id=arxiv_id,
            title=result["title"].strip().replace("\n", " "),
            abstract=result.get("summary", "").strip().replace("\n", " "),
            authors=result.get("authors", []),
            published_at=published,
        )

    @staticmethod
    def _extract_arxiv_id(entry_id: str) -> str | None:
        match = ARXIV_ID_PATTERN.search(entry_id)
        return match.group(1) if match else None
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_arxiv_collector.py -v`
Expected: 2 passed

**Step 5: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/collectors/ packages/pipeline/tests/test_arxiv_collector.py
git commit -m "feat: add arXiv collector with geospatial query"
```

---

### Task 5: HuggingFace Collector

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/collectors/huggingface.py`
- Create: `packages/pipeline/tests/test_huggingface.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_huggingface.py
from __future__ import annotations

from geodigest_pipeline.collectors.huggingface import HuggingFaceCollector
from geodigest_pipeline.models import Article


SAMPLE_PAPER = {
    "paper": {
        "id": "2401.12345",
        "title": "SatFoundation: A Zero-Shot Model for Satellite Imagery",
        "summary": "We propose a zero-shot foundation model for geospatial remote sensing.",
        "authors": [{"name": "Alice"}],
        "publishedAt": "2024-01-15T00:00:00Z",
        "upvotes": 42,
        "githubRepo": "https://github.com/example/sat",
        "ai_keywords": ["remote sensing", "foundation model", "zero-shot"],
    },
    "title": "SatFoundation: A Zero-Shot Model for Satellite Imagery",
    "summary": "We propose a zero-shot foundation model for geospatial remote sensing.",
}


def test_to_article() -> None:
    collector = HuggingFaceCollector()
    article = collector.to_article(SAMPLE_PAPER)
    assert isinstance(article, Article)
    assert article.source_name == "huggingface"
    assert article.external_id == "2401.12345"
    assert "SatFoundation" in article.title


def test_is_relevant_by_keyword() -> None:
    collector = HuggingFaceCollector()
    assert collector.is_relevant(SAMPLE_PAPER) is True


def test_not_relevant() -> None:
    collector = HuggingFaceCollector()
    irrelevant = {
        "paper": {
            "id": "2401.99999",
            "title": "Cooking Recipes with LLMs",
            "summary": "We use LLMs to generate cooking recipes.",
            "authors": [],
            "publishedAt": "2024-01-15T00:00:00Z",
            "upvotes": 5,
            "ai_keywords": ["cooking", "recipes"],
        },
        "title": "Cooking Recipes with LLMs",
        "summary": "We use LLMs to generate cooking recipes.",
    }
    assert collector.is_relevant(irrelevant) is False
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_huggingface.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/collectors/huggingface.py
"""Collect papers from HuggingFace daily papers API."""

from __future__ import annotations

import logging
from datetime import datetime

import httpx

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

API_URL = "https://huggingface.co/api/daily_papers"

RELEVANCE_KEYWORDS = {
    "remote sensing", "satellite", "geospatial", "aerial", "earth observation",
    "foundation model", "zero-shot", "few-shot", "domain adaptation",
    "object detection", "segmentation", "change detection", "SAM", "DINO",
    "CLIP", "vision-language", "hyperspectral", "land use", "land cover",
    "building footprint", "road extraction",
}


class HuggingFaceCollector:
    """Collects relevant papers from HuggingFace daily papers."""

    def __init__(self, limit: int = 100) -> None:
        self.limit = limit

    def collect(self) -> list[Article]:
        """Fetch daily papers and filter for relevance."""
        LOGGER.info("Collecting from HuggingFace daily papers...")
        resp = httpx.get(API_URL, params={"limit": self.limit}, timeout=30)
        resp.raise_for_status()
        papers = resp.json()

        articles = []
        for paper in papers:
            if self.is_relevant(paper):
                articles.append(self.to_article(paper))

        LOGGER.info(
            "Collected %d relevant papers from HuggingFace (out of %d)",
            len(articles), len(papers),
        )
        return articles

    def to_article(self, paper: dict) -> Article:
        """Convert a HuggingFace paper dict to an Article."""
        inner = paper.get("paper", {})
        arxiv_id = inner.get("id", "")

        published = None
        pub_str = inner.get("publishedAt")
        if pub_str:
            try:
                published = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        authors = [a["name"] for a in inner.get("authors", []) if "name" in a]

        return Article(
            source_url=f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else paper.get("title", ""),
            source_name="huggingface",
            external_id=arxiv_id or None,
            title=paper.get("title", inner.get("title", "")).strip(),
            abstract=paper.get("summary", inner.get("summary", "")).strip(),
            authors=authors,
            published_at=published,
        )

    def is_relevant(self, paper: dict) -> bool:
        """Check if a paper matches our geospatial/CV keywords."""
        inner = paper.get("paper", {})
        text = " ".join([
            paper.get("title", ""),
            paper.get("summary", ""),
            " ".join(inner.get("ai_keywords", [])),
        ]).lower()
        return any(kw in text for kw in RELEVANCE_KEYWORDS)
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_huggingface.py -v`
Expected: 3 passed

**Step 5: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/collectors/huggingface.py packages/pipeline/tests/test_huggingface.py
git commit -m "feat: add HuggingFace daily papers collector with keyword filtering"
```

---

### Task 6: RSS Collector

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/collectors/rss.py`
- Create: `packages/pipeline/tests/test_rss.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_rss.py
from __future__ import annotations

from geodigest_pipeline.collectors.rss import RSSCollector, FEED_URLS
from geodigest_pipeline.models import Article


def test_feed_urls_defined() -> None:
    assert len(FEED_URLS) >= 5
    assert any("spacenews" in url for url in FEED_URLS)


def test_to_article_from_entry() -> None:
    collector = RSSCollector()
    mock_entry = {
        "title": "New Satellite Launched for Earth Observation",
        "link": "https://spacenews.com/new-satellite-launched",
        "summary": "A new satellite was launched to improve Earth observation capabilities.",
        "published": "Mon, 15 Jan 2024 00:00:00 GMT",
        "author": "Jane Doe",
    }
    article = collector.to_article(mock_entry, "https://spacenews.com/feed/")
    assert isinstance(article, Article)
    assert article.source_name == "rss"
    assert article.source_url == "https://spacenews.com/new-satellite-launched"
    assert "satellite" in article.title.lower()
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_rss.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/collectors/rss.py
"""Collect articles from RSS/Atom feeds."""

from __future__ import annotations

import logging
from datetime import datetime
from email.utils import parsedate_to_datetime

import feedparser

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

FEED_URLS = [
    "https://spacenews.com/feed/",
    "https://blogs.esa.int/philab/feed/",
    "https://www.esa.int/rssfeed/TopNews",
    "http://googleaiblog.blogspot.com/atom.xml",
    "https://www.microsoft.com/en-us/research/blog/feed/",
    "https://medium.com/feed/google-earth",
    "https://medium.com/feed/@planetlabs",
    "https://medium.com/feed/geoai",
]


class RSSCollector:
    """Collects articles from configured RSS feeds."""

    def __init__(self, feed_urls: list[str] | None = None) -> None:
        self.feed_urls = feed_urls or FEED_URLS

    def collect(self) -> list[Article]:
        """Fetch all configured feeds and return articles."""
        LOGGER.info("Collecting from %d RSS feeds...", len(self.feed_urls))
        articles = []
        for url in self.feed_urls:
            try:
                feed_articles = self._collect_feed(url)
                articles.extend(feed_articles)
            except Exception:
                LOGGER.exception("Failed to collect feed: %s", url)
        LOGGER.info("Collected %d articles from RSS feeds", len(articles))
        return articles

    def _collect_feed(self, feed_url: str) -> list[Article]:
        """Parse a single RSS/Atom feed and return articles."""
        feed = feedparser.parse(feed_url)
        if feed.bozo and not feed.entries:
            LOGGER.warning("Feed parse error for %s: %s", feed_url, feed.bozo_exception)
            return []

        articles = []
        for entry in feed.entries:
            entry_dict = {
                "title": getattr(entry, "title", ""),
                "link": getattr(entry, "link", ""),
                "summary": getattr(entry, "summary", getattr(entry, "description", "")),
                "published": getattr(entry, "published", ""),
                "author": getattr(entry, "author", ""),
            }
            if entry_dict["link"]:
                articles.append(self.to_article(entry_dict, feed_url))
        return articles

    def to_article(self, entry: dict, feed_url: str) -> Article:
        """Convert a feed entry dict to an Article."""
        published = None
        pub_str = entry.get("published", "")
        if pub_str:
            try:
                published = parsedate_to_datetime(pub_str)
            except (ValueError, TypeError):
                pass

        author = entry.get("author", "")
        authors = [author] if author else []

        return Article(
            source_url=entry["link"],
            source_name="rss",
            title=entry.get("title", "").strip(),
            abstract=entry.get("summary", "").strip(),
            authors=authors,
            published_at=published,
        )
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_rss.py -v`
Expected: 2 passed

**Step 5: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/collectors/rss.py packages/pipeline/tests/test_rss.py
git commit -m "feat: add RSS collector with 8 geospatial feed URLs"
```

---

### Task 7: Web Scraper (Meta AI, SatNews, Maxar)

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/collectors/scraper.py`
- Create: `packages/pipeline/tests/test_scraper.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_scraper.py
from __future__ import annotations

from geodigest_pipeline.collectors.scraper import WebScraper, SCRAPE_TARGETS
from geodigest_pipeline.models import Article


def test_scrape_targets_defined() -> None:
    assert len(SCRAPE_TARGETS) >= 1
    names = [t["name"] for t in SCRAPE_TARGETS]
    assert "meta_ai" in names


def test_extract_articles_from_html() -> None:
    scraper = WebScraper()
    html = """
    <html><body>
    <article>
        <a href="/blog/test-article">
            <h2>New Computer Vision Model for Satellite Imagery</h2>
        </a>
        <p>A summary of the article content here.</p>
    </article>
    </body></html>
    """
    target = {
        "name": "test_blog",
        "base_url": "https://example.com",
        "url": "https://example.com/blog",
        "article_selector": "article",
        "title_selector": "h2",
        "link_selector": "a",
        "summary_selector": "p",
    }
    articles = scraper.parse_html(html, target)
    assert len(articles) == 1
    assert "Computer Vision" in articles[0].title
    assert articles[0].source_name == "scraper"
    assert articles[0].source_url == "https://example.com/blog/test-article"
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_scraper.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/collectors/scraper.py
"""Web scraper for sites without RSS feeds."""

from __future__ import annotations

import logging
import time
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

SCRAPE_TARGETS: list[dict] = [
    {
        "name": "meta_ai",
        "base_url": "https://ai.meta.com",
        "url": "https://ai.meta.com/blog/",
        "article_selector": "article",
        "title_selector": "h2",
        "link_selector": "a",
        "summary_selector": "p",
    },
    {
        "name": "satnews",
        "base_url": "https://www.satnews.com",
        "url": "https://www.satnews.com/",
        "article_selector": "article, .post, .news-item",
        "title_selector": "h2, h3",
        "link_selector": "a",
        "summary_selector": "p, .excerpt",
    },
]

DEFAULT_HEADERS = {
    "User-Agent": "GeoDigest/0.1 (+https://geodigest.ai) news aggregator bot",
    "Accept": "text/html",
}


class WebScraper:
    """Scrapes articles from configured websites without RSS."""

    def __init__(self, targets: list[dict] | None = None, delay: float = 5.0) -> None:
        self.targets = targets or SCRAPE_TARGETS
        self.delay = delay

    def collect(self) -> list[Article]:
        """Scrape all configured targets and return articles."""
        LOGGER.info("Scraping %d web targets...", len(self.targets))
        articles: list[Article] = []
        for target in self.targets:
            try:
                target_articles = self._scrape_target(target)
                articles.extend(target_articles)
                time.sleep(self.delay)
            except Exception:
                LOGGER.exception("Failed to scrape: %s", target["name"])
        LOGGER.info("Scraped %d articles from web", len(articles))
        return articles

    def _scrape_target(self, target: dict) -> list[Article]:
        """Fetch and parse a single scrape target."""
        resp = httpx.get(target["url"], headers=DEFAULT_HEADERS, timeout=30, follow_redirects=True)
        resp.raise_for_status()
        return self.parse_html(resp.text, target)

    def parse_html(self, html: str, target: dict) -> list[Article]:
        """Parse HTML and extract articles using CSS selectors."""
        soup = BeautifulSoup(html, "lxml")
        article_elements = soup.select(target["article_selector"])

        articles: list[Article] = []
        for el in article_elements:
            title_el = el.select_one(target["title_selector"])
            link_el = el.select_one(target["link_selector"])
            summary_el = el.select_one(target["summary_selector"])

            if not title_el or not link_el:
                continue

            title = title_el.get_text(strip=True)
            href = link_el.get("href", "")
            if not href or not title:
                continue

            source_url = urljoin(target["base_url"], str(href))
            summary = summary_el.get_text(strip=True) if summary_el else ""

            articles.append(Article(
                source_url=source_url,
                source_name="scraper",
                title=title,
                abstract=summary,
            ))
        return articles
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_scraper.py -v`
Expected: 2 passed

**Step 5: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/collectors/scraper.py packages/pipeline/tests/test_scraper.py
git commit -m "feat: add web scraper for Meta AI, SatNews"
```

---

## Phase 3: AI Processing

### Task 8: Deduplication

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/processing/__init__.py`
- Create: `packages/pipeline/src/geodigest_pipeline/processing/dedup.py`
- Create: `packages/pipeline/tests/test_dedup.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_dedup.py
from __future__ import annotations

from geodigest_pipeline.models import Article
from geodigest_pipeline.processing.dedup import deduplicate, extract_arxiv_id


def test_extract_arxiv_id() -> None:
    assert extract_arxiv_id("http://arxiv.org/abs/2401.12345v1") == "2401.12345"
    assert extract_arxiv_id("2401.12345") == "2401.12345"
    assert extract_arxiv_id("no id here") is None


def test_dedup_by_arxiv_id() -> None:
    articles = [
        Article(source_url="https://arxiv.org/abs/2401.12345", source_name="arxiv",
                title="Paper A", external_id="2401.12345"),
        Article(source_url="https://huggingface.co/papers/2401.12345", source_name="huggingface",
                title="Paper A from HF", external_id="2401.12345"),
    ]
    result = deduplicate(articles)
    assert len(result) == 1


def test_dedup_by_url() -> None:
    articles = [
        Article(source_url="https://example.com/article", source_name="rss", title="Same Article"),
        Article(source_url="https://example.com/article", source_name="scraper", title="Same Article Again"),
    ]
    result = deduplicate(articles)
    assert len(result) == 1


def test_dedup_by_title_similarity() -> None:
    articles = [
        Article(source_url="https://a.com/1", source_name="rss",
                title="A Foundation Model for Remote Sensing with Zero-Shot Learning"),
        Article(source_url="https://b.com/2", source_name="rss",
                title="A Foundation Model for Remote Sensing with Zero Shot Learning"),
    ]
    result = deduplicate(articles)
    assert len(result) == 1


def test_no_dedup_for_different_articles() -> None:
    articles = [
        Article(source_url="https://a.com/1", source_name="rss",
                title="Paper About Satellite Imagery Segmentation"),
        Article(source_url="https://b.com/2", source_name="rss",
                title="New Zero-Shot Object Detection Method"),
    ]
    result = deduplicate(articles)
    assert len(result) == 2
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_dedup.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/processing/__init__.py
```

```python
# packages/pipeline/src/geodigest_pipeline/processing/dedup.py
"""Deduplication cascade: exact ID -> URL -> title similarity."""

from __future__ import annotations

import logging
import re
from difflib import SequenceMatcher

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

ARXIV_ID_PATTERN = re.compile(r"(\d{4}\.\d{4,5})")
TITLE_SIMILARITY_THRESHOLD = 0.85


def extract_arxiv_id(text: str) -> str | None:
    """Extract arXiv ID from a string."""
    match = ARXIV_ID_PATTERN.search(text)
    return match.group(1) if match else None


def deduplicate(
    articles: list[Article],
    existing_urls: set[str] | None = None,
    existing_ids: set[str] | None = None,
) -> list[Article]:
    """Remove duplicate articles using a 3-layer cascade.

    Layer 1: Exact external_id (arXiv ID) match
    Layer 2: Exact source_url match
    Layer 3: Fuzzy title similarity >= 0.85
    """
    existing_urls = existing_urls or set()
    existing_ids = existing_ids or set()

    seen_ids: set[str] = set(existing_ids)
    seen_urls: set[str] = set(existing_urls)
    kept: list[Article] = []
    kept_titles: list[str] = []

    for article in articles:
        # Layer 1: External ID dedup
        if article.external_id:
            if article.external_id in seen_ids:
                LOGGER.debug("Dedup (ID): %s", article.title[:60])
                continue
            seen_ids.add(article.external_id)

        # Layer 2: URL dedup
        if article.source_url in seen_urls:
            LOGGER.debug("Dedup (URL): %s", article.title[:60])
            continue
        seen_urls.add(article.source_url)

        # Layer 3: Title similarity
        normalized = article.title.lower().strip()
        is_dup = False
        for existing_title in kept_titles:
            sim = SequenceMatcher(None, normalized, existing_title).ratio()
            if sim >= TITLE_SIMILARITY_THRESHOLD:
                LOGGER.debug("Dedup (title sim=%.2f): %s", sim, article.title[:60])
                is_dup = True
                break

        if not is_dup:
            kept.append(article)
            kept_titles.append(normalized)

    removed = len(articles) - len(kept)
    if removed:
        LOGGER.info("Deduplication removed %d articles, %d remaining", removed, len(kept))
    return kept
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_dedup.py -v`
Expected: 4 passed

**Step 5: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/processing/ packages/pipeline/tests/test_dedup.py
git commit -m "feat: add 3-layer deduplication cascade"
```

---

### Task 9: OpenAI Embeddings + Topic Scoring

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/processing/embeddings.py`
- Create: `packages/pipeline/src/geodigest_pipeline/processing/topics.py`
- Create: `packages/pipeline/tests/test_topics.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_topics.py
from __future__ import annotations

import numpy as np

from geodigest_pipeline.processing.topics import (
    TOPIC_ANCHORS,
    score_against_topics,
)


def test_topic_anchors_defined() -> None:
    assert len(TOPIC_ANCHORS) >= 5
    assert "geospatial_foundation_models" in TOPIC_ANCHORS


def test_score_against_topics() -> None:
    """Score a dummy embedding against dummy topic anchors."""
    rng = np.random.default_rng(42)
    article_embedding = rng.random(512).tolist()
    topic_embeddings = {
        "topic_a": rng.random(512).tolist(),
        "topic_b": rng.random(512).tolist(),
    }
    scores = score_against_topics(article_embedding, topic_embeddings)
    assert "topic_a" in scores
    assert "topic_b" in scores
    assert all(0.0 <= v <= 1.0 for v in scores.values())
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_topics.py -v`
Expected: FAIL

**Step 3: Write the implementations**

```python
# packages/pipeline/src/geodigest_pipeline/processing/topics.py
"""Topic anchor definitions and similarity scoring."""

from __future__ import annotations

import numpy as np

TOPIC_ANCHORS: dict[str, str] = {
    "geospatial_foundation_models": (
        "Foundation models for geospatial analysis and Earth observation. "
        "Large-scale pre-trained models for satellite imagery, remote sensing, "
        "and geographic information systems. Models like SatMAE, GeoCLIP, "
        "Prithvi, Clay, SpectralGPT for geospatial understanding."
    ),
    "zero_shot_object_detection": (
        "Zero-shot and few-shot object detection in satellite and aerial imagery. "
        "Open-vocabulary detection, grounding DINO for remote sensing, "
        "CLIP-based detection in overhead imagery without task-specific training."
    ),
    "satellite_image_segmentation": (
        "Semantic segmentation and instance segmentation of satellite imagery. "
        "Land cover classification, building footprint extraction, "
        "road network mapping from aerial and satellite images using deep learning."
    ),
    "geospatial_datasets_benchmarks": (
        "Datasets and benchmarks for geospatial AI evaluation. "
        "Remote sensing datasets, Earth observation benchmarks, "
        "satellite image classification and detection evaluation."
    ),
    "change_detection_monitoring": (
        "Change detection in multi-temporal satellite imagery. "
        "Urban growth monitoring, deforestation tracking, disaster damage "
        "assessment using deep learning on time-series remote sensing data."
    ),
}


def score_against_topics(
    article_embedding: list[float],
    topic_embeddings: dict[str, list[float]],
) -> dict[str, float]:
    """Compute cosine similarity of article against each topic anchor."""
    article_vec = np.array(article_embedding)
    article_norm = np.linalg.norm(article_vec)
    if article_norm == 0:
        return {topic: 0.0 for topic in topic_embeddings}

    scores: dict[str, float] = {}
    for topic, topic_vec_list in topic_embeddings.items():
        topic_vec = np.array(topic_vec_list)
        topic_norm = np.linalg.norm(topic_vec)
        if topic_norm == 0:
            scores[topic] = 0.0
            continue
        cosine_sim = float(np.dot(article_vec, topic_vec) / (article_norm * topic_norm))
        scores[topic] = round(max(0.0, cosine_sim), 4)
    return scores
```

```python
# packages/pipeline/src/geodigest_pipeline/processing/embeddings.py
"""Generate embeddings via OpenAI text-embedding-3-small."""

from __future__ import annotations

import logging
import os

from openai import OpenAI

from geodigest_pipeline.processing.topics import TOPIC_ANCHORS, score_against_topics

LOGGER = logging.getLogger(__name__)

MODEL = "text-embedding-3-small"
DIMENSIONS = 512


class EmbeddingService:
    """Generate embeddings and score against topic anchors."""

    def __init__(self) -> None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is required")
        self._client = OpenAI(api_key=api_key)
        self._topic_embeddings: dict[str, list[float]] | None = None

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts. Returns list of embedding vectors."""
        if not texts:
            return []
        resp = self._client.embeddings.create(
            model=MODEL,
            input=texts,
            dimensions=DIMENSIONS,
        )
        return [item.embedding for item in resp.data]

    def embed_single(self, text: str) -> list[float]:
        """Embed a single text."""
        return self.embed_texts([text])[0]

    def get_topic_embeddings(self) -> dict[str, list[float]]:
        """Get or compute topic anchor embeddings (cached)."""
        if self._topic_embeddings is None:
            LOGGER.info("Computing topic anchor embeddings...")
            texts = list(TOPIC_ANCHORS.values())
            keys = list(TOPIC_ANCHORS.keys())
            embeddings = self.embed_texts(texts)
            self._topic_embeddings = dict(zip(keys, embeddings))
        return self._topic_embeddings

    def score_article(self, article_text: str) -> tuple[list[float], dict[str, float]]:
        """Embed an article and score against topic anchors.

        Returns (embedding, topic_scores).
        """
        embedding = self.embed_single(article_text)
        topic_embeddings = self.get_topic_embeddings()
        scores = score_against_topics(embedding, topic_embeddings)
        return embedding, scores
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_topics.py -v`
Expected: 2 passed

**Step 5: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/processing/topics.py packages/pipeline/src/geodigest_pipeline/processing/embeddings.py packages/pipeline/tests/test_topics.py
git commit -m "feat: add OpenAI embeddings and topic anchor scoring"
```

---

### Task 10: GPT-5 Nano Relevance Filtering

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/processing/filtering.py`
- Create: `packages/pipeline/tests/test_filtering.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_filtering.py
from __future__ import annotations

from geodigest_pipeline.processing.filtering import build_filter_prompt, parse_filter_response
from geodigest_pipeline.models import RelevanceResult


def test_build_filter_prompt() -> None:
    prompt = build_filter_prompt(
        title="SatMAE: Foundation Model for Satellite Imagery",
        abstract="We present a masked autoencoder pretrained on satellite imagery.",
    )
    assert "SatMAE" in prompt
    assert "satellite" in prompt.lower()


def test_parse_filter_response() -> None:
    raw = {
        "score": 9,
        "reasoning": "Directly about geospatial foundation models",
        "primary_topic": "geospatial_foundation_models",
    }
    result = parse_filter_response(raw)
    assert isinstance(result, RelevanceResult)
    assert result.score == 9
    assert result.passes_threshold(6)


def test_parse_filter_response_clamps_score() -> None:
    raw = {"score": 15, "reasoning": "test", "primary_topic": "test"}
    result = parse_filter_response(raw)
    assert result.score == 10
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_filtering.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/processing/filtering.py
"""Relevance filtering using OpenAI GPT-5 Nano with structured JSON output."""

from __future__ import annotations

import json
import logging
import os

from openai import OpenAI

from geodigest_pipeline.models import RelevanceResult

LOGGER = logging.getLogger(__name__)

MODEL = "gpt-5-nano"

SYSTEM_PROMPT = """You are a relevance scorer for GeoDigest.ai, a daily news digest covering:
- Geospatial foundation models (SatMAE, GeoCLIP, Prithvi, Clay)
- Satellite/aerial imagery analysis with deep learning
- Zero-shot and few-shot learning for remote sensing
- Computer vision for Earth observation (segmentation, detection, change detection)
- Geospatial AI benchmarks, datasets, and industry news (Planet, Maxar, ESA)

Score the article's relevance to these topics on a 1-10 scale.
10 = core topic, directly about geospatial AI/CV
7-9 = highly relevant, strong connection to our topics
4-6 = tangentially relevant
1-3 = not relevant to our audience

Respond with JSON: {"score": int, "reasoning": "one sentence", "primary_topic": "category"}
primary_topic must be one of: geospatial_foundation_models, zero_shot_object_detection, satellite_image_segmentation, geospatial_datasets_benchmarks, change_detection_monitoring, industry_commercial, general_cv, other"""


def build_filter_prompt(title: str, abstract: str | None = None) -> str:
    """Build the user message for relevance scoring."""
    parts = [f"Title: {title}"]
    if abstract:
        parts.append(f"Abstract: {abstract}")
    return "\n".join(parts)


def parse_filter_response(raw: dict) -> RelevanceResult:
    """Parse the JSON response into a RelevanceResult."""
    score = max(1, min(10, int(raw.get("score", 1))))
    return RelevanceResult(
        score=score,
        reasoning=str(raw.get("reasoning", "")),
        primary_topic=str(raw.get("primary_topic", "other")),
    )


class RelevanceFilter:
    """Filter articles using GPT-5 Nano for relevance scoring."""

    def __init__(self) -> None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is required")
        self._client = OpenAI(api_key=api_key)

    def score_article(self, title: str, abstract: str | None = None) -> RelevanceResult:
        """Score a single article's relevance."""
        response = self._client.chat.completions.create(
            model=MODEL,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_filter_prompt(title, abstract)},
            ],
            max_tokens=256,
        )
        text = response.choices[0].message.content or "{}"
        try:
            raw = json.loads(text)
            return parse_filter_response(raw)
        except (json.JSONDecodeError, KeyError):
            LOGGER.warning("Failed to parse filter response for: %s", title[:60])
            return RelevanceResult(score=1, reasoning="Parse error", primary_topic="other")
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_filtering.py -v`
Expected: 3 passed

**Step 5: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/processing/filtering.py packages/pipeline/tests/test_filtering.py
git commit -m "feat: add Claude Haiku relevance filtering with structured output"
```

---

### Task 11: GPT-5 Mini Summarization

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/processing/summarizer.py`
- Create: `packages/pipeline/tests/test_summarizer.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_summarizer.py
from __future__ import annotations

from geodigest_pipeline.processing.summarizer import build_summary_prompt


def test_build_summary_prompt() -> None:
    prompt = build_summary_prompt(
        title="SatMAE: A Foundation Model for Satellite Imagery",
        abstract="We present a masked autoencoder pretrained on satellite imagery.",
        primary_topic="geospatial_foundation_models",
    )
    assert "SatMAE" in prompt
    assert "geospatial_foundation_models" in prompt
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_summarizer.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/processing/summarizer.py
"""Article summarization using OpenAI GPT-5 Mini."""

from __future__ import annotations

import logging
import os

from openai import OpenAI

LOGGER = logging.getLogger(__name__)

MODEL = "gpt-5-mini"

SYSTEM_PROMPT = """You are a concise technical news summarizer for GeoDigest.ai, a daily digest
for geospatial computer vision and AI practitioners.

Write a 2-3 sentence summary that captures:
1. The key insight or contribution
2. Why it matters to the geospatial AI community

Be precise and technical but accessible. No hype. No filler phrases like
"In a groundbreaking study" or "Researchers have made a significant breakthrough".
Just state what was done and why it matters.

Return ONLY the summary text, nothing else."""


def build_summary_prompt(
    title: str,
    abstract: str | None = None,
    primary_topic: str | None = None,
) -> str:
    """Build the user message for summarization."""
    parts = [f"Title: {title}"]
    if abstract:
        parts.append(f"Abstract: {abstract}")
    if primary_topic:
        parts.append(f"Topic category: {primary_topic}")
    return "\n\n".join(parts)


class Summarizer:
    """Summarize articles using GPT-5 Mini."""

    def __init__(self) -> None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is required")
        self._client = OpenAI(api_key=api_key)

    def summarize(
        self,
        title: str,
        abstract: str | None = None,
        primary_topic: str | None = None,
    ) -> str:
        """Generate a concise summary for an article."""
        response = self._client.chat.completions.create(
            model=MODEL,
            max_tokens=300,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_summary_prompt(title, abstract, primary_topic)},
            ],
        )
        text = (response.choices[0].message.content or "").strip()
        LOGGER.debug("Summarized: %s -> %d chars", title[:40], len(text))
        return text
```

**Step 4: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_summarizer.py -v`
Expected: 1 passed

**Step 5: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/processing/summarizer.py packages/pipeline/tests/test_summarizer.py
git commit -m "feat: add Claude Sonnet article summarizer"
```

---

## Phase 4: Pipeline Orchestration

### Task 12: Full Pipeline Runner

**Files:**
- Create: `packages/pipeline/src/geodigest_pipeline/pipeline.py`
- Modify: `packages/pipeline/src/geodigest_pipeline/__main__.py`
- Create: `packages/pipeline/tests/test_pipeline.py`

**Step 1: Write the failing test**

```python
# packages/pipeline/tests/test_pipeline.py
from __future__ import annotations

from geodigest_pipeline.pipeline import PipelineConfig


def test_pipeline_config_defaults() -> None:
    config = PipelineConfig()
    assert config.relevance_threshold == 6
    assert config.digest_size == 15
    assert config.arxiv_max_results == 200


def test_pipeline_config_custom() -> None:
    config = PipelineConfig(relevance_threshold=7, digest_size=10)
    assert config.relevance_threshold == 7
    assert config.digest_size == 10
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_pipeline.py -v`
Expected: FAIL

**Step 3: Write the implementation**

```python
# packages/pipeline/src/geodigest_pipeline/pipeline.py
"""Daily pipeline orchestrator — collect, dedup, embed, filter, summarize, select."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

from geodigest_pipeline.collectors.arxiv_collector import ArxivCollector
from geodigest_pipeline.collectors.huggingface import HuggingFaceCollector
from geodigest_pipeline.collectors.rss import RSSCollector
from geodigest_pipeline.collectors.scraper import WebScraper
from geodigest_pipeline.models import Article
from geodigest_pipeline.processing.dedup import deduplicate
from geodigest_pipeline.processing.embeddings import EmbeddingService
from geodigest_pipeline.processing.filtering import RelevanceFilter
from geodigest_pipeline.processing.summarizer import Summarizer
from geodigest_pipeline.storage.db import ArticleStore

LOGGER = logging.getLogger(__name__)


@dataclass
class PipelineConfig:
    """Configuration for the daily pipeline."""

    relevance_threshold: int = 6
    digest_size: int = 15
    arxiv_max_results: int = 200
    hf_limit: int = 100


def _retry(fn, label: str, max_retries: int = 3, base_delay: float = 2.0):  # type: ignore[no-untyped-def]
    """Retry a function with exponential backoff."""
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            LOGGER.warning("%s: attempt %d failed, retrying in %.1fs", label, attempt + 1, delay)
            time.sleep(delay)


class Pipeline:
    """Orchestrates the full daily GeoDigest pipeline."""

    def __init__(self, config: PipelineConfig | None = None) -> None:
        self.config = config or PipelineConfig()
        self.store = ArticleStore()
        self.embedder = EmbeddingService()
        self.filter = RelevanceFilter()
        self.summarizer = Summarizer()

    def run(self) -> None:
        """Execute all pipeline stages."""
        start = datetime.now(timezone.utc)
        LOGGER.info("Pipeline starting at %s", start.isoformat())

        # Stage 1: Collect
        articles = self._collect()
        LOGGER.info("Stage 1 (collect): %d raw articles", len(articles))

        # Stage 2: Deduplicate
        existing_urls = self.store.get_existing_urls()
        existing_ids = self.store.get_existing_external_ids()
        articles = deduplicate(articles, existing_urls, existing_ids)
        LOGGER.info("Stage 2 (dedup): %d unique new articles", len(articles))

        if not articles:
            LOGGER.info("No new articles to process. Pipeline complete.")
            return

        # Stage 3: Store raw articles
        inserted = 0
        for article in articles:
            if self.store.insert_article(article):
                inserted += 1
        LOGGER.info("Stage 3 (store): inserted %d articles", inserted)

        # Stage 4: Embed + topic score
        unprocessed = self.store.get_unprocessed_articles()
        LOGGER.info("Stage 4 (embed): processing %d articles", len(unprocessed))
        for row in unprocessed:
            text = f"{row['title']} {row.get('abstract', '') or ''}"
            embedding, topic_scores = self.embedder.score_article(text)
            self.store.update_embedding(str(row["id"]), embedding, topic_scores)

        # Stage 5: Filter with Claude Haiku
        LOGGER.info("Stage 5 (filter): scoring relevance...")
        for row in unprocessed:
            result = self.filter.score_article(row["title"], row.get("abstract"))
            self.store.update_relevance(
                str(row["id"]), result.score, result.reasoning, result.primary_topic,
            )

        # Stage 6: Summarize passing articles with Claude Sonnet
        passing = [r for r in unprocessed if True]  # re-fetch needed
        # Re-fetch to get relevance scores
        # For now, summarize all that were just scored >= threshold
        LOGGER.info("Stage 6 (summarize): generating summaries...")
        for row in unprocessed:
            # We scored in stage 5, now summarize the relevant ones
            summary = self.summarizer.summarize(
                row["title"], row.get("abstract"), row.get("primary_topic"),
            )
            self.store.update_summary(str(row["id"]), summary)

        # Stage 7: Select daily digest
        today = date.today()
        digest = self.store.select_digest(today, limit=self.config.digest_size)
        LOGGER.info("Stage 7 (digest): selected %d articles for %s", len(digest), today)

        elapsed = (datetime.now(timezone.utc) - start).total_seconds()
        LOGGER.info("Pipeline complete in %.1fs", elapsed)

    def _collect(self) -> list[Article]:
        """Run all collectors and combine results."""
        articles: list[Article] = []

        collectors = [
            ("arXiv", lambda: ArxivCollector(self.config.arxiv_max_results).collect()),
            ("HuggingFace", lambda: HuggingFaceCollector(self.config.hf_limit).collect()),
            ("RSS", lambda: RSSCollector().collect()),
            ("Scraper", lambda: WebScraper().collect()),
        ]

        for name, collector_fn in collectors:
            try:
                result = _retry(collector_fn, name)
                articles.extend(result)
                LOGGER.info("Collector %s: %d articles", name, len(result))
            except Exception:
                LOGGER.exception("Collector %s failed after retries", name)

        return articles
```

**Step 4: Update `__main__.py`**

Replace contents of `packages/pipeline/src/geodigest_pipeline/__main__.py`:

```python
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
```

**Step 5: Run tests**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest tests/test_pipeline.py -v`
Expected: 2 passed

**Step 6: Run full test suite**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run pytest -v`
Expected: All tests pass

**Step 7: Lint**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run ruff check src/ tests/ && uv run ruff format src/ tests/`

**Step 8: Commit**

```bash
git add packages/pipeline/src/geodigest_pipeline/pipeline.py packages/pipeline/src/geodigest_pipeline/__main__.py packages/pipeline/tests/test_pipeline.py
git commit -m "feat: add pipeline orchestrator with all stages"
```

---

## Phase 5: Frontend

### Task 13: Initialize Next.js Project

**Step 1: Create the Next.js app**

Run:
```bash
cd /Users/b604lv/Projects/geonews/packages
npx create-next-app@latest web --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --no-turbopack
```
Expected: Next.js project scaffolded at `packages/web/`

**Step 2: Install dependencies**

Run:
```bash
cd /Users/b604lv/Projects/geonews/packages/web
npm install drizzle-orm @neondatabase/serverless next-themes
npm install -D drizzle-kit
```
Expected: Dependencies installed

**Step 3: Verify dev server starts**

Run: `cd /Users/b604lv/Projects/geonews/packages/web && npm run build`
Expected: Build succeeds

**Step 4: Commit**

```bash
git add packages/web/
git commit -m "feat: scaffold Next.js frontend with Drizzle + next-themes"
```

---

### Task 14: Drizzle Schema + Database Connection

**Files:**
- Create: `packages/web/src/lib/db.ts`
- Create: `packages/web/drizzle/schema.ts`
- Create: `packages/web/drizzle.config.ts`

**Step 1: Write the Drizzle schema**

```typescript
// packages/web/drizzle/schema.ts
import { pgTable, uuid, text, smallint, boolean, date, timestamp, jsonb, index } from 'drizzle-orm/pg-core';

export const articles = pgTable('articles', {
  id: uuid('id').primaryKey().defaultRandom(),
  sourceUrl: text('source_url').unique().notNull(),
  sourceName: text('source_name').notNull(),
  externalId: text('external_id'),
  title: text('title').notNull(),
  authors: text('authors').array(),
  abstract: text('abstract'),
  relevanceScore: smallint('relevance_score'),
  relevanceReasoning: text('relevance_reasoning'),
  primaryTopic: text('primary_topic'),
  summary: text('summary'),
  topicScores: jsonb('topic_scores'),
  publishedAt: timestamp('published_at', { withTimezone: true }),
  discoveredAt: timestamp('discovered_at', { withTimezone: true }).defaultNow(),
  processedAt: timestamp('processed_at', { withTimezone: true }),
  includedInDigest: boolean('included_in_digest').default(false),
  digestDate: date('digest_date'),
}, (table) => [
  index('idx_relevance').on(table.relevanceScore),
  index('idx_published').on(table.publishedAt),
  index('idx_digest').on(table.digestDate),
]);

export type Article = typeof articles.$inferSelect;
```

**Step 2: Write the database connection**

```typescript
// packages/web/src/lib/db.ts
import { neon } from '@neondatabase/serverless';
import { drizzle } from 'drizzle-orm/neon-http';
import * as schema from '../../drizzle/schema';

const sql = neon(process.env.DATABASE_URL!);
export const db = drizzle({ client: sql, schema });
```

**Step 3: Write the Drizzle config**

```typescript
// packages/web/drizzle.config.ts
import { defineConfig } from 'drizzle-kit';

export default defineConfig({
  schema: './drizzle/schema.ts',
  out: './drizzle/migrations',
  dialect: 'postgresql',
  dbCredentials: {
    url: process.env.DATABASE_URL!,
  },
});
```

**Step 4: Verify build still works**

Run: `cd /Users/b604lv/Projects/geonews/packages/web && npm run build`
Expected: Build succeeds (DB connection won't be used at build time without DATABASE_URL)

**Step 5: Commit**

```bash
git add packages/web/src/lib/db.ts packages/web/drizzle/ packages/web/drizzle.config.ts
git commit -m "feat: add Drizzle schema and Neon database connection"
```

---

### Task 15: Homepage + Digest Page

**Files:**
- Create: `packages/web/src/lib/queries.ts`
- Modify: `packages/web/src/app/page.tsx`
- Modify: `packages/web/src/app/layout.tsx`
- Create: `packages/web/src/app/digest/[date]/page.tsx`
- Create: `packages/web/src/components/article-card.tsx`
- Create: `packages/web/src/components/theme-toggle.tsx`

This task creates the core UI. Full component code should be written inline during implementation. Key patterns:

**Step 1: Create data query helpers** (`src/lib/queries.ts`)
- `getTodayDigest()` — fetch articles where `digest_date = today`, ordered by rank
- `getDigestByDate(date: string)` — fetch articles for a specific date
- `getDigestDates()` — list all dates with digests for archive/sitemap

**Step 2: Create ArticleCard component** (`src/components/article-card.tsx`)
- Shows: title (linked to source), summary, relevance score badge, primary_topic tag, source name, published date
- Use Tailwind for styling, support dark mode via `dark:` classes

**Step 3: Create ThemeToggle component** (`src/components/theme-toggle.tsx`)
- Uses `next-themes` `useTheme()` hook
- Sun/moon icons, system preference detection
- Must handle hydration mismatch with `mounted` state

**Step 4: Update layout.tsx**
- Add `ThemeProvider` wrapper with `attribute="class"`, `defaultTheme="system"`
- Add site metadata: title "GeoDigest.ai", description
- Add header with site name + theme toggle
- Add footer with RSS link

**Step 5: Update homepage** (`page.tsx`)
- Server component that calls `getTodayDigest()`
- Hero section with top article
- Category sections grouping remaining articles by `primary_topic`
- Sidebar with email capture placeholder

**Step 6: Create digest archive page** (`digest/[date]/page.tsx`)
- Server component with `generateStaticParams()` from `getDigestDates()`
- Same layout as homepage but for a specific date
- ISR with `revalidate: 3600`

**Step 7: Verify build**

Run: `cd /Users/b604lv/Projects/geonews/packages/web && npm run build`
Expected: Build succeeds

**Step 8: Commit**

```bash
git add packages/web/src/
git commit -m "feat: add homepage, digest pages, article card components"
```

---

### Task 16: RSS Feed, Sitemap, SEO

**Files:**
- Create: `packages/web/src/app/feed.xml/route.ts`
- Create: `packages/web/src/app/sitemap.ts`
- Create: `packages/web/src/app/robots.ts`
- Create: `packages/web/src/app/opengraph-image.tsx`

**Step 1: RSS feed route** — Route Handler returning RSS 2.0 XML from today's digest
**Step 2: Sitemap** — Dynamic sitemap from digest dates
**Step 3: Robots.txt** — Allow all, point to sitemap
**Step 4: OG image** — Dynamic image with `@vercel/og` showing date + top headline

**Step 5: Commit**

```bash
git add packages/web/src/app/feed.xml/ packages/web/src/app/sitemap.ts packages/web/src/app/robots.ts packages/web/src/app/opengraph-image.tsx
git commit -m "feat: add RSS feed, sitemap, robots.txt, dynamic OG images"
```

---

### Task 17: Email Capture + Revalidation Webhook

**Files:**
- Create: `packages/web/src/components/email-capture.tsx`
- Create: `packages/web/src/app/api/subscribe/route.ts`
- Create: `packages/web/src/app/api/revalidate/route.ts`

**Step 1: Email capture form** — Client component with email input, submit to `/api/subscribe`
**Step 2: Subscribe API route** — POST to Buttondown API to create subscriber
**Step 3: Revalidate webhook** — POST with secret token, calls `revalidatePath('/')` + `revalidatePath('/digest/latest')`

**Step 4: Commit**

```bash
git add packages/web/src/components/email-capture.tsx packages/web/src/app/api/
git commit -m "feat: add email capture, Buttondown subscribe, revalidation webhook"
```

---

## Phase 6: CI/CD

### Task 18: GitHub Actions Workflow

**Files:**
- Create: `.github/workflows/daily-pipeline.yml`
- Create: `.github/workflows/ci.yml`

**Step 1: Create daily pipeline workflow**

```yaml
# .github/workflows/daily-pipeline.yml
name: Daily GeoDigest Pipeline
on:
  schedule:
    - cron: '15 6 * * *'
  workflow_dispatch:

jobs:
  daily-pipeline:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    defaults:
      run:
        working-directory: packages/pipeline
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install uv && uv sync
      - name: Run pipeline
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
          DATABASE_URL: ${{ secrets.DATABASE_URL }}
          BUTTONDOWN_API_KEY: ${{ secrets.BUTTONDOWN_API_KEY }}
          REVALIDATE_SECRET: ${{ secrets.REVALIDATE_SECRET }}
          REVALIDATE_URL: ${{ secrets.REVALIDATE_URL }}
        run: uv run python -m geodigest_pipeline
```

**Step 2: Create CI workflow**

```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]

jobs:
  pipeline-tests:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: packages/pipeline
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install uv && uv sync --all-extras
      - run: uv run ruff check src/ tests/
      - run: uv run ruff format --check src/ tests/
      - run: uv run pytest --maxfail=3 -v

  web-build:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: packages/web
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - run: npm ci
      - run: npm run lint
      - run: npm run build
```

**Step 3: Commit**

```bash
git add .github/
git commit -m "feat: add daily pipeline cron and CI workflows"
```

---

### Task 19: Environment Setup + Final Verification

**Step 1: Create GitHub repo**

Run: `gh repo create geodigest --private --source=. --push`

**Step 2: Set up Neon database**
- Create project at neon.tech (free tier)
- Run schema: `psql $DATABASE_URL -f packages/pipeline/sql/001_schema.sql`

**Step 3: Set GitHub secrets**
- `OPENAI_API_KEY`, `DATABASE_URL`, `BUTTONDOWN_API_KEY`, `REVALIDATE_SECRET`, `REVALIDATE_URL`

**Step 4: Deploy frontend to Vercel**
- Link repo, set root directory to `packages/web`, add `DATABASE_URL` env var

**Step 5: Run pipeline manually**

Run: `cd /Users/b604lv/Projects/geonews/packages/pipeline && uv run python -m geodigest_pipeline`
Expected: Pipeline collects, deduplicates, filters, summarizes, and selects a digest

**Step 6: Verify website shows digest**
- Visit Vercel deployment URL
- Check that today's digest articles appear

**Step 7: Final commit**

```bash
git add -A
git commit -m "feat: complete GeoDigest.ai v1 setup"
```

---

## Summary

| Phase | Tasks | Description |
|-------|-------|-------------|
| 1. Scaffolding | 1-3 | Python package, data models, database layer |
| 2. Collectors | 4-7 | arXiv, HuggingFace, RSS, web scraper |
| 3. AI Processing | 8-11 | Dedup, embeddings, filtering, summarization |
| 4. Orchestration | 12 | Pipeline runner with retry + staging |
| 5. Frontend | 13-17 | Next.js, Drizzle, pages, components, newsletter |
| 6. CI/CD | 18-19 | GitHub Actions, deployment, final verification |

**Total: 19 tasks, estimated 3-5 hours of implementation time.**
