"""Daily pipeline orchestrator -- collect, dedup, embed, filter, summarize, select."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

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


def _retry(
    fn: Any,
    label: str,
    max_retries: int = 3,
    base_delay: float = 2.0,
) -> Any:
    """Retry a function with exponential backoff."""
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2**attempt)
            LOGGER.warning("%s: attempt %d failed, retrying in %.1fs", label, attempt + 1, delay)
            time.sleep(delay)
    return None  # unreachable, but satisfies type checker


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
        start = datetime.now(UTC)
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

        # Stage 5: Filter with GPT-5 Nano
        LOGGER.info("Stage 5 (filter): scoring relevance...")
        for row in unprocessed:
            result = self.filter.score_article(row["title"], row.get("abstract"))
            self.store.update_relevance(
                str(row["id"]),
                result.score,
                result.reasoning,
                result.primary_topic,
            )

        # Stage 6: Summarize passing articles with GPT-5 Mini
        LOGGER.info("Stage 6 (summarize): generating summaries...")
        for row in unprocessed:
            summary = self.summarizer.summarize(
                row["title"],
                row.get("abstract"),
                row.get("primary_topic"),
            )
            self.store.update_summary(str(row["id"]), summary)

        # Stage 7: Select daily digest
        today = date.today()
        digest = self.store.select_digest(today, limit=self.config.digest_size)
        LOGGER.info("Stage 7 (digest): selected %d articles for %s", len(digest), today)

        elapsed = (datetime.now(UTC) - start).total_seconds()
        LOGGER.info("Pipeline complete in %.1fs", elapsed)

    def _collect(self) -> list[Article]:
        """Run all collectors and combine results."""
        articles: list[Article] = []

        collectors: list[tuple[str, Any]] = [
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
