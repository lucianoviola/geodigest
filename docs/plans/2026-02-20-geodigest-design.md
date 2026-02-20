# GeoDigest.ai — Design Document

**Date:** 2026-02-20
**Domain:** geodigest.ai
**Status:** Approved

## Overview

A daily AI-curated news digest for geospatial computer vision, foundation models, and zero-shot learning. Inspired by 7min.ai but focused on the intersection of geospatial + CV + AI.

## Topic Coverage

1. **Geospatial CV** — Remote sensing, satellite imagery analysis, aerial image understanding, geospatial foundation models (SatMAE, GeoCLIP)
2. **General CV advances** — Zero-shot learning, few-shot learning, domain adaptation, open-vocabulary detection, vision-language models (SAM, DINO, CLIP)
3. **Foundation models for Earth** — Large-scale models for climate, weather, terrain (Prithvi, Clay, IBM-NASA models)
4. **Industry/commercial** — Planet Labs, Maxar, Airbus, Umbra, commercial satellite companies, GeoAI product launches

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    GitHub Actions Cron (06:15 UTC daily)     │
│                                                             │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│  │ arXiv API   │  │ RSS Feeds    │  │ HuggingFace Papers │ │
│  │ (arxiv.py)  │  │ (feedparser) │  │ (httpx)            │ │
│  └──────┬──────┘  └──────┬───────┘  └────────┬───────────┘ │
│         │                │                    │             │
│  ┌──────┴────────────────┴────────────────────┘             │
│  │  + Web Scrapers (httpx + beautifulsoup4)                 │
│  │    Meta AI Blog, SatNews, Maxar                          │
│  └───────────┬──────────────────────────────────┘           │
│              ▼                                              │
│     ┌────────────────┐                                      │
│     │  Deduplication  │  arXiv ID → title sim → embed sim   │
│     │  (semhash)      │                                     │
│     └───────┬────────┘                                      │
│             ▼                                               │
│     ┌────────────────┐                                      │
│     │ Embed           │  OpenAI text-embedding-3-small      │
│     │ (1536d or 512d) │  + topic anchor scoring             │
│     └───────┬────────┘                                      │
│             ▼                                               │
│     ┌────────────────┐                                      │
│     │ Relevance Filter│  Claude Haiku 4.5 (Batch API)       │
│     │ Score 1-10      │  Structured output via tool_use     │
│     └───────┬────────┘                                      │
│             ▼                                               │
│     ┌────────────────┐                                      │
│     │ Summarization   │  Claude Sonnet 4.5 (Batch API)      │
│     └───────┬────────┘                                      │
│             ▼                                               │
│     ┌────────────────┐                                      │
│     │ Digest Selection│  Rank + pick top 10-15 articles     │
│     └───────┬────────┘                                      │
│             │                                               │
│  Python Pipeline (packages/pipeline)                        │
└─────────────┼───────────────────────────────────────────────┘
              │
              │ revalidatePath() webhook + Buttondown API
              ▼
┌─────────────────────────────────────────────────────────────┐
│  Next.js (App Router, ISR)              Vercel              │
│  ┌──────────┐ ┌────────────┐ ┌─────────────┐               │
│  │ Homepage  │ │ /digest/   │ │ /feed.xml   │               │
│  │ (daily)   │ │ [date]     │ │ (RSS out)   │               │
│  └──────────┘ └────────────┘ └─────────────┘               │
│  Drizzle ORM → Neon PostgreSQL + pgvector                   │
│  packages/web                                               │
└─────────────────────────────────────────────────────────────┘
              │
              ▼
