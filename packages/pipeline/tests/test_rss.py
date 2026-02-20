from __future__ import annotations

from geodigest_pipeline.collectors.rss import FEED_URLS, RSSCollector
from geodigest_pipeline.models import Article


def test_feed_urls_defined() -> None:
    assert len(FEED_URLS) >= 5
    assert any("spacenews" in url for url in FEED_URLS)


def test_to_article_from_entry() -> None:
    collector = RSSCollector()
    mock_entry = {
        "title": "New Satellite Launched for Earth Observation",
        "link": "https://spacenews.com/new-satellite-launched",
        "summary": "A new satellite was launched to improve Earth observation capabilities.",
        "published": "Mon, 15 Jan 2024 00:00:00 GMT",
        "author": "Jane Doe",
    }
    article = collector.to_article(mock_entry, "https://spacenews.com/feed/")
    assert isinstance(article, Article)
    assert article.source_name == "rss"
    assert article.source_url == "https://spacenews.com/new-satellite-launched"
    assert "satellite" in article.title.lower()
