import { ImageResponse } from "next/og";
import { getLatestDigestDate, getDigestByDate } from "@/lib/queries";

export const runtime = "edge";
export const alt = "GeoDigest.ai - Daily AI-Curated Geospatial News";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default async function Image() {
  let headline = "Daily AI-Curated Geospatial News";
  let dateStr = "";

  try {
    const latestDate = await getLatestDigestDate();
    if (latestDate) {
      dateStr = new Date(latestDate + "T12:00:00Z").toLocaleDateString(
        "en-US",
        {
          year: "numeric",
          month: "long",
          day: "numeric",
        },
      );
      const articles = await getDigestByDate(latestDate);
      if (articles.length > 0) {
        headline = articles[0].title;
      }
    }
  } catch {
    // Fall through with defaults
  }

  return new ImageResponse(
    (
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          width: "100%",
          height: "100%",
          backgroundColor: "#09090b",
          padding: "60px",
        }}
      >
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div
            style={{
              display: "flex",
              alignItems: "baseline",
              gap: "12px",
              marginBottom: "8px",
            }}
          >
            <span
              style={{
                fontSize: "36px",
                fontWeight: 700,
                color: "#e4e4e7",
              }}
            >
              GeoDigest
            </span>
            <span
              style={{
                fontSize: "36px",
                fontWeight: 700,
                color: "#818cf8",
              }}
            >
              .ai
            </span>
          </div>
          {dateStr && (
            <span
              style={{
                fontSize: "20px",
                color: "#71717a",
              }}
            >
              {dateStr}
            </span>
          )}
        </div>

        <div
          style={{
            display: "flex",
            fontSize: "48px",
            fontWeight: 600,
            color: "#fafafa",
            lineHeight: 1.2,
            maxWidth: "900px",
          }}
        >
          {headline.length > 100 ? headline.slice(0, 97) + "..." : headline}
        </div>

        <div
          style={{
            display: "flex",
            fontSize: "18px",
            color: "#a1a1aa",
          }}
        >
          Foundation Models | Remote Sensing | Zero-Shot | SAR | Industry
        </div>
      </div>
    ),
    { ...size },
  );
}
