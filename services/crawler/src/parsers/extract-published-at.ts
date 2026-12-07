import * as cheerio from "cheerio";

export const publishedAtTags = [
    'meta[property="article:published_time"]',
    'script[type="application/ld+json"]',
    'time[datetime]'
];

function findDatePublished(data: unknown): string | null {
    if (Array.isArray(data)) {
        for (const item of data) {
            const date = findDatePublished(item);
            if (date) return date;
        }
        return null;
    }

    if (typeof data !== 'object' || data === null) return null;

    const obj = data as Record<string, unknown>;

    if (typeof obj.datePublished === 'string') {
        const date = new Date(obj.datePublished);
        if (!Number.isNaN(date.getTime())) return obj.datePublished;
    }

    if (obj['@graph']) return findDatePublished(obj['@graph']);

    return null;
}

export function extractPublishedAt(
    html: string,
    tags: string[] = publishedAtTags
): Date | null {
    const $ = cheerio.load(html);

    for (const tag of tags) {
        if (tag === 'script[type="application/ld+json"]') {
            for (const el of $(tag).toArray()) {
                try {
                    const raw = $(el).text().trim();
                    if (!raw) continue;
                    const found = findDatePublished(JSON.parse(raw));
                    if (found) return new Date(found);
                } catch {
                    continue;
                }
            }
            continue;
        }

        const value = $(tag).first().attr('content') ?? $(tag).first().attr('datetime');
        if (!value) continue;

        const date = new Date(value);
        if (!Number.isNaN(date.getTime())) return date;
    }

    return null;
}