
import 'dotenv/config'
import { runCrawler } from './runCrawler';
import { db } from './database/connection/db';

async function main() {
    try {
        await runCrawler()
    } catch (error) {
        console.error("Erro ao coletar as matérias:", error)
    } finally {
        await db.end()
    }
}

await main()
