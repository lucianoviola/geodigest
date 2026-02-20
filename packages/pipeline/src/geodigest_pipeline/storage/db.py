"""PostgreSQL + pgvector storage for articles."""

from __future__ import annotations

import json
import logging
import os
from datetime import UTC, date, datetime
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from geodigest_pipeline.models import Article

LOGGER = logging.getLogger(__name__)
SQL_DIR = Path(__file__).parent.parent.parent.parent / "sql"


def get_connection_string() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL environment variable is required")
    return url


class ArticleStore:
    """Manages article persistence in PostgreSQL + pgvector."""

    def __init__(self, conn_string: str | None = None) -> None:
        self._conn_string = conn_string or get_connection_string()

    def _connect(self) -> psycopg.Connection:  # type: ignore[type-arg]
        conn = psycopg.connect(self._conn_string, row_factory=dict_row)
        register_vector(conn)
        return conn

    def initialize_schema(self) -> None:
        """Run the schema SQL to create tables and indexes."""
        schema_path = SQL_DIR / "001_schema.sql"
        sql = schema_path.read_text()
        with self._connect() as conn:
            conn.execute(sql)
            conn.commit()
        LOGGER.info("Database schema initialized")

    def insert_article(self, article: Article) -> bool:
        """Insert an article, returning True if inserted, False if duplicate (source_url)."""
        sql = """
            INSERT INTO articles (
                source_url, source_name, external_id, title, authors, abstract,
                published_at, discovered_at
            ) VALUES (
                %(source_url)s, %(source_name)s, %(external_id)s, %(title)s,
                %(authors)s, %(abstract)s, %(published_at)s, %(discovered_at)s
            )
            ON CONFLICT (source_url) DO NOTHING
            RETURNING id
        """
        params = {
            "source_url": article.source_url,
            "source_name": article.source_name,
            "external_id": article.external_id,
            "title": article.title,
            "authors": article.authors,
            "abstract": article.abstract,
            "published_at": article.published_at,
            "discovered_at": article.discovered_at,
        }
        with self._connect() as conn:
            result = conn.execute(sql, params).fetchone()
            conn.commit()
            return result is not None

    def get_unprocessed_articles(self) -> list[dict]:
        """Get articles that haven't been through the AI pipeline yet."""
        sql = """
            SELECT id, source_url, source_name, external_id, title, authors,
                   abstract, published_at
            FROM articles
            WHERE relevance_score IS NULL
            ORDER BY discovered_at DESC
        """
        with self._connect() as conn:
            return list(conn.execute(sql).fetchall())

    def update_relevance(
        self,
        article_id: str,
        score: int,
        reasoning: str,
        primary_topic: str,
    ) -> None:
        """Update article with relevance scoring results."""
        sql = """
            UPDATE articles
            SET relevance_score = %(score)s,
                relevance_reasoning = %(reasoning)s,
                primary_topic = %(primary_topic)s,
                processed_at = %(now)s
            WHERE id = %(id)s
        """
        with self._connect() as conn:
            conn.execute(
                sql,
                {
                    "id": article_id,
                    "score": score,
                    "reasoning": reasoning,
                    "primary_topic": primary_topic,
                    "now": datetime.now(UTC),
                },
            )
            conn.commit()

    def update_embedding(
        self,
        article_id: str,
        embedding: list[float],
        topic_scores: dict[str, float],
    ) -> None:
        """Update article with embedding and topic similarity scores."""
        sql = """
            UPDATE articles
            SET embedding = %(embedding)s,
                topic_scores = %(topic_scores)s
            WHERE id = %(id)s
        """
        with self._connect() as conn:
            conn.execute(
                sql,
                {
                    "id": article_id,
                    "embedding": embedding,
                    "topic_scores": json.dumps(topic_scores),
                },
            )
            conn.commit()

    def update_summary(self, article_id: str, summary: str) -> None:
        """Update article with AI-generated summary."""
        sql = "UPDATE articles SET summary = %(summary)s WHERE id = %(id)s"
        with self._connect() as conn:
            conn.execute(sql, {"id": article_id, "summary": summary})
            conn.commit()

    def select_digest(self, target_date: date, limit: int = 15) -> list[dict]:
        """Select top articles for a daily digest by ranking score."""
        sql = """
            UPDATE articles
            SET included_in_digest = TRUE, digest_date = %(date)s
            WHERE id IN (
                SELECT id FROM articles
                WHERE relevance_score IS NOT NULL
                  AND relevance_score >= 6
                  AND summary IS NOT NULL
                  AND (included_in_digest = FALSE OR included_in_digest IS NULL)
                ORDER BY (
                    0.7 * relevance_score
                    + 0.3 * COALESCE(
                        (SELECT MAX(value::float)
                         FROM jsonb_each_text(topic_scores)), 0
                    ) * 10
                ) DESC
                LIMIT %(limit)s
            )
            RETURNING id, title, summary, relevance_score, primary_topic,
                      topic_scores, source_url, source_name, published_at
        """
        with self._connect() as conn:
            rows = list(conn.execute(sql, {"date": target_date, "limit": limit}).fetchall())
            conn.commit()
            return rows

    def get_digest(self, target_date: date) -> list[dict]:
        """Get all articles for a specific digest date."""
        sql = """
            SELECT id, title, summary, relevance_score, primary_topic,
                   topic_scores, source_url, source_name, authors, published_at
            FROM articles
            WHERE digest_date = %(date)s AND included_in_digest = TRUE
            ORDER BY (
                0.7 * relevance_score
                + 0.3 * COALESCE(
                    (SELECT MAX(value::float)
                     FROM jsonb_each_text(topic_scores)), 0
                ) * 10
            ) DESC
        """
        with self._connect() as conn:
            return list(conn.execute(sql, {"date": target_date}).fetchall())

    def get_existing_urls(self) -> set[str]:
        """Get all existing source URLs for fast dedup checking."""
        sql = "SELECT source_url FROM articles"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
            return {row["source_url"] for row in rows}

    def get_existing_external_ids(self) -> set[str]:
        """Get all existing external IDs (arXiv IDs, DOIs) for dedup."""
        sql = "SELECT external_id FROM articles WHERE external_id IS NOT NULL"
        with self._connect() as conn:
            rows = conn.execute(sql).fetchall()
            return {row["external_id"] for row in rows}
