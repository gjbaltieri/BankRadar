import * as cheerio from 'cheerio'
import type { Site } from '../interface/Site';

export function extractArticleBody(html: string, bodySelectors: Site["bodySelectors"]): string | null {
    const $ = cheerio.load(html)

    const paragraphs: string[] = [];
    for (const bodySelector of bodySelectors) {
        $(bodySelector).each((index, element) => {
            const content = $(element).text().trim()
            if (content) {
                paragraphs.push(content)
            }
        })

    }
    if (paragraphs.length === 0) return null;
    return paragraphs.join(' ');
}
