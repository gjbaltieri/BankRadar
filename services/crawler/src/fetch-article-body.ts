import axios from "axios";
import { setTimeout as sleep } from 'node:timers/promises'
import { extractArticleBody } from "./parsers/extract-article-body";

export async function fetchArticleBody(url: string,
    bodySelectors: string[],
    delayMs: number = Number(process.env.REQUEST_DELAY_MS ?? 2000))
    : Promise<string | null> {

    if (delayMs > 0) await sleep(delayMs);

    const { data } = await axios.get(url, {
        timeout: 10_000,
        responseType: 'text',
        headers: {
            'User-Agent': 'BankRadarBot/1.0 (+https://github.com/gjbaltieri/BankRadar)'
        }
    })
    return extractArticleBody(data, bodySelectors)

}
