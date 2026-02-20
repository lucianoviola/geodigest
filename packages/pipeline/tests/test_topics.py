from __future__ import annotations

import numpy as np

from geodigest_pipeline.processing.topics import (
    TOPIC_ANCHORS,
    score_against_topics,
)


def test_topic_anchors_defined() -> None:
    assert len(TOPIC_ANCHORS) >= 5
    assert "geospatial_foundation_models" in TOPIC_ANCHORS


def test_score_against_topics() -> None:
    """Score a dummy embedding against dummy topic anchors."""
    rng = np.random.default_rng(42)
    article_embedding = rng.random(512).tolist()
    topic_embeddings = {
        "topic_a": rng.random(512).tolist(),
        "topic_b": rng.random(512).tolist(),
    }
    scores = score_against_topics(article_embedding, topic_embeddings)
    assert "topic_a" in scores
    assert "topic_b" in scores
    assert all(0.0 <= v <= 1.0 for v in scores.values())
