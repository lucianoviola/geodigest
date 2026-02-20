"""Core data models for the GeoDigest pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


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
    discovered_at: datetime = field(default_factory=lambda: datetime.now(UTC))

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
    """Structured output from relevance scoring."""

    score: int
    reasoning: str
    primary_topic: str

    def passes_threshold(self, threshold: int = 6) -> bool:
        return self.score >= threshold
