CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS articles (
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

CREATE INDEX IF NOT EXISTS idx_embedding ON articles
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 200);

CREATE INDEX IF NOT EXISTS idx_relevance ON articles (relevance_score DESC);
CREATE INDEX IF NOT EXISTS idx_published ON articles (published_at DESC);
CREATE INDEX IF NOT EXISTS idx_digest ON articles (digest_date) WHERE included_in_digest = TRUE;
CREATE INDEX IF NOT EXISTS idx_source_url ON articles (source_url);
