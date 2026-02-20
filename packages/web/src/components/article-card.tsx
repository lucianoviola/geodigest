import type { Article } from "../../drizzle/schema";

const TOPIC_LABELS: Record<string, string> = {
  geospatial_foundation_models: "Foundation Models",
  zero_shot_object_detection: "Zero-Shot",
  satellite_image_segmentation: "Remote Sensing",
  geospatial_datasets_benchmarks: "Datasets",
  change_detection_monitoring: "Change Detection",
  industry_commercial: "Industry",
  general_cv: "Computer Vision",
  other: "Other",
};

const SCORE_COLORS: Record<string, string> = {
  high: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300",
  medium:
    "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300",
  low: "bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400",
};

function scoreLevel(score: number | null): string {
  if (!score) return "low";
  if (score >= 8) return "high";
  if (score >= 6) return "medium";
  return "low";
}

function formatDate(date: Date | string | null): string {
  if (!date) return "";
  const d = typeof date === "string" ? new Date(date) : date;
  return d.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function ArticleCard({
  article,
  featured = false,
}: {
  article: Article;
  featured?: boolean;
}) {
  const level = scoreLevel(article.relevanceScore);
  const topicLabel =
    TOPIC_LABELS[article.primaryTopic ?? "other"] ?? article.primaryTopic;

  return (
    <article
      className={`group rounded-lg border border-zinc-200 bg-white transition-colors hover:border-zinc-300 dark:border-zinc-800 dark:bg-zinc-900 dark:hover:border-zinc-700 ${featured ? "p-6 sm:p-8" : "p-4 sm:p-5"}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            {article.relevanceScore && (
              <span
                className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ${SCORE_COLORS[level]}`}
              >
                {article.relevanceScore}/10
              </span>
            )}
            {topicLabel && (
              <span className="inline-flex items-center rounded-md bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-300">
                {topicLabel}
              </span>
            )}
          </div>

          <h3
            className={`font-semibold leading-snug text-zinc-900 dark:text-zinc-100 ${featured ? "text-xl sm:text-2xl" : "text-base"}`}
          >
            <a
              href={article.sourceUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-indigo-600 dark:hover:text-indigo-400"
            >
              {article.title}
            </a>
          </h3>

          {article.summary && (
            <p
              className={`mt-2 leading-relaxed text-zinc-600 dark:text-zinc-400 ${featured ? "text-base" : "text-sm"}`}
            >
              {article.summary}
            </p>
          )}

          <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-zinc-500 dark:text-zinc-500">
            <span className="font-medium capitalize">
              {article.sourceName}
            </span>
            {article.publishedAt && (
              <>
                <span aria-hidden="true">&middot;</span>
                <time dateTime={new Date(article.publishedAt).toISOString()}>
                  {formatDate(article.publishedAt)}
                </time>
              </>
            )}
            {article.authors && article.authors.length > 0 && (
              <>
                <span aria-hidden="true">&middot;</span>
                <span className="truncate max-w-[200px]">
                  {article.authors.slice(0, 3).join(", ")}
                  {article.authors.length > 3 && " et al."}
                </span>
              </>
            )}
          </div>
        </div>
      </div>
    </article>
  );
}
