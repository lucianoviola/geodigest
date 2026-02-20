"""Relevance filtering using OpenAI GPT-5 Nano with structured JSON output."""

from __future__ import annotations

import json
import logging
import os
import time

from openai import OpenAI, RateLimitError

from geodigest_pipeline.models import RelevanceResult

LOGGER = logging.getLogger(__name__)

MODEL = "gpt-5-nano"

SYSTEM_PROMPT = """\
You are a relevance scorer for GeoDigest.ai, a daily news digest covering:
- Geospatial foundation models (SatMAE, GeoCLIP, Prithvi, Clay)
- Satellite/aerial imagery analysis with deep learning
- Zero-shot and few-shot learning for remote sensing
- Computer vision for Earth observation (segmentation, detection, change detection)
- Geospatial AI benchmarks, datasets, and industry news (Planet, Maxar, ESA)

Score the article's relevance to these topics on a 1-10 scale.
10 = core topic, directly about geospatial AI/CV
7-9 = highly relevant, strong connection to our topics
4-6 = tangentially relevant
1-3 = not relevant to our audience

Respond with JSON: {"score": int, "reasoning": "one sentence", "primary_topic": "category"}
primary_topic must be one of: geospatial_foundation_models, zero_shot_object_detection, \
satellite_image_segmentation, geospatial_datasets_benchmarks, change_detection_monitoring, \
industry_commercial, general_cv, other"""


def build_filter_prompt(title: str, abstract: str | None = None) -> str:
    """Build the user message for relevance scoring."""
    parts = [f"Title: {title}"]
    if abstract:
        parts.append(f"Abstract: {abstract}")
    return "\n".join(parts)


def parse_filter_response(raw: dict) -> RelevanceResult:
    """Parse the JSON response into a RelevanceResult."""
    score = max(1, min(10, int(raw.get("score", 1))))
    return RelevanceResult(
        score=score,
        reasoning=str(raw.get("reasoning", "")),
        primary_topic=str(raw.get("primary_topic", "other")),
    )


class RelevanceFilter:
    """Filter articles using GPT-5 Nano for relevance scoring."""

    def __init__(self) -> None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is required")
        self._client = OpenAI(api_key=api_key)

    def score_article(
        self, title: str, abstract: str | None = None, max_retries: int = 3
    ) -> RelevanceResult:
        """Score a single article's relevance with retry on rate-limit."""
        for attempt in range(max_retries):
            try:
                response = self._client.chat.completions.create(
                    model=MODEL,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": build_filter_prompt(title, abstract)},
                    ],
                    max_completion_tokens=2048,
                )
                text = response.choices[0].message.content or "{}"
                try:
                    raw = json.loads(text)
                    return parse_filter_response(raw)
                except (json.JSONDecodeError, KeyError):
                    LOGGER.warning("Failed to parse filter response for: %s", title[:60])
                    return RelevanceResult(score=1, reasoning="Parse error", primary_topic="other")
            except RateLimitError:
                delay = 2.0 * (2**attempt)
                LOGGER.warning("Rate limited, retrying in %.1fs...", delay)
                time.sleep(delay)
        return RelevanceResult(score=1, reasoning="Rate limit exhausted", primary_topic="other")
