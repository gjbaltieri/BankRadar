import { incrementReadAttempts, markArticleProcessed } from "./database/repository/bankRepository";
import { saveMention } from "./database/repository/saveMention";
import { analyzeArticleMentions } from "./detectors/analyze-article-mentions";
import { fetchArticleBody } from "./fetch-article-body";

export async function processArticle(url: string, title: string, bodySelectors: string[], id: number, delayMs?: number) {
    try {
        const { body, publishedAt } = await fetchArticleBody(url, bodySelectors, delayMs)
        const mentions = analyzeArticleMentions(title, body)

        const maxAgeDays = Number(process.env.MAX_AGE_DAYS ?? 30)
        const isTooOld = publishedAt !== null && (Date.now() - publishedAt.getTime()) > maxAgeDays * 86_400_000

        if (!isTooOld) {
            for (const mention of mentions) {
                await saveMention(id, mention.bank, mention.level, mention.bodyOccurrences)
            }
        }

        await markArticleProcessed(id, body === null, publishedAt)
        console.log(`[OK] ${url} | corpo=${body !== null} | mencoes=${mentions.length}`)
    } catch (error) {
        console.error("Erro ao processar a matéria:", error)
        await incrementReadAttempts(id)
    }
}