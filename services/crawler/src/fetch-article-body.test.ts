import { describe, it, mock, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import axios from 'axios';
import { fetchArticleBody } from './fetch-article-body';

describe('fetchArticleBody', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('RN-08 / RN-42: deve baixar a matéria com User-Agent identificado e extrair o corpo com os seletores do site', async () => {
        // Arrange
        const url = 'https://www.infomoney.com.br/mercados/itau-resultado';
        const html = `
            <html>
                <body>
                    <header><p>Cabeçalho</p></header>
                    <main>
                        <article>
                            <p>O Itaú anunciou crescimento no crédito.</p>
                            <p>O Nubank também foi citado no relatório.</p>
                        </article>
                    </main>
                </body>
            </html>
        `;
        const getMock = mock.method(axios, 'get', async () => ({ data: html }));

        // Act
        const result = await fetchArticleBody(url, ['body > main > article > p'], 0);

        // Assert
        assert.equal(getMock.mock.callCount(), 1);
        const [calledUrl, config] = getMock.mock.calls[0]?.arguments as unknown as [
            string,
            { timeout?: number; responseType?: string; headers?: Record<string, string> },
        ];
        assert.equal(calledUrl, url);
        assert.equal(config?.timeout, 10_000);
        assert.equal(config?.responseType, 'text');
        assert.equal(
            config?.headers?.['User-Agent'],
            'BankRadarBot/1.0 (+https://github.com/gjbaltieri/BankRadar)'
        );
        assert.deepEqual(result, {
            body: 'O Itaú anunciou crescimento no crédito. O Nubank também foi citado no relatório.',
            publishedAt: null,
        });
    });

    it('RN-21: deve extrair publishedAt junto com o corpo da matéria quando houver meta ou JSON-LD de publicação', async () => {
        // Arrange
        const url = 'https://www.infomoney.com.br/mercados/bradesco-data';
        const html = `
            <html>
                <head>
                    <meta property="article:published_time" content="2026-12-01T14:30:00Z" />
                </head>
                <body>
                    <main>
                        <article><p>Bradesco amplia crédito.</p></article>
                    </main>
                </body>
            </html>
        `;
        mock.method(axios, 'get', async () => ({ data: html }));

        // Act
        const result = await fetchArticleBody(url, ['body > main > article > p'], 0);

        // Assert
        assert.equal(result.body, 'Bradesco amplia crédito.');
        assert.equal(result.publishedAt?.toISOString(), '2026-12-01T14:30:00.000Z');
    });

    it('RN-43: deve retornar body null quando a página estiver com paywall ou sem o seletor esperado', async () => {
        // Arrange
        const url = 'https://valor.globo.com/financas/materia-assinantes';
        mock.method(axios, 'get', async () => ({
            data: '<div id="mc-article-body"><div class="paywall">Assine para ler</div></div>',
        }));

        // Act
        const result = await fetchArticleBody(
            url,
            ['#mc-article-body > article > div.no-paywall'],
            0
        );

        // Assert
        assert.deepEqual(result, { body: null, publishedAt: null });
    });

    it('RN-08: deve respeitar o intervalo mínimo configurado em delayMs antes da requisição', async () => {
        // Arrange
        const delayMs = 20;
        let requestAt = 0;
        mock.method(axios, 'get', async () => {
            requestAt = performance.now();
            return { data: '<article><p>Conteúdo</p></article>' };
        });

        // Act
        const startedAt = performance.now();
        await fetchArticleBody('https://exemplo.com/materia', ['article p'], delayMs);

        // Assert
        const elapsed = requestAt - startedAt;
        assert.ok(
            elapsed >= delayMs - 5,
            `Esperado atraso >= ${delayMs - 5}ms, recebido ${elapsed.toFixed(1)}ms`
        );
    });

    it('deve propagar erro quando a requisição HTTP falhar', async () => {
        // Arrange
        mock.method(axios, 'get', async () => {
            throw new Error('ECONNRESET');
        });

        // Act & Assert
        await assert.rejects(
            () => fetchArticleBody('https://exemplo.com/erro', ['article p'], 0),
            { message: 'ECONNRESET' }
        );
    });
});
