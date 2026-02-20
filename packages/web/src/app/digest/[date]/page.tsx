import { notFound } from "next/navigation";
import Link from "next/link";
import { getDigestByDate, getDigestDates } from "@/lib/queries";
import { ArticleCard } from "@/components/article-card";
import type { Metadata } from "next";

export const dynamic = "force-dynamic";
export const revalidate = 3600;

type Props = {
  params: Promise<{ date: string }>;
};

export async function generateStaticParams() {
  if (!process.env.DATABASE_URL) return [];
  const dates = await getDigestDates();
  return dates.map((date) => ({ date }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { date } = await params;
  const formatted = new Date(date + "T12:00:00Z").toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
  return {
    title: `Digest for ${formatted}`,
    description: `Geospatial AI news digest for ${formatted}. AI-curated articles on foundation models, remote sensing, and zero-shot learning.`,
  };
}

export default async function DigestDatePage({ params }: Props) {
  const { date } = await params;

  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) {
    notFound();
  }

  const articles = await getDigestByDate(date);

  if (articles.length === 0) {
    notFound();
  }

  const formatted = new Date(date + "T12:00:00Z").toLocaleDateString("en-US", {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  const [hero, ...rest] = articles;

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
      <div className="mb-2">
        <Link
          href="/"
          className="text-sm text-zinc-500 transition-colors hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100"
        >
          &larr; Back to latest
        </Link>
      </div>

      <div className="mb-8">
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-100 sm:text-3xl">
          {formatted}
        </h1>
        <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-500">
          {articles.length} curated articles
        </p>
      </div>

      <div className="space-y-4">
        <ArticleCard article={hero} featured />
        {rest.map((article) => (
          <ArticleCard key={article.id} article={article} />
        ))}
      </div>
    </div>
  );
}
