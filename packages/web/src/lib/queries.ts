import { db } from "./db";
import { articles } from "../../drizzle/schema";
import { desc, eq, and, sql } from "drizzle-orm";

export async function getTodayDigest() {
  const today = new Date().toISOString().split("T")[0];
  return getDigestByDate(today);
}

export async function getDigestByDate(date: string) {
  return db
    .select()
    .from(articles)
    .where(
      and(eq(articles.digestDate, date), eq(articles.includedInDigest, true)),
    )
    .orderBy(
      desc(
        sql`0.7 * ${articles.relevanceScore} + 0.3 * COALESCE((SELECT MAX(value::float) FROM jsonb_each_text(${articles.topicScores})), 0) * 10`,
      ),
    );
}

export async function getDigestDates() {
  const rows = await db
    .selectDistinct({ digestDate: articles.digestDate })
    .from(articles)
    .where(eq(articles.includedInDigest, true))
    .orderBy(desc(articles.digestDate));

  return rows
    .map((r) => r.digestDate)
    .filter((d): d is string => d !== null);
}

export async function getLatestDigestDate(): Promise<string | null> {
  const dates = await getDigestDates();
  return dates[0] ?? null;
}
