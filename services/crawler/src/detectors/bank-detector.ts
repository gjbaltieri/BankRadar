import { banks } from "../config/banks";
import type { Bank } from "../interface/Banks";
import { normalizeText } from "../utils/normalize-text";

export interface BankMatch {
    bank: string;
    occurrences: number;
}

export function detectBanks(text: string, bankList: Bank[] = banks): BankMatch[] {
    // Limpa acentos, maiúsculas e pontuação uma vez só antes de começar
    const clean = normalizeText(text);
    // Se sobrou texto vazio, nem percorre a lista de bancos
    if (!clean) return [];

    // Coloca espaço no início e no fim para buscar sempre por palavra inteira (evita "Bradescard" casar com "Bradesco")
    const normalizedText = ` ${clean} `;
    const results: BankMatch[] = [];

    for (const bank of bankList) {
        let occurrences = 0;

        // Normaliza os termos do banco, descarta vazios e ordena do maior pro menor
        // para que "itau unibanco" seja contado antes de "itau" (sem duplicar a contagem)
        const terms = bank.terms
            .map(normalizeText)
            .filter(Boolean)
            .sort((a, b) => b.length - a.length);

        // Trabalha em uma cópia do texto para cada banco, assim apagar um termo não afeta os outros bancos
        let restText = normalizedText;

        for (const term of terms) {
            // Enquanto o termo inteiro ainda existir no texto, conta +1 e remove essa ocorrência
            // trocando por um espaço (preservando a separação das palavras vizinhas)
            while (restText.includes(` ${term} `)) {
                occurrences++;
                restText = restText.replace(` ${term} `, ' ');
            }
        }

        // Só inclui no resultado os bancos que realmente apareceram pelo menos uma vez
        if (occurrences > 0) {
            results.push({
                bank: bank.name,
                occurrences,
            });
        }
    }

    return results;
}