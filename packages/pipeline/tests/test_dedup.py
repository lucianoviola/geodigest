from __future__ import annotations

from geodigest_pipeline.models import Article
from geodigest_pipeline.processing.dedup import deduplicate, extract_arxiv_id


def test_extract_arxiv_id() -> None:
    assert extract_arxiv_id("http://arxiv.org/abs/2401.12345v1") == "2401.12345"
    assert extract_arxiv_id("2401.12345") == "2401.12345"
    assert extract_arxiv_id("no id here") is None


def test_dedup_by_arxiv_id() -> None:
    articles = [
        Article(
            source_url="https://arxiv.org/abs/2401.12345",
            source_name="arxiv",
            title="Paper A",
            external_id="2401.12345",
        ),
        Article(
            source_url="https://huggingface.co/papers/2401.12345",
            source_name="huggingface",
            title="Paper A from HF",
            external_id="2401.12345",
        ),
    ]
    result = deduplicate(articles)
    assert len(result) == 1


def test_dedup_by_url() -> None:
    articles = [
        Article(
            source_url="https://example.com/article",
            source_name="rss",
            title="Same Article",
        ),
        Article(
            source_url="https://example.com/article",
            source_name="scraper",
            title="Same Article Again",
        ),
    ]
    result = deduplicate(articles)
    assert len(result) == 1


def test_dedup_by_title_similarity() -> None:
    articles = [
        Article(
            source_url="https://a.com/1",
            source_name="rss",
            title="A Foundation Model for Remote Sensing with Zero-Shot Learning",
        ),
        Article(
            source_url="https://b.com/2",
            source_name="rss",
            title="A Foundation Model for Remote Sensing with Zero Shot Learning",
        ),
    ]
    result = deduplicate(articles)
    assert len(result) == 1


def test_no_dedup_for_different_articles() -> None:
    articles = [
        Article(
            source_url="https://a.com/1",
            source_name="rss",
            title="Paper About Satellite Imagery Segmentation",
        ),
        Article(
            source_url="https://b.com/2",
            source_name="rss",
            title="New Zero-Shot Object Detection Method",
        ),
    ]
    result = deduplicate(articles)
    assert len(result) == 2
