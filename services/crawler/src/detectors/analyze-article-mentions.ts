import { banks } from "../config/banks";
import { detectBanks } from "./bank-detector";

export interface MentionLevel {
    bank: string,
    level: 'destaque' | 'citacao',
    bodyOccurrences: number
}

export function analyzeArticleMentions(title: string, body: string | null): MentionLevel[] {
    const mentions = new Map<string, MentionLevel>()
    const matchs = detectBanks(title, banks)
    for (const match of matchs) {
        mentions.set(match.bank, {
            bank: match.bank,
            level: "destaque",
            bodyOccurrences: 0
        })
    }

    if (body) {
        const bodyMatches = detectBanks(body, banks)
        for (const bodyMatche of bodyMatches) {
            const existing = mentions.get(bodyMatche.bank)
            if (existing) {
                existing.bodyOccurrences = bodyMatche.occurrences
            } else {
                mentions.set(bodyMatche.bank, { bank: bodyMatche.bank, level: 'citacao', bodyOccurrences: bodyMatche.occurrences })
            }
        }

    }
    return [...mentions.values()]
}