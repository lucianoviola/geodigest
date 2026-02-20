import { revalidatePath } from "next/cache";
import { NextResponse } from "next/server";

const REVALIDATE_SECRET = process.env.REVALIDATE_SECRET;

export async function POST(request: Request) {
  try {
    const body = await request.json();

    if (!REVALIDATE_SECRET || body.secret !== REVALIDATE_SECRET) {
      return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
    }

    revalidatePath("/");
    revalidatePath("/feed.xml");
    revalidatePath("/sitemap.xml");

    if (body.date) {
      revalidatePath(`/digest/${body.date}`);
    }

    return NextResponse.json({
      revalidated: true,
      date: body.date ?? null,
      timestamp: new Date().toISOString(),
    });
  } catch {
    return NextResponse.json(
      { error: "Invalid request body." },
      { status: 400 },
    );
  }
}
