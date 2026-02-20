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
from geodigest_pipeline.processing.topics import score_against_topics
from geodigest_pipeline.storage.db import ArticleStore

LOGGER = logging.getLogger(__name__)

EMBED_BATCH_SIZE = 16
MAX_EMBED_CHARS = 2000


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

    def run(self) -> None:
        """Execute all pipeline stages."""
        start = datetime.now(UTC)
        LOGGER.info("Pipeline starting at %s", start.isoformat())

        # Stage 1: Collect
        articles = self._collect()
        LOGGER.info("Stage 1 (collect): %d raw articles", len(articles))

        # Use a single DB connection for all remaining stages
        with ArticleStore() as store:
            # Stage 2: Deduplicate
            existing_urls = store.get_existing_urls()
            existing_ids = store.get_existing_external_ids()
            articles = deduplicate(articles, existing_urls, existing_ids)
            LOGGER.info("Stage 2 (dedup): %d unique new articles", len(articles))

            # Stage 3: Batch-insert raw articles
            if articles:
                inserted = store.insert_articles(articles)
                LOGGER.info("Stage 3 (store): inserted %d articles", inserted)
            else:
                LOGGER.info("Stage 3 (store): no new articles to insert")

            # Stage 4: Batch embed + topic score (skip already-embedded)
            unembedded = store.get_unembedded_articles()
            if unembedded:
                LOGGER.info("Stage 4 (embed): processing %d articles", len(unembedded))
                self._embed_batch(store, unembedded)
            else:
                LOGGER.info("Stage 4 (embed): all articles already embedded")

            # Stage 5: Filter with GPT-5 Nano (skip already-scored)
            unscored = store.get_unscored_articles()
            if not unscored:
                LOGGER.info("Stage 5 (filter): all articles already scored, skipping")
            else:
                LOGGER.info("Stage 5 (filter): scoring relevance for %d articles...", len(unscored))
                relevance_filter = RelevanceFilter()
                for i, row in enumerate(unscored):
                    result = relevance_filter.score_article(row["title"], row.get("abstract"))
                    store.update_relevance(
                        str(row["id"]),
                        result.score,
                        result.reasoning,
                        result.primary_topic,
                    )
                    if (i + 1) % 50 == 0:
                        LOGGER.info("  filtered %d/%d articles...", i + 1, len(unscored))
                LOGGER.info("Stage 5 done: scored %d articles", len(unscored))

            # Stage 6: Summarize articles that passed filter but have no summary
            to_summarize = store.get_unsummarized_articles(self.config.relevance_threshold)
            if not to_summarize:
                LOGGER.info("Stage 6 (summarize): no articles need summarization")
            else:
                LOGGER.info("Stage 6 (summarize): generating summaries for %d articles...", len(to_summarize))
                summarizer = Summarizer()
                for i, row in enumerate(to_summarize):
                    summary = summarizer.summarize(
                        row["title"],
                        row.get("abstract"),
                        row.get("primary_topic"),
                    )
                    store.update_summary(str(row["id"]), summary)
                    if (i + 1) % 20 == 0:
                        LOGGER.info("  summarized %d/%d articles...", i + 1, len(to_summarize))

            # Stage 7: Select daily digest
            today = date.today()
            digest = store.select_digest(today, limit=self.config.digest_size)
            LOGGER.info("Stage 7 (digest): selected %d articles for %s", len(digest), today)

        elapsed = (datetime.now(UTC) - start).total_seconds()
        LOGGER.info("Pipeline complete in %.1fs", elapsed)

    def _embed_batch(self, store: ArticleStore, rows: list[dict]) -> None:
        """Batch-embed articles and update DB."""
        embedder = EmbeddingService()
        topic_embeddings = embedder.get_topic_embeddings()

        for batch_start in range(0, len(rows), EMBED_BATCH_SIZE):
            batch = rows[batch_start : batch_start + EMBED_BATCH_SIZE]
            texts = [f"{r['title']} {r.get('abstract', '') or ''}"[:MAX_EMBED_CHARS] for r in batch]
            embeddings = embedder.embed_texts(texts)

            updates: list[tuple[str, list[float], dict[str, float]]] = []
            for row, emb in zip(batch, embeddings, strict=True):
                topic_scores = score_against_topics(emb, topic_embeddings)
                updates.append((str(row["id"]), emb, topic_scores))

            store.update_embeddings_batch(updates)
            LOGGER.info(
                "  embedded batch %d-%d of %d",
                batch_start + 1,
                min(batch_start + EMBED_BATCH_SIZE, len(rows)),
                len(rows),
            )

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
