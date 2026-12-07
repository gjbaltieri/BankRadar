import { describe, it, mock, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import { db } from '../connection/db';
import { createArticle, markArticleProcessed, incrementReadAttempts, findPendingArticles } from './bankRepository';

describe('bankRepository - createArticle', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('deve inserir artigo com parâmetros seguros e retornar o registro criado', async () => {
        // Arrange
        const collectedAt = new Date('2026-11-28T17:00:00.000Z');
        const expectedRow = {
            id: 1,
            title: 'Itaú amplia linha de crédito',
            url: 'https://www.infomoney.com.br/mercados/itau',
            source: 'https://www.infomoney.com.br/mercados/',
            collected_at: collectedAt,
        };

        const queryMock = mock.method(db, 'query', async () => ({
            rows: [expectedRow],
        }));

        // Act
        const result = await createArticle(
            expectedRow.title,
            expectedRow.url,
            expectedRow.source,
            collectedAt
        );

        // Assert
        assert.equal(queryMock.mock.callCount(), 1);
        const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
        assert.match(sql, /\$1.*\$2.*\$3.*\$4/s);
        assert.deepEqual(params, [
            expectedRow.title,
            expectedRow.url,
            expectedRow.source,
            collectedAt,
        ]);
        assert.deepEqual(result, expectedRow);
    });

    it('deve direcionar o INSERT para o schema bankradar.articles definido no schema.sql', async () => {
        // Arrange
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        await createArticle(
            'Bacen mantém Selic',
            'https://exemplo.com/bacen',
            'https://exemplo.com/',
            new Date('2026-11-28T17:00:00.000Z')
        );

        // Assert
        const [sql] = queryMock.mock.calls[0]?.arguments as unknown as [string];
        assert.match(sql, /INSERT\s+INTO\s+bankradar\.articles\b/i);
    });

    it('deve ignorar duplicidade de URL com ON CONFLICT para não quebrar reexecuções do crawler', async () => {
        // Arrange
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        const result = await createArticle(
            'Artigo já existente',
            'https://exemplo.com/duplicado',
            'https://exemplo.com/',
            new Date('2026-11-28T17:00:00.000Z')
        );

        // Assert
        const [sql] = queryMock.mock.calls[0]?.arguments as unknown as [string];
        assert.match(sql, /ON\s+CONFLICT\s*\(\s*url\s*\)\s+DO\s+NOTHING/i);
        assert.equal(result, null);
    });

    it('deve propagar erro quando o banco de dados falhar', async () => {
        // Arrange
        mock.method(db, 'query', async () => {
            throw new Error('connection refused');
        });

        // Act & Assert
        await assert.rejects(
            () =>
                createArticle(
                    'Nubank divulga resultado',
                    'https://exemplo.com/nubank',
                    'https://exemplo.com/',
                    new Date('2026-11-28T17:00:00.000Z')
                ),
            { message: 'connection refused' }
        );
    });
});

describe('bankRepository - markArticleProcessed', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('RN-21 / RN-43: deve atualizar body_unavailable, body_read_at, published_at e estimated_date=false quando publishedAt for informado', async () => {
        // Arrange
        const publishedAt = new Date('2026-12-02T15:00:00.000Z');
        const expectedRow = {
            id: 1,
            body_unavailable: true,
            body_read_at: new Date('2026-12-02T20:00:00.000Z'),
            published_at: publishedAt,
            estimated_date: false,
        };
        const queryMock = mock.method(db, 'query', async () => ({
            rows: [expectedRow],
        }));

        // Act
        const result = await markArticleProcessed(1, true, publishedAt);

        // Assert
        assert.equal(queryMock.mock.callCount(), 1);
        const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
        assert.match(sql, /UPDATE\s+bankradar\.articles\b/i);
        assert.match(sql, /body_unavailable\s*=\s*\$1/i);
        assert.match(sql, /body_read_at\s*=\s*CURRENT_TIMESTAMP/i);
        assert.match(sql, /published_at\s*=\s*\$3/i);
        assert.match(sql, /estimated_date\s*=\s*\$4/i);
        assert.match(sql, /WHERE\s+id\s*=\s*\$2/i);
        assert.deepEqual(params, [true, 1, publishedAt, false]);
        assert.deepEqual(result, expectedRow);
    });

    it('RN-21: deve marcar estimated_date=true quando publishedAt for null', async () => {
        // Arrange
        const expectedRow = {
            id: 2,
            body_unavailable: false,
            body_read_at: new Date('2026-12-02T20:05:00.000Z'),
            published_at: null,
            estimated_date: true,
        };
        const queryMock = mock.method(db, 'query', async () => ({
            rows: [expectedRow],
        }));

        // Act
        const result = await markArticleProcessed(2, false, null);

        // Assert
        const [, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
        assert.deepEqual(params, [false, 2, null, true]);
        assert.deepEqual(result, expectedRow);
    });

    it('deve retornar null quando o artigo não existir', async () => {
        // Arrange
        mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        const result = await markArticleProcessed(999, true, null);

        // Assert
        assert.equal(result, null);
    });

    it('deve propagar erro quando o banco de dados falhar', async () => {
        // Arrange
        mock.method(db, 'query', async () => {
            throw new Error('connection refused');
        });

        // Act & Assert
        await assert.rejects(
            () => markArticleProcessed(1, false, null),
            { message: 'connection refused' }
        );
    });
});

