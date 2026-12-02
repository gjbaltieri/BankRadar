import { describe, it, mock, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import { db } from '../connection/db';
import { createArticle } from './bankRepository';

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
