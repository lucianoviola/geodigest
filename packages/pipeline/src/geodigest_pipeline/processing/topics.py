"""Topic anchor definitions and similarity scoring."""

from __future__ import annotations

import numpy as np

TOPIC_ANCHORS: dict[str, str] = {
    "geospatial_foundation_models": (
        "Foundation models for geospatial analysis and Earth observation. "
        "Large-scale pre-trained models for satellite imagery, remote sensing, "
        "and geographic information systems. Models like SatMAE, GeoCLIP, "
        "Prithvi, Clay, SpectralGPT for geospatial understanding."
    ),
    "zero_shot_object_detection": (
        "Zero-shot and few-shot object detection in satellite and aerial imagery. "
        "Open-vocabulary detection, grounding DINO for remote sensing, "
        "CLIP-based detection in overhead imagery without task-specific training."
    ),
    "satellite_image_segmentation": (
        "Semantic segmentation and instance segmentation of satellite imagery. "
        "Land cover classification, building footprint extraction, "
        "road network mapping from aerial and satellite images using deep learning."
    ),
    "geospatial_datasets_benchmarks": (
        "Datasets and benchmarks for geospatial AI evaluation. "
        "Remote sensing datasets, Earth observation benchmarks, "
        "satellite image classification and detection evaluation."
    ),
    "change_detection_monitoring": (
        "Change detection in multi-temporal satellite imagery. "
        "Urban growth monitoring, deforestation tracking, disaster damage "
        "assessment using deep learning on time-series remote sensing data."
    ),
}


def score_against_topics(
    article_embedding: list[float],
    topic_embeddings: dict[str, list[float]],
) -> dict[str, float]:
    """Compute cosine similarity of article against each topic anchor."""
    article_vec = np.array(article_embedding)
    article_norm = np.linalg.norm(article_vec)
    if article_norm == 0:
        return {topic: 0.0 for topic in topic_embeddings}

    scores: dict[str, float] = {}
    for topic, topic_vec_list in topic_embeddings.items():
        topic_vec = np.array(topic_vec_list)
        topic_norm = np.linalg.norm(topic_vec)
        if topic_norm == 0:
            scores[topic] = 0.0
            continue
        cosine_sim = float(np.dot(article_vec, topic_vec) / (article_norm * topic_norm))
        scores[topic] = round(max(0.0, cosine_sim), 4)
    return scores
