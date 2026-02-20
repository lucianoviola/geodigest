import { getLatestDigestDate, getDigestByDate } from "@/lib/queries";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://geodigest.ai";

function escapeXml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

export async function GET() {
  const latestDate = await getLatestDigestDate();
  const articles = latestDate ? await getDigestByDate(latestDate) : [];

  const items = articles
    .map(
      (article) => `
    <item>
      <title>${escapeXml(article.title)}</title>
      <link>${escapeXml(article.sourceUrl)}</link>
      <description>${escapeXml(article.summary || article.abstract || "")}</description>
      <guid isPermaLink="true">${escapeXml(article.sourceUrl)}</guid>
      ${article.publishedAt ? `<pubDate>${new Date(article.publishedAt).toUTCString()}</pubDate>` : ""}
      ${article.primaryTopic ? `<category>${escapeXml(article.primaryTopic)}</category>` : ""}
      <source url="${SITE_URL}/feed.xml">GeoDigest.ai</source>
    </item>`,
    )
    .join("\n");

  const rss = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>GeoDigest.ai</title>
    <link>${SITE_URL}</link>
    <description>Daily AI-curated digest of geospatial computer vision, foundation models, and remote sensing research.</description>
    <language>en-us</language>
    <atom:link href="${SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>
    ${latestDate ? `<lastBuildDate>${new Date(latestDate + "T12:00:00Z").toUTCString()}</lastBuildDate>` : ""}
    ${items}
  </channel>
</rss>`;

  return new Response(rss.trim(), {
    headers: {
      "Content-Type": "application/rss+xml; charset=utf-8",
      "Cache-Control": "public, max-age=3600, s-maxage=3600",
    },
  });
}
