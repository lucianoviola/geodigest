from __future__ import annotations

from geodigest_pipeline.models import RelevanceResult
from geodigest_pipeline.processing.filtering import build_filter_prompt, parse_filter_response


def test_build_filter_prompt() -> None:
    prompt = build_filter_prompt(
        title="SatMAE: Foundation Model for Satellite Imagery",
        abstract="We present a masked autoencoder pretrained on satellite imagery.",
    )
    assert "SatMAE" in prompt
    assert "satellite" in prompt.lower()


def test_parse_filter_response() -> None:
    raw = {
        "score": 9,
        "reasoning": "Directly about geospatial foundation models",
        "primary_topic": "geospatial_foundation_models",
    }
    result = parse_filter_response(raw)
    assert isinstance(result, RelevanceResult)
    assert result.score == 9
    assert result.passes_threshold(6)


def test_parse_filter_response_clamps_score() -> None:
    raw = {"score": 15, "reasoning": "test", "primary_topic": "test"}
    result = parse_filter_response(raw)
    assert result.score == 10
