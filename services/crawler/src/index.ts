import 'dotenv/config'
import { sites } from './config/sites'
import { collectArticles } from './collect-articles';
import { createArticle } from './database/repository/bankRepository';
import { db } from './database/connection/db';

async function main() {
    try {
        const articles = await collectArticles(sites);
        for (const article of articles) {
            await createArticle(
                article.title,
                article.url,
                article.source,
                article.collectedAt
            )
        }
        console.log(articles);

    } catch (error) {
        console.error("Erro ao processar a requisição:", error);
    }
    finally {
        await db.end() //encerrar conexão com a DB
    }
}
await main();