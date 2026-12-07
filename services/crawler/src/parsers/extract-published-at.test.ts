import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { extractPublishedAt } from './extract-published-at';

describe('extractPublishedAt', () => {
    it('RN-21: deve extrair a data de meta[property="article:published_time"]', () => {
        // Arrange
        const html = `
            <html>
                <head>
                    <meta property="article:published_time" content="2026-12-01T14:30:00-03:00" />
                </head>
            </html>
        `;

        // Act
        const result = extractPublishedAt(html);

        // Assert
        assert.ok(result instanceof Date);
        assert.equal(result.toISOString(), '2026-12-01T17:30:00.000Z');
    });

    it('RN-21: deve extrair datePublished de script[type="application/ld+json"] como objeto, array ou @graph', () => {
        // Arrange
        const objectHtml = `
            <script type="application/ld+json">
                {"@type": "NewsArticle", "datePublished": "2026-12-02T10:00:00Z"}
            </script>
        `;
        const arrayHtml = `
            <script type="application/ld+json">
                [{"@type": "BreadcrumbList"}, {"@type": "NewsArticle", "datePublished": "2026-12-03T11:15:00Z"}]
            </script>
        `;
        const graphHtml = `
            <script type="application/ld+json">
                {
                    "@context": "https://schema.org",
                    "@graph": [
                        {"@type": "WebSite", "name": "Portal"},
                        {"@type": "NewsArticle", "datePublished": "2026-12-04T08:45:00-03:00"}
                    ]
                }
            </script>
        `;

        // Act
        const fromObject = extractPublishedAt(objectHtml);
        const fromArray = extractPublishedAt(arrayHtml);
        const fromGraph = extractPublishedAt(graphHtml);

        // Assert
        assert.equal(fromObject?.toISOString(), '2026-12-02T10:00:00.000Z');
        assert.equal(fromArray?.toISOString(), '2026-12-03T11:15:00.000Z');
        assert.equal(fromGraph?.toISOString(), '2026-12-04T11:45:00.000Z');
    });

    it('RN-21: deve extrair a data de time[datetime] quando meta e JSON-LD não estiverem presentes', () => {
        // Arrange
        const html = `
            <article>
                <time datetime="2026-12-05T09:20:00Z">05/12/2026</time>
            </article>
        `;

        // Act
        const result = extractPublishedAt(html);

        // Assert
        assert.ok(result instanceof Date);
        assert.equal(result.toISOString(), '2026-12-05T09:20:00.000Z');
    });

    it('RN-21: deve respeitar a ordem de prioridade das tags e fazer fallback quando a primeira for inválida', () => {
        // Arrange
        const priorityHtml = `
            <head>
                <meta property="article:published_time" content="2026-12-01T10:00:00Z" />
                <script type="application/ld+json">{"datePublished": "2026-12-02T10:00:00Z"}</script>
            </head>
            <body><time datetime="2026-12-03T10:00:00Z"></time></body>
        `;
        const fallbackHtml = `
            <head>
                <meta property="article:published_time" content="data-invalida" />
                <script type="application/ld+json">{json-quebrado</script>
                <script type="application/ld+json">{"@type": "Organization"}</script>
                <script type="application/ld+json">{"datePublished": "invalida"}</script>
                <script type="application/ld+json">{"datePublished": "2026-12-06T12:00:00Z"}</script>
            </head>
            <body><time datetime="2026-12-07T12:00:00Z"></time></body>
        `;

        // Act
        const fromPriority = extractPublishedAt(priorityHtml);
        const fromFallback = extractPublishedAt(fallbackHtml);

        // Assert
        assert.equal(fromPriority?.toISOString(), '2026-12-01T10:00:00.000Z');
        assert.equal(fromFallback?.toISOString(), '2026-12-06T12:00:00.000Z');
    });

    it('RN-21: deve retornar null quando não houver data válida, HTML vazio ou lista de tags vazia', () => {
        // Arrange
        const invalidHtml = `
            <html>
                <head>
                    <meta property="article:published_time" content="" />
                    <script type="application/ld+json"></script>
                    <script type="application/ld+json">{"datePublished": "nao-e-data"}</script>
                </head>
                <body><time datetime="invalida">Hoje</time></body>
            </html>
        `;

        // Act
        const fromInvalid = extractPublishedAt(invalidHtml);
        const fromEmptyHtml = extractPublishedAt('');
        const fromEmptyTags = extractPublishedAt(
            '<meta property="article:published_time" content="2026-12-01T10:00:00Z" />',
            []
        );

        // Assert
        assert.equal(fromInvalid, null);
        assert.equal(fromEmptyHtml, null);
        assert.equal(fromEmptyTags, null);
    });

    it('deve aceitar lista customizada de tags', () => {
        // Arrange
        const html = '<meta name="pubdate" content="2026-12-07T15:00:00Z" />';

        // Act
        const result = extractPublishedAt(html, ['meta[name="pubdate"]']);

        // Assert
        assert.equal(result?.toISOString(), '2026-12-07T15:00:00.000Z');
    });
});
