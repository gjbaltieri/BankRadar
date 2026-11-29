import type { Article } from "../interface/Article";
import { normalizeText } from "../utils/normalize-text";
import { banks } from '../config/banks'

const sectorKeywords: string[] = [
    ...banks.flatMap(bank => bank.terms),
    // Setor bancário e variações
    'banco',
    'bancos',
    'bancário',
    'bancária',
    'bancários',
    'bancárias',
    'fintech',
    'fintechs',
    'instituição financeira',
    'instituições financeiras',
    'sistema financeiro',
    'mercado financeiro',
    'Febraban',

    // Órgãos reguladores e garantia
    'Bacen',
    'Copom',
    'CMN',
    'CVM',
    'Conselho Monetário Nacional',
    'FGC',

    // Crédito e produtos bancários
    'crédito',
    'empréstimo',
    'empréstimos',
    'financiamento',
    'financiamentos',
    'consignado',
    'cheque especial',
    'conta corrente',
    'conta digital',
    'Pix',
    'open finance',

    // Indicadores e riscos
    'juros',
    'Selic',
    'inadimplência',
    'spread',
    'IPCA',
    'inflação',
    'endividamento',
    'provisão para devedores',
    'recuperação judicial',
    'liquidação extrajudicial',
    'reestruturação financeira',
];

export function titleFilter(articles: Article[]): Article[] {
    return articles.filter(article => {
        const titulo = ` ${normalizeText(article.title)} `;

        return sectorKeywords.some(keyword =>
            titulo.includes(` ${normalizeText(keyword)} `)
        );
    });
}