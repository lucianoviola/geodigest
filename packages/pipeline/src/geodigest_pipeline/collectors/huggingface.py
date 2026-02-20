"""Collect papers from HuggingFace daily papers API."""

from __future__ import annotations

import contextlib
import logging
from datetime import datetime

import httpx

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

API_URL = "https://huggingface.co/api/daily_papers"

RELEVANCE_KEYWORDS = {
    "remote sensing",
    "satellite",
    "geospatial",
    "aerial",
    "earth observation",
    "foundation model",
    "zero-shot",
    "few-shot",
    "domain adaptation",
    "object detection",
    "segmentation",
    "change detection",
    "SAM",
    "DINO",
    "CLIP",
    "vision-language",
    "hyperspectral",
    "land use",
    "land cover",
    "building footprint",
    "road extraction",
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
            len(articles),
            len(papers),
        )
        return articles

    def to_article(self, paper: dict) -> Article:
        """Convert a HuggingFace paper dict to an Article."""
        inner = paper.get("paper", {})
        arxiv_id = inner.get("id", "")

        published = None
        pub_str = inner.get("publishedAt")
        if pub_str:
            with contextlib.suppress(ValueError, AttributeError):
                published = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))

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
        text = " ".join(
            [
                paper.get("title", ""),
                paper.get("summary", ""),
                " ".join(inner.get("ai_keywords", [])),
            ]
        ).lower()
        return any(kw in text for kw in RELEVANCE_KEYWORDS)
