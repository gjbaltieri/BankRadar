import { describe, it, mock, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import { db } from '../connection/db';
import { saveMention } from './saveMention';

describe('saveMention', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('deve inserir menção com parâmetros seguros e retornar o registro criado', async () => {
        // Arrange
        const expectedRow = {
            id: 10,
            article_id: 1,
            bank: 'Itaú',
            level: 'destaque' as const,
            body_occurrences: 3,
        };

        const queryMock = mock.method(db, 'query', async () => ({
            rows: [expectedRow],
        }));

        // Act
        const result = await saveMention(
            expectedRow.article_id,
            expectedRow.bank,
            expectedRow.level,
            expectedRow.body_occurrences
        );

        // Assert
        assert.equal(queryMock.mock.callCount(), 1);
        const [sql, params] = queryMock.mock.calls[0]?.arguments as unknown as [string, unknown[]];
        assert.match(sql, /\$1.*\$2.*\$3.*\$4/s);
        assert.deepEqual(params, [
            expectedRow.article_id,
            expectedRow.bank,
            expectedRow.level,
            expectedRow.body_occurrences,
        ]);
        assert.deepEqual(result, expectedRow);
    });

    it('deve direcionar o INSERT para o schema bankradar.mentions definido no schema.sql', async () => {
        // Arrange
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        await saveMention(1, 'Nubank', 'citacao', 2);

        // Assert
        const [sql] = queryMock.mock.calls[0]?.arguments as unknown as [string];
        assert.match(sql, /INSERT\s+INTO\s+bankradar\.mentions\b/i);
    });

    it('RN-15 / RN-44: deve ignorar duplicidade de (article_id, bank) com ON CONFLICT e retornar null', async () => {
        // Arrange
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));

        // Act
        const result = await saveMention(1, 'Bradesco', 'destaque', 0);

        // Assert
        const [sql] = queryMock.mock.calls[0]?.arguments as unknown as [string];
        assert.match(sql, /ON\s+CONFLICT\s*\(\s*article_id\s*,\s*bank\s*\)\s+DO\s+NOTHING/i);
        assert.equal(result, null);
    });

    it('deve propagar erro quando o banco de dados falhar', async () => {
        // Arrange
        mock.method(db, 'query', async () => {
            throw new Error('connection refused');
        });

        // Act & Assert
        await assert.rejects(
            () => saveMention(1, 'Santander', 'citacao', 1),
            { message: 'connection refused' }
        );
    });
});