┌──────────────────────┐
│ Buttondown Newsletter │  Daily email digest
│ (API trigger)         │
└──────────────────────┘
```

## Monorepo Structure

```
geodigest/
├── packages/
│   ├── pipeline/                   # Python: collection + AI processing
│   │   ├── src/geodigest_pipeline/
│   │   │   ├── __init__.py
│   │   │   ├── cli.py             # Entry point for cron
│   │   │   ├── collectors/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── arxiv.py       # arXiv API collector
│   │   │   │   ├── huggingface.py # HuggingFace daily papers
│   │   │   │   ├── rss.py         # RSS feed collector
│   │   │   │   └── scraper.py     # Web scraper (Meta AI, SatNews, Maxar)
│   │   │   ├── processing/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── dedup.py       # Deduplication cascade
│   │   │   │   ├── embeddings.py  # OpenAI embedding generation
│   │   │   │   ├── filtering.py   # Claude Haiku relevance scoring
│   │   │   │   ├── summarizer.py  # Claude Sonnet summarization
│   │   │   │   └── topics.py      # Topic anchor definitions + scoring
│   │   │   ├── storage/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── db.py          # PostgreSQL connection + queries
│   │   │   │   └── models.py      # Data models
│   │   │   └── pipeline.py        # Orchestrates the full daily run
│   │   ├── pyproject.toml
│   │   └── tests/
│   └── web/                        # Next.js: frontend + newsletter trigger
│       ├── src/app/
│       │   ├── layout.tsx
│       │   ├── page.tsx            # Homepage (today's digest)
│       │   ├── digest/[date]/
│       │   │   └── page.tsx        # Archive pages
│       │   ├── feed.xml/
│       │   │   └── route.ts        # RSS output
│       │   ├── api/revalidate/
│       │   │   └── route.ts        # Webhook for pipeline to trigger ISR
│       │   ├── sitemap.ts
│       │   ├── robots.ts
│       │   └── opengraph-image.tsx # Dynamic OG images
│       ├── src/components/
│       │   ├── article-card.tsx
│       │   ├── category-section.tsx
│       │   ├── email-capture.tsx
│       │   └── theme-toggle.tsx
│       ├── src/lib/
│       │   └── db.ts               # Drizzle + Neon connection
│       ├── drizzle/
│       │   └── schema.ts           # Drizzle schema (mirrors SQL)
│       ├── package.json
│       └── tailwind.config.ts
├── .github/workflows/
│   └── daily-pipeline.yml          # Cron trigger at 06:15 UTC
├── .env.example
└── README.md
```

## Data Collection

### Sources

| Collector | Source | Library | Details |
|-----------|--------|---------|---------|
| ArxivCollector | cs.CV, cs.LG, eess.IV | `arxiv` (arxiv.py) | Boolean query with geospatial keywords, 200 results/day, 3s rate limit |
| HuggingFaceCollector | Daily papers API | `httpx` | `GET /api/daily_papers?limit=100`, no auth, client-side keyword filter |
| RSSCollector | ~10 feeds | `feedparser` | SpaceNews, ESA Phi-Lab, Google AI Blog, MS Research, Planet Labs, NASA Earthdata, GeoAI Medium |
| WebScraper | Meta AI, SatNews, Maxar | `httpx` + `beautifulsoup4` | For sites without RSS, respect robots.txt, 5-10s rate limit |

### RSS Feed URLs

| Source | URL |
|--------|-----|
| SpaceNews | `https://spacenews.com/feed/` |
| ESA Phi-Lab | `https://blogs.esa.int/philab/feed/` |
| ESA Top News | `https://www.esa.int/rssfeed/TopNews` |
| Google AI Blog | `http://googleaiblog.blogspot.com/atom.xml` |
| Microsoft Research | `https://www.microsoft.com/en-us/research/blog/feed/` |
| Google Earth (Medium) | `https://medium.com/feed/google-earth` |
| Planet Labs (Medium) | `https://medium.com/feed/@planetlabs` |
| NASA Earthdata | `https://www.earthdata.nasa.gov/learn/rss-feeds` |
| GeoAI (Medium) | `https://medium.com/feed/geoai` |

### arXiv Query

```
(cat:cs.CV OR cat:cs.LG OR cat:eess.IV) AND (
  abs:"remote sensing" OR abs:"satellite imagery" OR
  abs:"foundation model" OR abs:"geospatial" OR
  abs:"aerial imagery" OR abs:"zero-shot" OR
  abs:"earth observation" OR abs:"change detection"
)
```

