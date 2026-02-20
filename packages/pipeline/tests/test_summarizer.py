from __future__ import annotations

from geodigest_pipeline.processing.summarizer import build_summary_prompt


def test_build_summary_prompt() -> None:
    prompt = build_summary_prompt(
        title="SatMAE: A Foundation Model for Satellite Imagery",
        abstract="We present a masked autoencoder pretrained on satellite imagery.",
        primary_topic="geospatial_foundation_models",
    )
    assert "SatMAE" in prompt
    assert "geospatial_foundation_models" in prompt
