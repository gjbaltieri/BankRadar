import { describe, it, mock, afterEach } from 'node:test';
import assert from 'node:assert/strict';
import cron from 'node-cron';
import axios from 'axios';
import { db } from './database/connection/db';
import { startScheduler } from './scheduler';

describe('startScheduler', () => {
    afterEach(() => {
        mock.restoreAll();
    });

    it('RN-06: deve agendar com expressão padrão, fuso America/Sao_Paulo e noOverlap quando COLLECT_CRON não estiver definida', () => {
        // Arrange
        const previousCron = process.env.COLLECT_CRON;
        delete process.env.COLLECT_CRON;

        const fakeTask = { stop: () => {} } as unknown as ReturnType<typeof cron.schedule>;
        const scheduleMock = mock.method(cron, 'schedule', () => fakeTask);

        try {
            // Act
            const task = startScheduler();

            // Assert
            assert.equal(task, fakeTask);
            assert.equal(scheduleMock.mock.callCount(), 1);
            const [expression, callback, options] = scheduleMock.mock.calls[0]?.arguments as unknown as [
                string,
                () => Promise<void>,
                { timezone?: string; noOverlap?: boolean },
            ];
            assert.equal(expression, '0 11,15,19 * * *');
            assert.equal(typeof callback, 'function');
            assert.deepEqual(options, {
                timezone: 'America/Sao_Paulo',
                noOverlap: true,
            });
        } finally {
            if (previousCron !== undefined) {
                process.env.COLLECT_CRON = previousCron;
            }
        }
    });

    it('RN-06: deve usar a variável de ambiente COLLECT_CRON quando definida', () => {
        // Arrange
        const previousCron = process.env.COLLECT_CRON;
        process.env.COLLECT_CRON = '0 7 * * *';

        const fakeTask = { stop: () => {} } as unknown as ReturnType<typeof cron.schedule>;
        const scheduleMock = mock.method(cron, 'schedule', () => fakeTask);

        try {
            // Act
            startScheduler();

            // Assert
            assert.equal(scheduleMock.mock.callCount(), 1);
            const [expression] = scheduleMock.mock.calls[0]?.arguments as unknown as [string];
            assert.equal(expression, '0 7 * * *');
        } finally {
            if (previousCron !== undefined) {
                process.env.COLLECT_CRON = previousCron;
            } else {
                delete process.env.COLLECT_CRON;
            }
        }
    });

    it('RN-06: deve executar runCrawler quando a tarefa agendada disparar', async () => {
        // Arrange
        const previousDelay = process.env.REQUEST_DELAY_MS;
        process.env.REQUEST_DELAY_MS = '0';

        let scheduledCallback: (() => Promise<void>) | undefined;
        const fakeTask = { stop: () => {} } as unknown as ReturnType<typeof cron.schedule>;
        mock.method(cron, 'schedule', (_expr: string, cb: () => Promise<void>) => {
            scheduledCallback = cb;
            return fakeTask;
        });

        mock.method(console, 'log', () => {});
        const queryMock = mock.method(db, 'query', async () => ({ rows: [] }));
        const getMock = mock.method(axios, 'get', async () => ({ data: '' }));

        try {
            // Act
            startScheduler('30 8 * * *');
            assert.ok(scheduledCallback, 'Callback do cron deveria ter sido registrado');
            await scheduledCallback();

            // Assert
            assert.equal(queryMock.mock.callCount(), 1);
            const [sql] = queryMock.mock.calls[0]?.arguments as unknown as [string];
            assert.match(sql, /FROM\s+bankradar\.articles\b/i);
            assert.ok(getMock.mock.callCount() > 0);
        } finally {
            if (previousDelay !== undefined) {
                process.env.REQUEST_DELAY_MS = previousDelay;
            } else {
                delete process.env.REQUEST_DELAY_MS;
            }
        }
    });

    it('deve lançar erro e não agendar quando a expressão cron for inválida', () => {
        // Arrange
        const scheduleMock = mock.method(cron, 'schedule', () => {
            throw new Error('Não deveria agendar');
        });

        // Act & Assert
        assert.throws(
            () => startScheduler('expressao-invalida'),
            { message: 'Expressão cron inválida: "expressao-invalida"' }
        );
        assert.throws(
            () => startScheduler(''),
            { message: 'Expressão cron inválida: ""' }
        );
        assert.equal(scheduleMock.mock.callCount(), 0);
    });
});
