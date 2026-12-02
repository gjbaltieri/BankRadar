import { db } from "../connection/db";

export async function saveMention(articleId: number, bank: string, level: 'destaque' | 'citacao', bodyOccurrences: number) {

    const result = await db.query(`
        INSERT INTO bankradar.mentions
        (article_id, bank, level, body_occurrences)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (article_id, bank) DO NOTHING
        RETURNING id, article_id, bank, level, body_occurrences`,
        [articleId, bank, level, bodyOccurrences]
    )
    return result.rows[0] ?? null
}