from __future__ import annotations

from geodigest_pipeline.collectors.scraper import SCRAPE_TARGETS, WebScraper


def test_scrape_targets_defined() -> None:
    assert len(SCRAPE_TARGETS) >= 1
    names = [t["name"] for t in SCRAPE_TARGETS]
    assert "meta_ai" in names


def test_extract_articles_from_html() -> None:
    scraper = WebScraper()
    html = """
    <html><body>
    <article>
        <a href="/blog/test-article">
            <h2>New Computer Vision Model for Satellite Imagery</h2>
        </a>
        <p>A summary of the article content here.</p>
    </article>
    </body></html>
    """
    target = {
        "name": "test_blog",
        "base_url": "https://example.com",
        "url": "https://example.com/blog",
        "article_selector": "article",
        "title_selector": "h2",
        "link_selector": "a",
        "summary_selector": "p",
    }
    articles = scraper.parse_html(html, target)
    assert len(articles) == 1
    assert "Computer Vision" in articles[0].title
    assert articles[0].source_name == "scraper"
    assert articles[0].source_url == "https://example.com/blog/test-article"
