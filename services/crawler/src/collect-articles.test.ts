import { describe, it, mock, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import axios from 'axios';
import { collectArticles } from './collect-articles';
import type { Site } from './interface/Site';

describe('collectArticles', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('deve coletar, parsear e filtrar artigos bancários de múltiplos sites e fontes', async () => {
        // Arrange
        const sites: Site[] = [
            {
                title: 'Portal A',
                domain: 'https://portala.com.br',
                sources: ['https://portala.com.br/mercados/', 'https://portala.com.br/economia/'],
                selectors: ['h2 a'],
                bodySelectors: [],
            },
            {
                title: 'Portal B',
                domain: 'https://portalb.com.br',
                sources: ['https://portalb.com.br/financas/'],
                selectors: ['h3 a'],
                bodySelectors: [],
            },
        ];

        const responses: Record<string, string> = {
            'https://portala.com.br/mercados/': `
                <h2><a href="/noticia/1">Bradesco divulga balanço trimestral</a></h2>
                <h2><a href="/noticia/2">Campeonato de futebol começa hoje</a></h2>
            `,
            'https://portala.com.br/economia/': `
                <h2><a href="/noticia/3">IPCA desacelera em outubro</a></h2>
            `,
            'https://portalb.com.br/financas/': `
                <h3><a href="/materia/4">Banco Central atualiza regras do Open Finance</a></h3>
            `,
        };

        const getMock = mock.method(axios, 'get', async (url: string) => ({
            data: responses[url] ?? '',
        }));

        // Act
        const result = await collectArticles(sites, 0);

        // Assert
        assert.equal(getMock.mock.callCount(), 3);
        const firstCallArgs = getMock.mock.calls[0]?.arguments;
        assert.equal(firstCallArgs?.[0], 'https://portala.com.br/mercados/');
        assert.equal((firstCallArgs?.[1] as { timeout?: number })?.timeout, 10_000);
        assert.equal((firstCallArgs?.[1] as { responseType?: string })?.responseType, 'text');

        assert.deepEqual(
            result.map(({ title, url, source }) => ({ title, url, source })),
            [
                {
                    title: 'Bradesco divulga balanço trimestral',
                    url: 'https://portala.com.br/noticia/1',
                    source: 'https://portala.com.br/mercados/',
                },
                {
                    title: 'IPCA desacelera em outubro',
                    url: 'https://portala.com.br/noticia/3',
                    source: 'https://portala.com.br/economia/',
                },
                {
                    title: 'Banco Central atualiza regras do Open Finance',
                    url: 'https://portalb.com.br/materia/4',
                    source: 'https://portalb.com.br/financas/',
                },
            ]
        );
        for (const article of result) {
            assert.ok(article.collectedAt instanceof Date);
        }
    });

    it('deve remover artigos duplicados com a mesma URL entre fontes diferentes', async () => {
        // Arrange
        const sites: Site[] = [
            {
                title: 'Portal A',
                domain: 'https://portala.com.br',
                sources: ['https://portala.com.br/mercados/', 'https://portala.com.br/ultimas/'],
                selectors: ['h2 a'],
                bodySelectors: [],
            },
        ];

        mock.method(axios, 'get', async () => ({
            data: '<h2><a href="/materia-repetida">Itaú amplia linha de crédito</a></h2>',
        }));

        // Act
        const result = await collectArticles(sites, 0);

        // Assert
        assert.equal(result.length, 1);
        assert.equal(result[0]?.url, 'https://portala.com.br/materia-repetida');
    });

    it('deve continuar coletando das demais fontes quando uma requisição falhar', async () => {
        // Arrange
        const sites: Site[] = [
            {
                title: 'Portal Instável',
                domain: 'https://instavel.com.br',
                sources: ['https://instavel.com.br/erro/', 'https://instavel.com.br/ok/'],
                selectors: ['h2 a'],
                bodySelectors: [],
            },
        ];

        const errorLogMock = mock.method(console, 'error', () => { });
        mock.method(axios, 'get', async (url: string) => {
            if (url.endsWith('/erro/')) {
                throw new Error('ECONNRESET');
            }
            return {
                data: '<h2><a href="/santander">Santander reduz juros</a></h2>',
            };
        });

        // Act
        const result = await collectArticles(sites, 0);

        // Assert
        assert.equal(errorLogMock.mock.callCount(), 1);
        assert.equal(result.length, 1);
        assert.equal(result[0]?.title, 'Santander reduz juros');
    });

    it('deve retornar lista vazia quando não houver sites ou fontes configuradas', async () => {
        // Arrange
        const getMock = mock.method(axios, 'get', async () => ({ data: '' }));

        // Act
        const fromEmptySites = await collectArticles([], 0);
        const fromEmptySources = await collectArticles(
            [{ title: 'Vazio', domain: 'https://vazio.com', sources: [], selectors: ['h2 a'], bodySelectors: [] }],
            0
        );

        // Assert
        assert.deepEqual(fromEmptySites, []);
        assert.deepEqual(fromEmptySources, []);
        assert.equal(getMock.mock.callCount(), 0);
    });

    it('RN-08: deve enviar User-Agent identificado e respeitar o intervalo mínimo entre requisições ao mesmo site', async () => {
        // Arrange
        const delayMs = 20;
        const sites: Site[] = [
            {
                title: 'Portal A',
                domain: 'https://portala.com.br',
                sources: [
                    'https://portala.com.br/mercados/',
                    'https://portala.com.br/economia/',
                    'https://portala.com.br/financas/',
                ],
                selectors: ['h2 a'],
                bodySelectors: [],
            },
        ];

        const callTimestamps: number[] = [];
        const getMock = mock.method(axios, 'get', async () => {
            callTimestamps.push(performance.now());
            return { data: '' };
        });

        // Act
        await collectArticles(sites, delayMs);

        // Assert
        assert.equal(getMock.mock.callCount(), 3);
        for (const call of getMock.mock.calls) {
            const config = call.arguments[1] as { headers?: Record<string, string> };
            assert.equal(
                config?.headers?.['User-Agent'],
                'BankRadarBot/1.0 (+https://github.com/gjbaltieri/BankRadar)'
            );
        }

        const firstInterval = callTimestamps[1]! - callTimestamps[0]!;
        const secondInterval = callTimestamps[2]! - callTimestamps[1]!;
        assert.ok(firstInterval >= delayMs - 5, `Esperado intervalo >= ${delayMs - 5}ms, recebido ${firstInterval.toFixed(1)}ms`);
        assert.ok(secondInterval >= delayMs - 5, `Esperado intervalo >= ${delayMs - 5}ms, recebido ${secondInterval.toFixed(1)}ms`);
    });
});
