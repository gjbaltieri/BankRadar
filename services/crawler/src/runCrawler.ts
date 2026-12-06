import { collectArticles } from "./collect-articles";
import { sites } from "./config/sites";
import { createArticle, findPendingArticles } from "./database/repository/bankRepository";
import { processArticle } from "./processArticles";

export async function runCrawler() {
    try {
        const pendingArticles = await findPendingArticles()

        console.log(`Artigos pendentes para retentar: ${pendingArticles.length}`)

        for (const pending of pendingArticles) {
            const site = sites.find(s => s.title === pending.source)

            if (!site) continue

            await processArticle(pending.url, pending.title, site.bodySelectors, pending.id)
        }

        console.log(`Iniciando coleta em ${sites.length} fontes...`)

        const articles = await collectArticles(sites)

        console.log(`Artigos aprovados na triagem: ${articles.length}`)

        let novos = 0
        let existentes = 0

        for (const [i, article] of articles.entries()) {
            try {
                const saved = await createArticle(article.title, article.url, article.source, article.collectedAt)

                if (!saved) {
                    existentes++
                    continue
                }

                novos++

                const site = sites.find(s => s.title === article.source)

                if (!site) continue

                console.log(`[${i + 1}/${articles.length}] (${article.source}) ${article.title}`)

                await processArticle(article.url, article.title, site.bodySelectors, saved.id)

            } catch (error) {
                console.error("Erro ao processar a requisição:", error)
            }
        }

        console.log(`Coleta finalizada | novos: ${novos} | já existentes: ${existentes}`)

    } catch (error) {
        console.error("Erro ao coletar as matérias:", error)
    }
}