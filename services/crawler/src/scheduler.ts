import cron from 'node-cron';
import { runCrawler } from './runCrawler';

// separado do start-scheduler para poder testar sem disparar o cron no import
export function startScheduler(
    collectCron = process.env.COLLECT_CRON ?? '0 11,15,19 * * *'
) {
    if (!cron.validate(collectCron)) {
        throw new Error(`Expressão cron inválida: "${collectCron}"`);
    }

    return cron.schedule(
        collectCron,
        async () => {
            await runCrawler();
        },
        {
            timezone: 'America/Sao_Paulo',
            noOverlap: true, // não inicia outra coleta se a anterior ainda estiver rodando
        }
    );
}