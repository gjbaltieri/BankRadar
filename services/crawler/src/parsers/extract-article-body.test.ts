import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { extractArticleBody } from './extract-article-body';

describe('extractArticleBody', () => {
    it('RN-42: deve extrair e concatenar parágrafos do corpo usando o seletor próprio do site, ignorando conteúdo externo', () => {
        // Arrange
        const html = `
            <html>
                <body>
                    <header><p>Menu de navegação</p></header>
                    <main>
                        <article>
                            <p>  O <strong>Itaú</strong> divulgou resultados acima do esperado.  </p>
                            <p>O <a href="/nubank">Nubank</a> também ampliou a base de clientes.</p>
                        </article>
                    </main>
                    <footer><p>Rodapé do portal</p></footer>
                </body>
            </html>
        `;

        // Act
        const result = extractArticleBody(html, ['body > main > article > p']);

        // Assert
        assert.equal(
            result,
            'O Itaú divulgou resultados acima do esperado. O Nubank também ampliou a base de clientes.'
        );
    });

    it('RN-42: deve combinar texto extraído de múltiplos seletores na ordem configurada', () => {
        // Arrange
        const html = `
            <article>
                <div class="subtitulo">Resumo do setor bancário</div>
                <div class="corpo"><p>Bradesco anuncia nova linha de crédito.</p></div>
            </article>
        `;

        // Act
        const result = extractArticleBody(html, ['.subtitulo', '.corpo p']);

        // Assert
        assert.equal(result, 'Resumo do setor bancário Bradesco anuncia nova linha de crédito.');
    });

    it('RN-43: deve retornar null quando o corpo estiver indisponível ou bloqueado por paywall', () => {
        // Arrange
        const paywallHtml = `
            <div id="mc-article-body">
                <article>
                    <div class="paywall-wall">Assine para continuar lendo</div>
                </article>
            </div>
        `;

        // Act
        const result = extractArticleBody(paywallHtml, ['#mc-article-body > article > div.no-paywall']);

        // Assert
        assert.equal(result, null);
    });

    it('deve ignorar elementos vazios ou apenas com espaços e retornar null se nenhum tiver texto', () => {
        // Arrange
        const mixedHtml = `
            <article>
                <p>   </p>
                <p>\n\t</p>
                <p>Santander amplia oferta de crédito rural.</p>
                <p></p>
            </article>
        `;
        const onlyEmptyHtml = `
            <article>
                <p>   </p>
                <p>\n\t</p>
            </article>
        `;

        // Act
        const mixedResult = extractArticleBody(mixedHtml, ['article p']);
        const emptyResult = extractArticleBody(onlyEmptyHtml, ['article p']);

        // Assert
        assert.equal(mixedResult, 'Santander amplia oferta de crédito rural.');
        assert.equal(emptyResult, null);
    });

    it('deve retornar null quando o HTML ou a lista de seletores estiver vazia', () => {
        // Arrange
        const html = '<article><p>Texto qualquer</p></article>';

        // Act
        const fromEmptyHtml = extractArticleBody('', ['article p']);
        const fromEmptySelectors = extractArticleBody(html, []);

        // Assert
        assert.equal(fromEmptyHtml, null);
        assert.equal(fromEmptySelectors, null);
    });
});
