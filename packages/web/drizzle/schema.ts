import {
  pgTable,
  uuid,
  text,
  smallint,
  boolean,
  date,
  timestamp,
  jsonb,
  index,
} from "drizzle-orm/pg-core";

export const articles = pgTable(
  "articles",
  {
    id: uuid("id").primaryKey().defaultRandom(),
    sourceUrl: text("source_url").unique().notNull(),
    sourceName: text("source_name").notNull(),
    externalId: text("external_id"),
    title: text("title").notNull(),
    authors: text("authors").array(),
    abstract: text("abstract"),
    relevanceScore: smallint("relevance_score"),
    relevanceReasoning: text("relevance_reasoning"),
    primaryTopic: text("primary_topic"),
    summary: text("summary"),
    topicScores: jsonb("topic_scores"),
    publishedAt: timestamp("published_at", { withTimezone: true }),
    discoveredAt: timestamp("discovered_at", { withTimezone: true }).defaultNow(),
    processedAt: timestamp("processed_at", { withTimezone: true }),
    includedInDigest: boolean("included_in_digest").default(false),
    digestDate: date("digest_date"),
  },
  (table) => [
    index("idx_relevance").on(table.relevanceScore),
    index("idx_published").on(table.publishedAt),
    index("idx_digest").on(table.digestDate),
  ],
);

export type Article = typeof articles.$inferSelect;
