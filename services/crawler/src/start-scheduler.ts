import 'dotenv/config';
import { startScheduler } from './scheduler';
import { db } from './database/connection/db';

const task = startScheduler();
console.log(`Agendador iniciado (${process.env.COLLECT_CRON ?? '0 11,15,19 * * *'})`);

// para o cron e fecha a conexão com a DB antes de encerrar o processo
async function shutdown() {
    task.stop();
    await db.end();
    process.exit(0);
}

// captura Ctrl+C (SIGINT) e parada do container/servidor (SIGTERM)
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);