from __future__ import annotations

from geodigest_pipeline.pipeline import PipelineConfig


def test_pipeline_config_defaults() -> None:
    config = PipelineConfig()
    assert config.relevance_threshold == 6
    assert config.digest_size == 15
    assert config.arxiv_max_results == 200


def test_pipeline_config_custom() -> None:
    config = PipelineConfig(relevance_threshold=7, digest_size=10)
    assert config.relevance_threshold == 7
    assert config.digest_size == 10
