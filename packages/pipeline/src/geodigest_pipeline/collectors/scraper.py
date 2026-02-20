"""Web scraper for sites without RSS feeds."""

from __future__ import annotations

import logging
import time
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)

SCRAPE_TARGETS: list[dict] = [
    {
        "name": "meta_ai",
        "base_url": "https://ai.meta.com",
        "url": "https://ai.meta.com/blog/",
        "article_selector": "article",
        "title_selector": "h2",
        "link_selector": "a",
        "summary_selector": "p",
    },
    {
        "name": "satnews",
        "base_url": "https://www.satnews.com",
        "url": "https://www.satnews.com/",
        "article_selector": "article, .post, .news-item",
        "title_selector": "h2, h3",
        "link_selector": "a",
        "summary_selector": "p, .excerpt",
    },
]

DEFAULT_HEADERS = {
    "User-Agent": "GeoDigest/0.1 (+https://geodigest.ai) news aggregator bot",
    "Accept": "text/html",
}


class WebScraper:
    """Scrapes articles from configured websites without RSS."""

    def __init__(self, targets: list[dict] | None = None, delay: float = 5.0) -> None:
        self.targets = targets or SCRAPE_TARGETS
        self.delay = delay

    def collect(self) -> list[Article]:
        """Scrape all configured targets and return articles."""
        LOGGER.info("Scraping %d web targets...", len(self.targets))
        articles: list[Article] = []
        for target in self.targets:
            try:
                target_articles = self._scrape_target(target)
                articles.extend(target_articles)
                time.sleep(self.delay)
            except Exception:
                LOGGER.exception("Failed to scrape: %s", target["name"])
        LOGGER.info("Scraped %d articles from web", len(articles))
        return articles

    def _scrape_target(self, target: dict) -> list[Article]:
        """Fetch and parse a single scrape target."""
        resp = httpx.get(target["url"], headers=DEFAULT_HEADERS, timeout=30, follow_redirects=True)
        resp.raise_for_status()
        return self.parse_html(resp.text, target)

    def parse_html(self, html: str, target: dict) -> list[Article]:
        """Parse HTML and extract articles using CSS selectors."""
        soup = BeautifulSoup(html, "lxml")
        article_elements = soup.select(target["article_selector"])

        articles: list[Article] = []
        for el in article_elements:
            title_el = el.select_one(target["title_selector"])
            link_el = el.select_one(target["link_selector"])
            summary_el = el.select_one(target["summary_selector"])

            if not title_el or not link_el:
                continue

            title = title_el.get_text(strip=True)
            href = link_el.get("href", "")
            if not href or not title:
                continue

            source_url = urljoin(target["base_url"], str(href))
            summary = summary_el.get_text(strip=True) if summary_el else ""

            articles.append(
                Article(
                    source_url=source_url,
                    source_name="scraper",
                    title=title,
                    abstract=summary,
                )
            )
        return articles
