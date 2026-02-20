"""Generate embeddings via OpenAI text-embedding-3-small."""

from __future__ import annotations

import logging
import os

from openai import OpenAI

from geodigest_pipeline.processing.topics import TOPIC_ANCHORS, score_against_topics

LOGGER = logging.getLogger(__name__)

MODEL = "text-embedding-3-small"
DIMENSIONS = 512


class EmbeddingService:
    """Generate embeddings and score against topic anchors."""

    def __init__(self) -> None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is required")
        self._client = OpenAI(api_key=api_key)
        self._topic_embeddings: dict[str, list[float]] | None = None

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts. Returns list of embedding vectors."""
        if not texts:
            return []
        resp = self._client.embeddings.create(
            model=MODEL,
            input=texts,
            dimensions=DIMENSIONS,
        )
        return [item.embedding for item in resp.data]

    def embed_single(self, text: str) -> list[float]:
        """Embed a single text."""
        return self.embed_texts([text])[0]

    def get_topic_embeddings(self) -> dict[str, list[float]]:
        """Get or compute topic anchor embeddings (cached)."""
        if self._topic_embeddings is None:
            LOGGER.info("Computing topic anchor embeddings...")
            texts = list(TOPIC_ANCHORS.values())
            keys = list(TOPIC_ANCHORS.keys())
            embeddings = self.embed_texts(texts)
            self._topic_embeddings = dict(zip(keys, embeddings, strict=True))
        return self._topic_embeddings

    def score_article(self, article_text: str) -> tuple[list[float], dict[str, float]]:
        """Embed an article and score against topic anchors.

        Returns (embedding, topic_scores).
        """
        embedding = self.embed_single(article_text)
        topic_embeddings = self.get_topic_embeddings()
        scores = score_against_topics(embedding, topic_embeddings)
        return embedding, scores
