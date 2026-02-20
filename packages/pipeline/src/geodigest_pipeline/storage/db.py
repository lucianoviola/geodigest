"""PostgreSQL + pgvector storage for articles."""

from __future__ import annotations

import json
import logging
import os
from datetime import UTC, date, datetime
from pathlib import Path
from types import TracebackType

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
    """Manages article persistence in PostgreSQL + pgvector.

    Use as a context manager to keep a single DB connection open
    across multiple operations.
    """

    def __init__(self, conn_string: str | None = None) -> None:
        self._conn_string = conn_string or get_connection_string()
        self._conn: psycopg.Connection | None = None  # type: ignore[type-arg]

    def __enter__(self) -> ArticleStore:
        self._conn = psycopg.connect(self._conn_string, row_factory=dict_row)
        register_vector(self._conn)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    def _get_conn(self) -> psycopg.Connection:  # type: ignore[type-arg]
        """Return the open connection, or create a one-off."""
        if self._conn and not self._conn.closed:
            return self._conn
        conn = psycopg.connect(self._conn_string, row_factory=dict_row)
        register_vector(conn)
        return conn

    def initialize_schema(self) -> None:
        """Run the schema SQL to create tables and indexes."""
        schema_path = SQL_DIR / "001_schema.sql"
        sql = schema_path.read_text()
        conn = self._get_conn()
        conn.execute(sql)
        conn.commit()
        LOGGER.info("Database schema initialized")

    def insert_articles(self, articles: list[Article]) -> int:
        """Batch-insert articles, returning number of new rows inserted."""
        if not articles:
            return 0
        sql = """
            INSERT INTO articles (
                source_url, source_name, external_id, title, authors, abstract,
                published_at, discovered_at
            ) VALUES (
                %(source_url)s, %(source_name)s, %(external_id)s, %(title)s,
                %(authors)s, %(abstract)s, %(published_at)s, %(discovered_at)s
            )
            ON CONFLICT (source_url) DO NOTHING
        """
        conn = self._get_conn()
        inserted = 0
        with conn.cursor() as cur:
            for article in articles:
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
                cur.execute(sql, params)
                inserted += cur.rowcount
        conn.commit()
        return inserted

    def get_unembedded_articles(self) -> list[dict]:
        """Get articles that haven't been embedded yet."""
        sql = """
            SELECT id, source_url, source_name, external_id, title, authors,
                   abstract, published_at
            FROM articles
            WHERE embedding IS NULL
            ORDER BY discovered_at DESC
        """
        conn = self._get_conn()
        return list(conn.execute(sql).fetchall())

    def get_unscored_articles(self) -> list[dict]:
        """Get articles that have embeddings but no relevance score."""
        sql = """
            SELECT id, source_url, source_name, external_id, title, authors,
                   abstract, published_at
            FROM articles
            WHERE relevance_score IS NULL
            ORDER BY discovered_at DESC
        """
        conn = self._get_conn()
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
        conn = self._get_conn()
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
        conn = self._get_conn()
        conn.execute(
            sql,
            {
                "id": article_id,
                "embedding": embedding,
                "topic_scores": json.dumps(topic_scores),
            },
        )
        conn.commit()

    def update_embeddings_batch(
        self,
        updates: list[tuple[str, list[float], dict[str, float]]],
    ) -> None:
        """Batch-update embeddings and topic scores."""
        sql = """
            UPDATE articles
            SET embedding = %(embedding)s,
                topic_scores = %(topic_scores)s
            WHERE id = %(id)s
        """
        conn = self._get_conn()
        with conn.cursor() as cur:
            for article_id, embedding, topic_scores in updates:
                cur.execute(
                    sql,
                    {
                        "id": article_id,
                        "embedding": embedding,
                        "topic_scores": json.dumps(topic_scores),
                    },
                )
        conn.commit()

    def get_unsummarized_articles(self, min_score: int = 6) -> list[dict]:
        """Get articles that passed filtering but have no summary."""
        sql = """
            SELECT id, source_url, source_name, title, authors,
                   abstract, primary_topic, published_at
            FROM articles
            WHERE relevance_score >= %(min_score)s
              AND summary IS NULL
            ORDER BY relevance_score DESC
        """
        conn = self._get_conn()
        return list(conn.execute(sql, {"min_score": min_score}).fetchall())

    def update_summary(self, article_id: str, summary: str) -> None:
        """Update article with AI-generated summary."""
        sql = "UPDATE articles SET summary = %(summary)s WHERE id = %(id)s"
        conn = self._get_conn()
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
        conn = self._get_conn()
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
        conn = self._get_conn()
        return list(conn.execute(sql, {"date": target_date}).fetchall())

    def get_existing_urls(self) -> set[str]:
        """Get all existing source URLs for fast dedup checking."""
        sql = "SELECT source_url FROM articles"
        conn = self._get_conn()
        rows = conn.execute(sql).fetchall()
        return {row["source_url"] for row in rows}

    def get_existing_external_ids(self) -> set[str]:
        """Get all existing external IDs (arXiv IDs, DOIs) for dedup."""
        sql = "SELECT external_id FROM articles WHERE external_id IS NOT NULL"
        conn = self._get_conn()
        rows = conn.execute(sql).fetchall()
        return {row["external_id"] for row in rows}
