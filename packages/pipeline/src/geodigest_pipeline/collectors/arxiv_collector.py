"""Collect papers from arXiv API matching geospatial + CV keywords."""

from __future__ import annotations

import contextlib
import logging
import re
from datetime import datetime

import arxiv

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

ARXIV_ID_PATTERN = re.compile(r"(\d{4}\.\d{4,5})")

QUERY = (
    "(cat:cs.CV OR cat:cs.LG OR cat:eess.IV) AND ("
    'abs:"remote sensing" OR abs:"satellite imagery" OR '
    'abs:"foundation model" OR abs:"geospatial" OR '
    'abs:"aerial imagery" OR abs:"zero-shot" OR '
    'abs:"earth observation" OR abs:"change detection"'
    ")"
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
            with contextlib.suppress(ValueError, AttributeError):
                published = datetime.fromisoformat(result["published"].replace("Z", "+00:00"))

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
