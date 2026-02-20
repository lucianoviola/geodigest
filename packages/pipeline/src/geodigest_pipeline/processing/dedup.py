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
