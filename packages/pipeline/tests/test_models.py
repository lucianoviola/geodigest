from __future__ import annotations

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
    result = RelevanceResult(
        score=8, reasoning="Highly relevant", primary_topic="geospatial_foundation_models"
    )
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
