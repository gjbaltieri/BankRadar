
import 'dotenv/config'
import { sites } from './config/sites'
import { collectArticles } from './collect-articles'
import { createArticle, findPendingArticles } from './database/repository/bankRepository'
import { db } from './database/connection/db'
import { processArticle } from './processArticles';

async function main() {
    try {
        const pendingArticles = await findPendingArticles()
        console.log(`Artigos pendentes para retentar: ${pendingArticles.length}`);
        for (const pending of pendingArticles) {
            const site = sites.find(s => s.title === pending.source)
            if (!site) continue
            await processArticle(pending.url, pending.title, site.bodySelectors, pending.id)
        }

        const articles = await collectArticles(sites)
        console.log(`Artigos aprovados na triagem: ${articles.length}`)

        for (const article of articles) {
            try {
                const saved = await createArticle(article.title, article.url, article.source, article.collectedAt)

                if (!saved) continue

                const site = sites.find(s => s.title === article.source)

                if (!site) continue

                await processArticle(article.url, article.title, site.bodySelectors, saved.id)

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
