import { db } from "../connection/db";

export async function createArticle(
    title: string,
    url: string,
    source: string,
    collectedAt: Date) {
    const result = await db.query(
        `INSERT INTO bankradar.articles
            (title, url, source, collected_at)
         VALUES ($1, $2, $3, $4)
         ON CONFLICT (url) DO NOTHING
         RETURNING id, title, url, source, collected_at`,
        [title, url, source, collectedAt]
    );

    return result.rows[0] ?? null;
}

