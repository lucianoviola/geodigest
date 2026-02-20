import Link from "next/link";
import { getDigestByDate, getDigestDates, getLatestDigestDate } from "@/lib/queries";
import { ArticleCard } from "@/components/article-card";
import { EmailCapture } from "@/components/email-capture";
import type { Article } from "../../drizzle/schema";

export const dynamic = "force-dynamic";
export const revalidate = 3600;

const CATEGORY_ORDER = [
  "geospatial_foundation_models",
  "satellite_image_segmentation",
  "zero_shot_object_detection",
  "change_detection_monitoring",
  "geospatial_datasets_benchmarks",
  "industry_commercial",
  "general_cv",
  "other",
];

const CATEGORY_LABELS: Record<string, string> = {
  geospatial_foundation_models: "Foundation Models",
  zero_shot_object_detection: "Zero-Shot Detection",
  satellite_image_segmentation: "Remote Sensing & Segmentation",
  geospatial_datasets_benchmarks: "Datasets & Benchmarks",
  change_detection_monitoring: "SAR / Change Detection",
  industry_commercial: "Industry",
  general_cv: "Computer Vision",
  other: "Other",
};

function groupByTopic(articles: Article[]): Record<string, Article[]> {
  const groups: Record<string, Article[]> = {};
  for (const article of articles) {
    const topic = article.primaryTopic ?? "other";
    if (!groups[topic]) groups[topic] = [];
    groups[topic].push(article);
  }
  return groups;
}

function formatDigestDate(date: string): string {
  return new Date(date + "T12:00:00Z").toLocaleDateString("en-US", {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });
}

export default async function HomePage() {
  const latestDate = await getLatestDigestDate();
  const articles = latestDate ? await getDigestByDate(latestDate) : [];
  const archiveDates = await getDigestDates();

  if (articles.length === 0) {
    return <EmptyState />;
  }

  const [hero, ...rest] = articles;
  const grouped = groupByTopic(rest);

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-100 sm:text-3xl">
          {latestDate ? formatDigestDate(latestDate) : "Today's Digest"}
        </h1>
        <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-500">
          {articles.length} curated articles from geospatial AI research and
          industry
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-[1fr_280px]">
        <div className="space-y-10">
          {/* Hero */}
          <section>
            <ArticleCard article={hero} featured />
          </section>

          {/* Category sections */}
          {CATEGORY_ORDER.map((topic) => {
            const topicArticles = grouped[topic];
            if (!topicArticles || topicArticles.length === 0) return null;
            return (
              <section key={topic}>
                <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-zinc-500 dark:text-zinc-400">
                  <span className="h-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
                  <span>{CATEGORY_LABELS[topic] ?? topic}</span>
                  <span className="h-px flex-1 bg-zinc-200 dark:bg-zinc-800" />
                </h2>
                <div className="space-y-3">
                  {topicArticles.map((article) => (
                    <ArticleCard key={article.id} article={article} />
                  ))}
                </div>
              </section>
            );
          })}
        </div>

        {/* Sidebar */}
        <aside className="space-y-6">
          <div className="rounded-lg border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">
            <h3 className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
              Get the daily digest
            </h3>
            <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-500">
              Geospatial AI news delivered to your inbox every morning.
            </p>
            <div className="mt-3">
              <EmailCapture />
            </div>
          </div>

          <div className="rounded-lg border border-zinc-200 bg-white p-5 dark:border-zinc-800 dark:bg-zinc-900">
            <h3 className="mb-3 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
              Archive
            </h3>
            <ul className="space-y-1.5">
              {archiveDates.slice(0, 14).map((date) => (
                <li key={date}>
                  <Link
                    href={`/digest/${date}`}
                    className="text-sm text-zinc-600 transition-colors hover:text-indigo-600 dark:text-zinc-400 dark:hover:text-indigo-400"
                  >
                    {formatDigestDate(date)}
                  </Link>
                </li>
              ))}
            </ul>
            {archiveDates.length > 14 && (
              <p className="mt-2 text-xs text-zinc-400">
                + {archiveDates.length - 14} more
              </p>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="mx-auto flex max-w-2xl flex-col items-center px-4 py-24 text-center">
      <div className="mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50 dark:bg-indigo-900/30">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 24 24"
          fill="currentColor"
          className="h-8 w-8 text-indigo-600 dark:text-indigo-400"
        >
          <path d="M21.721 12.752a9.711 9.711 0 00-.945-5.003 12.754 12.754 0 01-4.339 2.708 18.991 18.991 0 01-.214 4.772 17.165 17.165 0 005.498-2.477zM14.634 15.55a17.324 17.324 0 00.332-4.647c-.952.227-1.945.347-2.966.347-1.021 0-2.014-.12-2.966-.347a17.515 17.515 0 00.332 4.647 17.385 17.385 0 005.268 0zM9.772 17.119a18.963 18.963 0 004.456 0A17.182 17.182 0 0112 21.724a17.18 17.18 0 01-2.228-4.605zM7.777 15.23a18.87 18.87 0 01-.214-4.774 12.753 12.753 0 01-4.34-2.708 9.711 9.711 0 00-.944 5.004 17.165 17.165 0 005.498 2.477zM21.356 14.752a9.765 9.765 0 01-7.478 6.817 18.64 18.64 0 001.988-4.718 18.627 18.627 0 005.49-2.098zM2.644 14.752c1.682.971 3.53 1.688 5.49 2.099a18.64 18.64 0 001.988 4.718 9.765 9.765 0 01-7.478-6.816zM13.878 2.43a9.755 9.755 0 016.116 3.986 11.267 11.267 0 01-3.746 2.504 18.63 18.63 0 00-2.37-6.49zM12 2.276a17.152 17.152 0 012.805 7.121c-.897.23-1.837.353-2.805.353-.968 0-1.908-.122-2.805-.353A17.151 17.151 0 0112 2.276zM10.122 2.43a18.629 18.629 0 00-2.37 6.49 11.266 11.266 0 01-3.746-2.504 9.754 9.754 0 016.116-3.985z" />
        </svg>
      </div>
      <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-100">
        GeoDigest.ai
      </h1>
      <p className="mt-2 text-zinc-500 dark:text-zinc-500">
        Daily AI-curated geospatial news is coming soon. The pipeline is
        collecting and processing the latest research in foundation models,
        remote sensing, and zero-shot learning.
      </p>
      <p className="mt-4 text-sm text-zinc-400">
        Check back soon for the first digest.
      </p>
    </div>
  );
}
