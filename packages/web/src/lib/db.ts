import { neon } from "@neondatabase/serverless";
import { drizzle } from "drizzle-orm/neon-http";
import * as schema from "../../drizzle/schema";

function createDb() {
  const url = process.env.DATABASE_URL;
  if (!url) {
    // Return a proxy that throws on use -- allows build without DATABASE_URL
    return new Proxy({} as ReturnType<typeof drizzle<typeof schema>>, {
      get() {
        throw new Error("DATABASE_URL is not set");
      },
    });
  }
  const sql = neon(url);
  return drizzle({ client: sql, schema });
}

export const db = createDb();
