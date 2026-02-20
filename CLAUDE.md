# GeoDigest.ai

Daily AI-curated news digest for geospatial computer vision, foundation models, and remote sensing.

## Architecture

Monorepo with two packages:

```
packages/pipeline/   # Python 3.12 — data collection + AI processing
packages/web/        # Next.js 16 + React 19 — frontend + API routes
```

Shared PostgreSQL+pgvector database on Neon. Single OpenAI API key for all AI operations.

## Pipeline (`packages/pipeline/`)

**Entry point:** `python -m geodigest_pipeline`

**Stages:** collect -> dedup -> store -> embed -> filter -> summarize -> select_digest

**AI models:**
- `text-embedding-3-small` (512 dims) — article embeddings + topic similarity
- `gpt-5-nano` — relevance scoring (1-10) with JSON structured output
- `gpt-5-mini` — article summarization

**Important:** Both gpt-5-nano and gpt-5-mini are reasoning models. Use `max_completion_tokens` (NOT `max_tokens`), and set it to >= 2048 to allow room for internal reasoning tokens.

**Data sources:** arXiv API, HuggingFace daily papers, RSS feeds (8 feeds), web scrapers

**Package manager:** uv

### Commands

```bash
cd packages/pipeline
uv sync --all-extras          # Install deps
uv run pytest -v              # Run tests (26 tests)
uv run ruff check src/ tests/ # Lint
uv run ruff format --check src/ tests/
uv run python -m geodigest_pipeline  # Run full pipeline
```

### Key files

- `src/geodigest_pipeline/pipeline.py` — orchestrator, stage definitions
- `src/geodigest_pipeline/storage/db.py` — ArticleStore (use as context manager for connection reuse)
- `src/geodigest_pipeline/processing/filtering.py` — gpt-5-nano relevance filter
- `src/geodigest_pipeline/processing/summarizer.py` — gpt-5-mini summarizer
- `src/geodigest_pipeline/processing/embeddings.py` — OpenAI embeddings + topic scoring
- `src/geodigest_pipeline/collectors/` — arXiv, HuggingFace, RSS, scraper
- `sql/001_schema.sql` — PostgreSQL schema with pgvector

## Web (`packages/web/`)

**Framework:** Next.js 16 App Router, Tailwind CSS v4, next-themes (dark mode)

**ORM:** Drizzle ORM with `@neondatabase/serverless`

**Routes:**
- `/` — Today's digest (force-dynamic, ISR 1h)
- `/digest/[date]` — Archive pages (SSG)
- `/feed.xml` — RSS 2.0
- `/api/subscribe` — Buttondown newsletter signup
- `/api/revalidate` — Webhook for ISR trigger from pipeline

### Commands

```bash
cd packages/web
npm ci                # Install deps
npm run dev           # Dev server on :3000
npm run build         # Production build
npm run lint          # ESLint
```

### Key files

- `src/app/page.tsx` — Homepage with hero + category sections
- `src/lib/queries.ts` — DB query helpers (getTodayDigest, getDigestByDate, etc.)
- `src/lib/db.ts` — Neon serverless connection
- `drizzle/schema.ts` — Drizzle schema matching PostgreSQL
- `src/components/article-card.tsx` — Article display component

## Environment Variables

Required in `.env` (project root, gitignored):

```
DATABASE_URL=postgresql://...     # Neon connection string
OPENAI_API_KEY=sk-proj-...        # OpenAI API key
BUTTONDOWN_API_KEY=               # Optional, for newsletter
REVALIDATE_SECRET=                # Shared secret for ISR webhook
REVALIDATE_URL=                   # Frontend revalidation endpoint
```

The web app reads from `packages/web/.env.local` (also gitignored).

## CI/CD

- `.github/workflows/ci.yml` — Runs on push/PR: ruff + pytest (pipeline), eslint + build (web)
- `.github/workflows/daily-pipeline.yml` — Cron at 06:15 UTC daily

## Database

PostgreSQL + pgvector on Neon (free tier). Schema in `packages/pipeline/sql/001_schema.sql`.

Key table: `articles` with columns for source metadata, embedding (vector(512)), topic_scores (jsonb), relevance_score, summary, digest_date.

## Conventions

- Follow `~/.claude/CLAUDE.md` global Python rules (type hints, ruff, no print in libs, etc.)
- Pipeline: use `logging` module, module-scoped loggers
- DB store: always use `ArticleStore` as context manager (`with ArticleStore() as store:`)
- Embeddings: batch with `embed_texts()`, max batch size 16, truncate text to 2000 chars
- Tests live in `packages/pipeline/tests/`, run with `uv run pytest`
