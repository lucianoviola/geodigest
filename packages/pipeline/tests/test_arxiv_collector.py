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