describe('bankRepository - incrementReadAttempts', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('RN-46: deve incrementar read_attempts em 1 com parâmetro seguro e retornar o registro atualizado', async () => {
        // Arrange
        const expectedRow = {
            id: 1,
            read_attempts: 2,
        };
        const queryMock = mock.method(db, 'query', async () => ({
            rows: [expectedRow],
        }));

        // Act
        const result = await incrementReadAttempts(1);

        // Assert
        assert.equal(queryMock.mock.callCount(), 1);
        const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
        assert.match(sql, /UPDATE\s+bankradar\.articles\b/i);
        assert.match(sql, /read_attempts\s*=\s*read_attempts\s*\+\s*1/i);
        assert.match(sql, /WHERE\s+id\s*=\s*\$1/i);
        assert.deepEqual(params, [1]);
        assert.deepEqual(result, expectedRow);
    });

    it('deve retornar null quando o artigo não existir', async () => {
        // Arrange
        mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        const result = await incrementReadAttempts(999);

        // Assert
        assert.equal(result, null);
    });

    it('deve propagar erro quando o banco de dados falhar', async () => {
        // Arrange
        mock.method(db, 'query', async () => {
            throw new Error('connection refused');
        });

        // Act & Assert
        await assert.rejects(
            () => incrementReadAttempts(1),
            { message: 'connection refused' }
        );
    });
});

describe('bankRepository - findPendingArticles', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('RN-46: deve buscar artigos pendentes com WHERE body_read_at IS NULL AND read_attempts < $1 usando limite padrão 3', async () => {
        // Arrange
        const previousMaxAttempts = process.env.MAX_READ_ATTEMPTS;
        delete process.env.MAX_READ_ATTEMPTS;

        const expectedRows = [
            {
                id: 10,
                title: 'Itaú divulga resultado trimestral',
                url: 'https://www.infomoney.com.br/mercados/itau',
                source: 'InfoMoney',
            },
        ];
        const queryMock = mock.method(db, 'query', async () => ({
            rows: expectedRows,
        }));

        try {
            // Act
            const result = await findPendingArticles();

            // Assert
            assert.equal(queryMock.mock.callCount(), 1);
            const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
            assert.match(sql, /SELECT\s+id,\s*title,\s*url,\s*source\s+FROM\s+bankradar\.articles\b/i);
            assert.match(sql, /WHERE\s+body_read_at\s+IS\s+NULL\s+AND\s+read_attempts\s*<\s*\$1/i);
            assert.match(sql, /ORDER\s+BY\s+collected_at\s+ASC/i);
            assert.deepEqual(params, [3]);
            assert.deepEqual(result, expectedRows);
        } finally {
            if (previousMaxAttempts !== undefined) {
                process.env.MAX_READ_ATTEMPTS = previousMaxAttempts;
            }
        }
    });

    it('RN-46: deve repassar maxAttempts informado no parâmetro $1', async () => {
        // Arrange
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        const result = await findPendingArticles(5);

        // Assert
        const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
        assert.match(sql, /WHERE\s+body_read_at\s+IS\s+NULL\s+AND\s+read_attempts\s*<\s*\$1/i);
        assert.deepEqual(params, [5]);
        assert.deepEqual(result, []);
    });

    it('deve propagar erro quando o banco de dados falhar', async () => {
        // Arrange
        mock.method(db, 'query', async () => {
            throw new Error('connection refused');
        });

        // Act & Assert
        await assert.rejects(
            () => findPendingArticles(),
            { message: 'connection refused' }
        );
    });
});
