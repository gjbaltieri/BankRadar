import { describe, it, mock, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import axios from 'axios';
import { db } from './database/connection/db';
import { processArticle } from './processArticles';

describe('processArticle', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('RN-42 / RN-44 / RN-45: deve salvar menções (destaque e citação) e marcar artigo como processado com corpo disponível', async () => {
        // Arrange
        const url = 'https://www.infomoney.com.br/mercados/itau-nubank';
        const title = 'Itaú amplia oferta de crédito';
        const html = `
            <main>
                <article>
                    <p>O Itaú informou que o Itaú Unibanco superou as metas.</p>
                    <p>O Nubank também expandiu a carteira no trimestre.</p>
                </article>
            </main>
        `;

        mock.method(console, 'log', () => {});
        mock.method(axios, 'get', async () => ({ data: html }));
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        await processArticle(url, title, ['article p'], 1, 0);

        // Assert
        assert.equal(queryMock.mock.callCount(), 3);

        const calls = queryMock.mock.calls.map(
            (call) => call.arguments as unknown as [string, unknown[]]
        );

        assert.match(calls[0]![0], /INSERT\s+INTO\s+bankradar\.mentions\b/i);
        assert.deepEqual(calls[0]![1], [1, 'Itaú', 'destaque', 2]);

        assert.match(calls[1]![0], /INSERT\s+INTO\s+bankradar\.mentions\b/i);
        assert.deepEqual(calls[1]![1], [1, 'Nubank', 'citacao', 1]);

        assert.match(calls[2]![0], /UPDATE\s+bankradar\.articles\b/i);
        assert.match(calls[2]![0], /body_unavailable\s*=\s*\$1/i);
        assert.deepEqual(calls[2]![1], [false, 1, null, true]);
    });

    it('RN-43: deve salvar apenas destaques do título e marcar body_unavailable como true quando houver paywall', async () => {
        // Arrange
        const url = 'https://valor.globo.com/financas/bradesco-paywall';
        const title = 'Bradesco revisa projeções para o setor bancário';
        const paywallHtml = '<div id="mc-article-body"><div class="paywall">Assine para ler</div></div>';

        mock.method(console, 'log', () => {});
        mock.method(axios, 'get', async () => ({ data: paywallHtml }));
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        await processArticle(url, title, ['#mc-article-body > article > div.no-paywall'], 2, 0);

        // Assert
        assert.equal(queryMock.mock.callCount(), 2);

        const calls = queryMock.mock.calls.map(
            (call) => call.arguments as unknown as [string, unknown[]]
        );

        assert.match(calls[0]![0], /INSERT\s+INTO\s+bankradar\.mentions\b/i);
        assert.deepEqual(calls[0]![1], [2, 'Bradesco', 'destaque', 0]);

        assert.match(calls[1]![0], /UPDATE\s+bankradar\.articles\b/i);
        assert.match(calls[1]![0], /body_unavailable\s*=\s*\$1/i);
        assert.deepEqual(calls[1]![1], [true, 2, null, true]);
    });

    it('RN-38 / RN-39: não deve chamar saveMention quando não houver menções, mas deve marcar o artigo como processado', async () => {
        // Arrange
        const url = 'https://www.infomoney.com.br/mercados/banco-de-dados';
        const title = 'Banco de dados em nuvem cresce com uso de IA';
        const html = '<article><p>Empresas de tecnologia ampliaram investimentos sem citar instituições financeiras.</p></article>';

        mock.method(console, 'log', () => {});
        mock.method(axios, 'get', async () => ({ data: html }));
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        await processArticle(url, title, ['article p'], 3, 0);

        // Assert
        assert.equal(queryMock.mock.callCount(), 1);
        const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
        assert.match(sql, /UPDATE\s+bankradar\.articles\b/i);
        assert.match(sql, /body_unavailable\s*=\s*\$1/i);
        assert.deepEqual(params, [false, 3, null, true]);
    });

    it('RN-21: deve salvar publishedAt e marcar estimated_date como false quando a página informar a data recente', async () => {
        // Arrange
        const recentDate = new Date(Date.now() - 2 * 86_400_000);
        const html = `
            <html>
                <head>
                    <meta property="article:published_time" content="${recentDate.toISOString()}" />
                </head>
                <body><article><p>Itaú amplia crédito.</p></article></body>
            </html>
        `;
        mock.method(console, 'log', () => {});
        mock.method(axios, 'get', async () => ({ data: html }));
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        await processArticle('https://exemplo.com/recente', 'Itaú anuncia crédito', ['article p'], 5, 0);

        // Assert
        assert.equal(queryMock.mock.callCount(), 2);
        const calls = queryMock.mock.calls.map(
            (call) => call.arguments as unknown as [string, unknown[]]
        );
        assert.match(calls[0]![0], /INSERT\s+INTO\s+bankradar\.mentions\b/i);
        assert.match(calls[1]![0], /UPDATE\s+bankradar\.articles\b/i);
        assert.deepEqual(calls[1]![1], [false, 5, recentDate, false]);
    });

    it('RN-11: não deve salvar menções quando a data de publicação tiver mais de 30 dias, mas deve marcar como processado', async () => {
        // Arrange
        const previousMaxAge = process.env.MAX_AGE_DAYS;
        delete process.env.MAX_AGE_DAYS;

        const oldDate = new Date(Date.now() - 35 * 86_400_000);
        const html = `
            <html>
                <head>
                    <meta property="article:published_time" content="${oldDate.toISOString()}" />
                </head>
                <body><article><p>Nubank cresceu no ano passado.</p></article></body>
            </html>
        `;
        mock.method(console, 'log', () => {});
        mock.method(axios, 'get', async () => ({ data: html }));
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        try {
            // Act
            await processArticle('https://exemplo.com/antigo', 'Nubank divulga balanço', ['article p'], 6, 0);

            // Assert
            assert.equal(queryMock.mock.callCount(), 1);
            const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
            assert.match(sql, /UPDATE\s+bankradar\.articles\b/i);
            assert.deepEqual(params, [false, 6, oldDate, false]);
        } finally {
            if (previousMaxAge !== undefined) {
                process.env.MAX_AGE_DAYS = previousMaxAge;
            }
        }
    });

    it('RN-46: deve incrementar read_attempts sem quebrar quando axios.get falhar', async () => {
        // Arrange
        const url = 'https://www.infomoney.com.br/mercados/erro-http';
        const title = 'Santander anuncia novos produtos';

        const errorLogMock = mock.method(console, 'error', () => {});
        mock.method(axios, 'get', async () => {
            throw new Error('ECONNRESET');
        });
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        await assert.doesNotReject(() => processArticle(url, title, ['article p'], 4, 0));

        // Assert
        assert.equal(errorLogMock.mock.callCount(), 1);
        assert.equal(queryMock.mock.callCount(), 1);
        const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
        assert.match(sql, /UPDATE\s+bankradar\.articles\b/i);
        assert.match(sql, /read_attempts\s*=\s*read_attempts\s*\+\s*1/i);
        assert.deepEqual(params, [4]);
    });
});
