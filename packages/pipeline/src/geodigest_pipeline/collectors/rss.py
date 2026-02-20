"""Collect articles from RSS/Atom feeds."""

from __future__ import annotations

import contextlib
import logging
from email.utils import parsedate_to_datetime

import feedparser

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

FEED_URLS = [
    "https://spacenews.com/feed/",
    "https://blogs.esa.int/philab/feed/",
    "https://www.esa.int/rssfeed/TopNews",
    "http://googleaiblog.blogspot.com/atom.xml",
    "https://www.microsoft.com/en-us/research/blog/feed/",
    "https://medium.com/feed/google-earth",
    "https://medium.com/feed/@planetlabs",
    "https://medium.com/feed/geoai",
]


class RSSCollector:
    """Collects articles from configured RSS feeds."""

    def __init__(self, feed_urls: list[str] | None = None) -> None:
        self.feed_urls = feed_urls or FEED_URLS

    def collect(self) -> list[Article]:
        """Fetch all configured feeds and return articles."""
        LOGGER.info("Collecting from %d RSS feeds...", len(self.feed_urls))
        articles = []
        for url in self.feed_urls:
            try:
                feed_articles = self._collect_feed(url)
                articles.extend(feed_articles)
            except Exception:
                LOGGER.exception("Failed to collect feed: %s", url)
        LOGGER.info("Collected %d articles from RSS feeds", len(articles))
        return articles

    def _collect_feed(self, feed_url: str) -> list[Article]:
        """Parse a single RSS/Atom feed and return articles."""
        feed = feedparser.parse(feed_url)
        if feed.bozo and not feed.entries:
            LOGGER.warning("Feed parse error for %s: %s", feed_url, feed.bozo_exception)
            return []

        articles = []
        for entry in feed.entries:
            entry_dict = {
                "title": getattr(entry, "title", ""),
                "link": getattr(entry, "link", ""),
                "summary": getattr(entry, "summary", getattr(entry, "description", "")),
                "published": getattr(entry, "published", ""),
                "author": getattr(entry, "author", ""),
            }
            if entry_dict["link"]:
                articles.append(self.to_article(entry_dict, feed_url))
        return articles

    def to_article(self, entry: dict, feed_url: str) -> Article:
        """Convert a feed entry dict to an Article."""
        published = None
        pub_str = entry.get("published", "")
        if pub_str:
            with contextlib.suppress(ValueError, TypeError):
                published = parsedate_to_datetime(pub_str)

        author = entry.get("author", "")
        authors = [author] if author else []

        return Article(
            source_url=entry["link"],
            source_name="rss",
            title=entry.get("title", "").strip(),
            abstract=entry.get("summary", "").strip(),
            authors=authors,
            published_at=published,
        )
