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
