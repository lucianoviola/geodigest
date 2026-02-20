"""Article summarization using OpenAI GPT-5 Mini."""

from __future__ import annotations

import logging
import os
import time

from openai import OpenAI, RateLimitError

LOGGER = logging.getLogger(__name__)

MODEL = "gpt-5-mini"

SYSTEM_PROMPT = """\
You are a concise technical news summarizer for GeoDigest.ai, a daily digest
for geospatial computer vision and AI practitioners.

Write a 2-3 sentence summary that captures:
1. The key insight or contribution
2. Why it matters to the geospatial AI community

Be precise and technical but accessible. No hype. No filler phrases like
"In a groundbreaking study" or "Researchers have made a significant breakthrough".
Just state what was done and why it matters.

Return ONLY the summary text, nothing else."""


def build_summary_prompt(
    title: str,
    abstract: str | None = None,
    primary_topic: str | None = None,
) -> str:
    """Build the user message for summarization."""
    parts = [f"Title: {title}"]
    if abstract:
        parts.append(f"Abstract: {abstract}")
    if primary_topic:
        parts.append(f"Topic category: {primary_topic}")
    return "\n\n".join(parts)


class Summarizer:
    """Summarize articles using GPT-5 Mini."""

    def __init__(self) -> None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is required")
        self._client = OpenAI(api_key=api_key)

    def summarize(
        self,
        title: str,
        abstract: str | None = None,
        primary_topic: str | None = None,
        max_retries: int = 3,
    ) -> str:
        """Generate a concise summary for an article with retry on rate-limit."""
        for attempt in range(max_retries):
            try:
                response = self._client.chat.completions.create(
                    model=MODEL,
                    max_completion_tokens=2048,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": build_summary_prompt(title, abstract, primary_topic)},
                    ],
                )
                text = (response.choices[0].message.content or "").strip()
                LOGGER.debug("Summarized: %s -> %d chars", title[:40], len(text))
                return text
            except RateLimitError:
                delay = 2.0 * (2**attempt)
                LOGGER.warning("Rate limited, retrying in %.1fs...", delay)
                time.sleep(delay)
        return ""
