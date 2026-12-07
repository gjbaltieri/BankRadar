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

export async function markArticleProcessed(
    articleId: number,
    bodyUnavailable: boolean,
    publishedAt: Date | null,
) {
    const result = await db.query(
        `UPDATE bankradar.articles
         SET
            body_unavailable = $1,
            body_read_at = CURRENT_TIMESTAMP,
            published_at = $3,
            estimated_date = $4
         WHERE id = $2
         RETURNING id, body_unavailable, body_read_at,
                   published_at, estimated_date`,
        [bodyUnavailable, articleId, publishedAt, publishedAt === null]
    );

    return result.rows[0] ?? null;
}

export async function incrementReadAttempts(articleId: number) {
    const result = await db.query(
        `UPDATE bankradar.articles
         SET read_attempts = read_attempts + 1
         WHERE id = $1
         RETURNING id, read_attempts`,
        [articleId]
    );

    return result.rows[0] ?? null;
}

export async function findPendingArticles(maxAttempts = Number(process.env.MAX_READ_ATTEMPTS ?? 3)) {
    const result = await db.query(
        `SELECT id, title, url, source FROM bankradar.articles
         WHERE body_read_at IS NULL AND read_attempts < $1
         ORDER BY collected_at ASC`,
        [maxAttempts]
    );

    return result.rows;
}