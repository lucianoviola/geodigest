import type { MetadataRoute } from "next";
import { getDigestDates } from "@/lib/queries";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "https://geodigest.ai";

export const dynamic = "force-dynamic";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const dates = await getDigestDates();

  const digestPages = dates.map((date) => ({
    url: `${SITE_URL}/digest/${date}`,
    lastModified: new Date(date + "T12:00:00Z"),
    changeFrequency: "never" as const,
  }));

  return [
    {
      url: SITE_URL,
      lastModified: new Date(),
      changeFrequency: "daily",
      priority: 1,
    },
    ...digestPages,
  ];
}
