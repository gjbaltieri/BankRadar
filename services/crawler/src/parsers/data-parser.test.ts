import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { dataParser } from './data-parser';

describe('dataParser', () => {
    const baseUrl = 'https://www.infomoney.com.br/mercados/';

    it('deve extrair artigos usando múltiplos seletores e resolver URLs relativas e absolutas', () => {
        // Arrange
        const html = `
            <html>
                <body>
                    <h2><a href="/mercados/itau-lucro-recorde">  Itaú registra lucro recorde  </a></h2>
                    <h3><a href="https://externo.com/bradesco-credito">Bradesco amplia crédito</a></h3>
                </body>
            </html>
        `;

        // Act
        const before = Date.now();
        const result = dataParser(html, baseUrl, ['h2 a', 'h3 a']);
        const after = Date.now();

        // Assert
        assert.deepEqual(
            result.map(({ title, url, source }) => ({ title, url, source })),
            [
                {
                    title: 'Itaú registra lucro recorde',
                    url: 'https://www.infomoney.com.br/mercados/itau-lucro-recorde',
                    source: baseUrl,
                },
                {
                    title: 'Bradesco amplia crédito',
                    url: 'https://externo.com/bradesco-credito',
                    source: baseUrl,
                },
            ]
        );
        for (const article of result) {
            assert.ok(article.collectedAt instanceof Date);
            assert.ok(article.collectedAt.getTime() >= before && article.collectedAt.getTime() <= after);
        }
    });

    it('deve ignorar links sem href ou com título vazio/apenas espaços', () => {
        // Arrange
        const html = `
            <h2><a>Sem href</a></h2>
            <h2><a href="/sem-titulo">   </a></h2>
            <h2><a href="/valido">Nubank lança recurso</a></h2>
        `;

        // Act
        const result = dataParser(html, baseUrl, ['h2 a']);

        // Assert
        assert.equal(result.length, 1);
        assert.equal(result[0]?.title, 'Nubank lança recurso');
    });

    it('deve retornar lista vazia para HTML vazio ou lista de seletores vazia', () => {
        // Arrange
        const html = '<h2><a href="/noticia">Notícia</a></h2>';

        // Act
        const fromEmptyHtml = dataParser('', baseUrl, ['h2 a']);
        const fromEmptySelectors = dataParser(html, baseUrl, []);

        // Assert
        assert.deepEqual(fromEmptyHtml, []);
        assert.deepEqual(fromEmptySelectors, []);
    });

    it('deve ignorar href malformado sem abortar a extração dos demais artigos', () => {
        // Arrange
        const html = `
            <h2><a href="http://[url-invalida">Link quebrado</a></h2>
            <h2><a href="/mercados/selic">Taxa Selic mantida</a></h2>
        `;

        // Act
        const result = dataParser(html, baseUrl, ['h2 a']);

        // Assert
        assert.deepEqual(
            result.map(({ title, url, source }) => ({ title, url, source })),
            [
                {
                    title: 'Taxa Selic mantida',
                    url: 'https://www.infomoney.com.br/mercados/selic',
                    source: baseUrl,
                },
            ]
        );
        assert.ok(result[0]?.collectedAt instanceof Date);
    });

    it('deve ignorar links com esquemas não-HTTP (javascript: e mailto:)', () => {
        // Arrange
        const html = `
            <h2><a href="javascript:void(0)">Ação JS</a></h2>
            <h2><a href="mailto:contato@banco.com">Contato</a></h2>
            <h2><a href="/mercados/bacen">Decisão do Bacen</a></h2>
        `;

        // Act
        const result = dataParser(html, baseUrl, ['h2 a']);

        // Assert
        assert.deepEqual(
            result.map(({ title, url, source }) => ({ title, url, source })),
            [
                {
                    title: 'Decisão do Bacen',
                    url: 'https://www.infomoney.com.br/mercados/bacen',
                    source: baseUrl,
                },
            ]
        );
        assert.ok(result[0]?.collectedAt instanceof Date);
    });

    it('RN-19: deve remover #fragmento e parâmetros utm_* (inclusive em maiúsculas como UTM_SOURCE)', () => {
        // Arrange
        const html = `
            <h2><a href="/mercados/itau-balanco#comentarios">Itaú divulga balanço</a></h2>
            <h2><a href="/mercados/nubank-lucro?utm_source=home&utm_medium=banner&utm_campaign=destaque">Nubank cresce</a></h2>
            <h2><a href="https://externo.com/bradesco?UTM_SOURCE=newsletter&Utm_Term=bancos#secao-2">Bradesco anuncia plano</a></h2>
        `;

        // Act
        const result = dataParser(html, baseUrl, ['h2 a']);

        // Assert
        assert.deepEqual(
            result.map((article) => article.url),
            [
                'https://www.infomoney.com.br/mercados/itau-balanco',
                'https://www.infomoney.com.br/mercados/nubank-lucro',
                'https://externo.com/bradesco',
            ]
        );
    });

    it('RN-19: deve preservar parâmetros de query que não são utm_ (ex.: ?id=123)', () => {
        // Arrange
        const html = `
            <h2><a href="/mercados/materia?id=123">Matéria por ID</a></h2>
            <h2><a href="/mercados/relatorio?id=123&utm_source=home&page=2&UTM_CAMPAIGN=topo#resumo">Relatório misto</a></h2>
            <h2><a href="/mercados/artigo?ref_utm=abc&id=456">Parâmetro contendo utm sem prefixo</a></h2>
        `;

        // Act
        const result = dataParser(html, baseUrl, ['h2 a']);

        // Assert
        assert.deepEqual(
            result.map((article) => article.url),
            [
                'https://www.infomoney.com.br/mercados/materia?id=123',
                'https://www.infomoney.com.br/mercados/relatorio?id=123&page=2',
                'https://www.infomoney.com.br/mercados/artigo?ref_utm=abc&id=456',
            ]
        );
    });

    it('RN-20 / RN-35: deve usar sourceName como source quando informado, mantendo baseUrl para resolver links relativos', () => {
        // Arrange
        const html = `
            <h2><a href="/mercados/itau-resultado">Itaú divulga resultado</a></h2>
        `;

        // Act
        const result = dataParser(html, baseUrl, ['h2 a'], 'InfoMoney');

        // Assert
        assert.equal(result.length, 1);
        assert.equal(result[0]?.url, 'https://www.infomoney.com.br/mercados/itau-resultado');
        assert.equal(result[0]?.source, 'InfoMoney');
    });
});
