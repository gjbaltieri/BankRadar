
import 'dotenv/config'
import { sites } from './config/sites'
import { collectArticles } from './collect-articles'
import { createArticle, incrementReadAttempts, markArticleProcessed } from './database/repository/bankRepository'
import { db } from './database/connection/db'
import { fetchArticleBody } from './fetch-article-body'
import { analyzeArticleMentions } from './detectors/analyze-article-mentions'
import { saveMention } from './database/repository/saveMention'

async function main() {
    try {
        const articles = await collectArticles(sites)

        for (const article of articles) {
            try {
                const saved = await createArticle(article.title, article.url, article.source, article.collectedAt)

                if (!saved) continue

                const site = sites.find(s => s.sources.includes(article.source))

                if (!site) continue

                try {
                    const body = await fetchArticleBody(article.url, site.bodySelectors)
                    const mentions = analyzeArticleMentions(article.title, body)

                    for (const mention of mentions) {
                        await saveMention(saved.id, mention.bank, mention.level, mention.bodyOccurrences)
                    }

                    await markArticleProcessed(saved.id, body === null)
                } catch (error) {
                    console.error("Erro ao processar a matéria:", error)
                    await incrementReadAttempts(saved.id)
                }
            } catch (error) {
                console.error("Erro ao processar a requisição:", error)
            }
        }
    } catch (error) {
        console.error("Erro ao coletar as matérias:", error)
    } finally {
        await db.end()
    }
}

await main()
