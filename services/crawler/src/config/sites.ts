import type { Site } from "../interface/Site.js";

export const sites: Site[] = [
    {
        title: 'InfoMoney',
        domain: 'https://www.infomoney.com.br',
        sources: [
            'https://www.infomoney.com.br/mercados/',
            'https://www.infomoney.com.br/economia/',
            'https://www.infomoney.com.br/ultimas-noticias/'
        ],
        selectors: ['h2 a', 'h3 a'],
        bodySelectors: ['body > main > article > p']
    },
    {
        title: 'Valor Econômico',
        domain: 'https://valor.globo.com',
        sources: [
            'https://valor.globo.com/financas/',
            'https://valor.globo.com/empresas/',
            'https://valor.globo.com/ultimas-noticias/'
        ],
        selectors: [
            'h2.highlight__title > a.bstn-dedupe-url',
            'h2.feed-post-link a'
        ],
        bodySelectors: ['#mc-article-body > article > div.no-paywall']
    },
    {
        title: 'Money Times',
        domain: 'https://www.moneytimes.com.br',
        sources: [
            'https://www.moneytimes.com.br/ultimas-noticias/',
            'https://www.moneytimes.com.br/empresas/'
        ],
        selectors: ['h2 a', 'h3 a'],
        bodySelectors: ['.single_block_news_text > p']
    },
    {
        title: 'Suno Notícias',
        domain: 'https://www.suno.com.br',
        sources: [
            'https://www.suno.com.br/noticias/',
            'https://www.suno.com.br/noticias/todos/',
            'https://www.suno.com.br/noticias/economia/'
        ],
        selectors: ['h2 a', 'h3 a', 'a:has(h2)', 'a:has(h3)'],
        bodySelectors: ['article p']
    },
    {
        title: 'Exame',
        domain: 'https://exame.com',
        sources: [
            'https://exame.com/economia/',
            'https://exame.com/invest/mercados/ultimas-noticias/'
        ],
        selectors: ['h2 a', 'h3 a', 'a:has(h2)', 'a:has(h3)'],
        bodySelectors: [
            '#news-body > p',
            '#news-body > h2',
            '#news-body > ul > li',
            '#news-body > ol > li'
        ]
    },
    {
        title: 'Finsiders Brasil',
        domain: 'https://finsidersbrasil.com.br',
        sources: [
            'https://finsidersbrasil.com.br/'
        ],
        selectors: ['h2 a', 'h3 a', 'a:has(h2)', 'a:has(h3)'],
        bodySelectors: ['.single-content .content p']
    },
    {
        title: 'Seu Dinheiro',
        domain: 'https://www.seudinheiro.com',
        sources: [
            'https://www.seudinheiro.com/',
            'https://www.seudinheiro.com/empresas/'
        ],
        selectors: ['h2 a', 'h3 a', 'a:has(h2)', 'a:has(h3)'],
        bodySelectors: ['.npsd_single-main-content-notice p']
    },
    {
        title: 'InvestNews',
        domain: 'https://investnews.com.br',
        sources: [
            'https://investnews.com.br/ultimas/',
            'https://investnews.com.br/financas/',
            'https://investnews.com.br/negocios/',
            'https://investnews.com.br/economia/'
        ],
        selectors: ['h2 a', 'h3 a', 'a:has(h2)', 'a:has(h3)'],
        bodySelectors: ['article p']
    },
    {
        title: 'Bloomberg Línea',
        domain: 'https://www.bloomberglinea.com.br',
        sources: [
            'https://www.bloomberglinea.com.br/',
            'https://www.bloomberglinea.com.br/tags/mercados/',
            'https://www.bloomberglinea.com.br/negocios/'
        ],
        selectors: ['h2 a', 'h3 a', 'a:has(h2)', 'a:has(h3)'],
        bodySelectors: ['article p']
    },
    {
        title: 'CNN Brasil',
        domain: 'https://www.cnnbrasil.com.br',
        sources: [
            'https://www.cnnbrasil.com.br/economia/',
            'https://www.cnnbrasil.com.br/money/'
        ],
        selectors: ['h2 a', 'h3 a', 'a:has(h2)', 'a:has(h3)'],
        bodySelectors: ['article p']
    }
];