### Deduplication Cascade

1. **Exact match** — arXiv ID matching across arXiv + HuggingFace sources (O(1))
2. **Fuzzy title** — SequenceMatcher similarity >= 0.85
3. **Semantic embedding** — SemHash with `potion-base-8m`, cosine similarity >= 0.92

## AI Processing Pipeline

### Stage 1: Embed (OpenAI text-embedding-3-small)

- Embed title + abstract for each article
- 1536 dimensions (or 512 via `dimensions` param for storage savings)
- Score against 5 pre-defined topic anchors via cosine similarity
- Cost: ~$0.12/month

### Stage 2: Filter (Claude Haiku 4.5 Batch API)

- Model: `claude-haiku-4-5-20251001`
- Input: title + abstract
- Output: structured JSON via tool_use — `{score: 1-10, reasoning: str, primary_topic: str}`
- Threshold: score >= 6 passes to summarization
- ~200 articles in, ~50-100 pass filter
- Cost: ~$3/month

### Stage 3: Summarize (Claude Sonnet 4.5 Batch API)

- Model: `claude-sonnet-4-5-20250514`
- Generate 2-3 sentence "patient" summary: key insight + why it matters
- Also generate: category tag, reading time estimate
- Cost: ~$12/month

### Stage 4: Select for Digest

- Rank by: `0.7 * relevance_score + 0.3 * max(topic_scores)`
- Pick top 10-15 for the daily digest
- Mark `included_in_digest = TRUE, digest_date = today`

### Topic Anchors

5 pre-embedded descriptions representing target topics:

1. **geospatial_foundation_models** — SatMAE, GeoCLIP, Prithvi, Clay, SpectralGPT
2. **zero_shot_object_detection** — Open-vocabulary detection, grounding DINO for remote sensing
3. **satellite_image_segmentation** — Land cover, building footprints, road networks
4. **geospatial_datasets_benchmarks** — Remote sensing datasets, evaluation benchmarks
5. **change_detection_monitoring** — Urban growth, deforestation, disaster assessment

Thresholds (calibrate with real data):
- \>0.75: Highly relevant (core topic)
- 0.55-0.75: Moderately relevant
- <0.55: Low relevance

## Database Schema

PostgreSQL on Neon with pgvector extension.

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE articles (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_url      TEXT UNIQUE NOT NULL,
    source_name     TEXT NOT NULL,
    external_id     TEXT,
    title           TEXT NOT NULL,
    authors         TEXT[],
    abstract        TEXT,
    relevance_score SMALLINT CHECK (relevance_score BETWEEN 1 AND 10),
    relevance_reasoning TEXT,
    primary_topic   TEXT,
    summary         TEXT,
    embedding       vector(512),
    topic_scores    JSONB,
    published_at    TIMESTAMPTZ,
    discovered_at   TIMESTAMPTZ DEFAULT NOW(),
    processed_at    TIMESTAMPTZ,
    included_in_digest BOOLEAN DEFAULT FALSE,
    digest_date     DATE
);

CREATE INDEX idx_embedding ON articles
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 200);

