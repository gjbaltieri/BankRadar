import axios from "axios";
import { titleFilter } from "./filters/bank-filters";
import type { Article } from "./interface/Article";
import type { Site } from "./interface/Site";
import { dataParser } from "./parsers/data-parser";
import { setTimeout as sleep } from 'node:timers/promises'

export async function collectArticles(sites: Site[], delayMs = Number(process.env.REQUEST_DELAY_MS ?? 2000)) {
    const articles: Article[] = []
    const uniqueArticles: Article[] = []
    for (const site of sites) {
        for (const [i, source] of site.sources.entries()) {
            if (i > 0 && delayMs > 0) await sleep(delayMs) //adicionado para os testes não aguardarem 2000ms/2seg entre requisições
            try {
                const { data } = await axios.get(source, {
                    timeout: 10_000,
                    responseType: 'text',
                    headers: {
                        'User-Agent': 'BankRadarBot/1.0 (+https://github.com/gjbaltieri/BankRadar)'
                    }
                })
                const results = dataParser(data, source, site.selectors, site.title)

                const validArticle = titleFilter(results)

                articles.push(...validArticle)
            }

            catch (error) {
                console.error(error, 'erro na requisição')
                continue;
            }
        }

    }

    for (const article of articles) {
        if (!uniqueArticles.some(item => item.url === article.url)) {
            uniqueArticles.push(article)
        }
    }

    return uniqueArticles
}