CREATE INDEX idx_relevance ON articles (relevance_score DESC);
CREATE INDEX idx_published ON articles (published_at DESC);
CREATE INDEX idx_digest ON articles (digest_date) WHERE included_in_digest = TRUE;
CREATE INDEX idx_source_url ON articles (source_url);
```

Storage estimate: ~365 MB/year. Fits Neon free tier (0.5 GB) for year 1.

## Frontend

### Stack
- **Framework:** Next.js (App Router) with ISR
- **ORM:** Drizzle → Neon PostgreSQL
- **Styling:** Tailwind CSS
- **Dark mode:** next-themes with system preference detection
- **OG images:** @vercel/og (dynamic daily images)
- **Hosting:** Vercel (Hobby tier, free)

### Rendering Strategy
- ISR with `revalidate: 3600` (1 hour) as baseline
- On-demand revalidation via `revalidatePath('/digest/latest')` triggered by pipeline webhook
- `generateStaticParams()` for known digest dates

### UI Layout
1. **Hero:** Today's top story — large card, AI summary, relevance score
2. **Category sections:** Foundation Models | Remote Sensing | Zero-Shot | SAR/Satellite | Industry
3. **Article card:** Source favicon + headline + 2-3 sentence summary + score + category tags + date
4. **Sidebar:** Email capture, trending topics, archive links
5. **Footer:** RSS link, about page

### SEO
- Dynamic metadata per page
- sitemap.ts auto-generated from digest dates
- robots.ts
- RSS feed at /feed.xml
- JSON-LD structured data (Article schema)

## Newsletter

- **Service:** Buttondown (free < 100 subs, built-in subscriber management)
- **Trigger:** Python pipeline calls Buttondown API after digest is generated
- **Content:** Same articles as website, formatted for email (Markdown-native)
- **Features:** Double opt-in, one-click unsubscribe, GDPR compliant out of the box
- **Upgrade path:** $9/mo for 100-1K subs, $29/mo for automations

## Domain & DNS

- **Registrar:** Cloudflare ($70/year, at-cost, no markup)
- **DNS:** Cloudflare (fastest globally, free DDoS protection)
- **Vercel:** CNAME `geodigest.ai` → `cname.vercel-dns.com`
- **Email forwarding:** ImprovMX (free, 25 aliases) for `hello@geodigest.ai`
- **Email auth:** SPF + DKIM + DMARC records for Buttondown deliverability

## Pipeline Orchestration

GitHub Actions cron at 06:15 UTC daily:

```yaml
name: Daily GeoDigest Pipeline
on:
  schedule:
    - cron: '15 6 * * *'
  workflow_dispatch:

jobs:
  daily-pipeline:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install uv && uv sync
      - name: Run pipeline
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
          DATABASE_URL: ${{ secrets.DATABASE_URL }}
          BUTTONDOWN_API_KEY: ${{ secrets.BUTTONDOWN_API_KEY }}
          REVALIDATE_SECRET: ${{ secrets.REVALIDATE_SECRET }}
        run: uv run python -m geodigest_pipeline
```

Error handling: retry with exponential backoff per stage, critical stage failure (collect) aborts pipeline.

## Cost Summary

| Component | Choice | Monthly Cost |
|-----------|--------|-------------|
| Relevance filtering | Claude Haiku 4.5 Batch | ~$3 |
| Summarization | Claude Sonnet 4.5 Batch | ~$12 |
| Embeddings | OpenAI text-embedding-3-small | ~$0.12 |
| Database | Neon PostgreSQL + pgvector | $0 (year 1) |
| Orchestration | GitHub Actions cron | $0 |
| Hosting | Vercel (Hobby) | $0 |
| Newsletter | Buttondown (<100 subs) | $0 |
| Domain | geodigest.ai (Cloudflare) | ~$5.83 |
| **Total** | | **~$21/month** |

## Python Dependencies

```toml
[project.dependencies]
anthropic = ">=0.40"
openai = ">=1.50"
arxiv = ">=2.1"
feedparser = ">=6.0"
httpx = ">=0.27"
beautifulsoup4 = ">=4.12"
lxml = ">=5.0"
semhash = ">=0.3"
psycopg = {version = ">=3.2", extras = ["binary"]}
pgvector = ">=0.3"

[project.optional-dependencies]
scraping = ["playwright>=1.40"]
dev = ["pytest>=8.0", "mypy>=1.11", "ruff>=0.6"]
```

## Key API Endpoints / Model IDs

| Service | Identifier |
|---------|-----------|
| Claude Haiku | `claude-haiku-4-5-20251001` |
| Claude Sonnet | `claude-sonnet-4-5-20250514` |
| OpenAI Embeddings | `text-embedding-3-small` |
| arXiv API | `http://export.arxiv.org/api/query` |
| HuggingFace Papers | `https://huggingface.co/api/daily_papers` |
| Neon PostgreSQL | Via `DATABASE_URL` env var |
| Buttondown API | `https://api.buttondown.com/v1/` |
