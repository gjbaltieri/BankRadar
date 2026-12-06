# 📊 BankRadar — Menções e Share of Voice no Setor Bancário

Pipeline que coleta notícias de sites de finanças, descobre **quais bancos são citados** e calcula **quantas menções cada banco teve** e **qual a sua participação no total (share of voice)** no período coletado *(séries diárias e variação semanal em desenvolvimento)*.

Dois serviços independentes comunicando-se exclusivamente via PostgreSQL:
- **Coletor (Node.js + TypeScript):** lê as páginas de notícias, faz a triagem pelo título, lê as matérias relevantes e grava apenas as menções encontradas (sem armazenar o texto da matéria).
- **Analisador (Python + pandas):** lê os dados do banco, calcula métricas (ranking, share of voice, matriz banco × fonte) e gera relatórios em CSV e PNG.

> 🚧 **Em desenvolvimento.** As regras de negócio detalhadas, glossário e casos de borda (`RN-01` a `RN-46`) estão documentados em [`docs/regras-de-negocio.md`](docs/regras-de-negocio.md).

---

## 🧭 Como funciona

```text
Páginas de seção (10 fontes financeiras configuradas)
        │  extrai links e títulos (seletores de cada site)
        ▼
Triagem pelo título ── não é do setor ──▶ descartado
        │  é do setor
        ▼
Salva a URL (se ainda não existir) ── já existe ──▶ não baixa de novo
        │  URL nova
        ▼
Baixa a matéria → detecta os bancos citados (título + corpo)
        │  grava só o resultado, nunca o texto da matéria
        ▼
   [ PostgreSQL ]  ◀── lê ──  [ Analisador — Python ]
                               ranking, share of voice, gráficos
```

**Exemplo:** o título *"Bancos sofrem instabilidade no Pix, entenda"* não cita nenhum banco, mas passa na triagem por falar do setor. A matéria é lida, e os bancos citados nela (por exemplo, Itaú e Nubank) viram **citações**; bancos no título viram **destaques**.

---

## 🚀 Como rodar localmente (Coletor)

### Pré-requisitos
- **Node.js** (v20+)
- **PostgreSQL** em execução

### 1. Instalar dependências
```bash
cd services/crawler
npm install
```

### 2. Configurar variáveis de ambiente
Crie um arquivo `services/crawler/.env`:

```env
DATABASE_URL=postgresql://usuario:senha@localhost:5432/bankradar
REQUEST_DELAY_MS=2000
COLLECT_CRON="0 11,15,19 * * *"
MAX_READ_ATTEMPTS=3
```

| Variável | Padrão | Status | Descrição |
|---|---|---|---|
| `DATABASE_URL` | — | Ativa | Conexão com o PostgreSQL |
| `REQUEST_DELAY_MS` | `2000` | Ativa | Intervalo entre requisições ao mesmo site (ms) |
| `COLLECT_CRON` | `0 11,15,19 * * *` | Ativa | Horários das três coletas diárias (`America/Sao_Paulo`) |
| `MAX_AGE_DAYS` | `30` | Planejada | Idade máxima dos artigos, quando a data é conhecida |
| `MAX_READ_ATTEMPTS` | `3` | Ativa | Limite de tentativas de leitura de uma matéria |

### 3. Criar o banco e as tabelas no PostgreSQL
Crie o banco `bankradar` (caso ainda não exista) e aplique [`services/crawler/src/schema.sql`](services/crawler/src/schema.sql) (cria o schema `bankradar` e as tabelas `articles` e `mentions`):

```bash
psql -U usuario -h localhost -c "CREATE DATABASE bankradar;"
psql "postgresql://usuario:senha@localhost:5432/bankradar" -f src/schema.sql
```

### 4. Executar o coletor e os testes
```bash
# Rodar uma coleta única
npm run crawler

# Iniciar o agendador diário (cron às 11h, 15h e 19h em America/Sao_Paulo)
npm run scheduler

# Rodar os testes com saída detalhada (tsx --test)
npm test

# Resumo compacto e colorido por suíte
npm run test:short

# Checar tipagem TypeScript
npx tsc --noEmit
```

---

## 📊 Como rodar localmente (Analisador — Python)

### Pré-requisitos
- **Python** (3.12+)
- Banco PostgreSQL populado pelo coletor

### 1. Criar ambiente virtual e instalar dependências
**Windows (PowerShell):**
```powershell
cd services/analyzer
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
cd services/analyzer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurar variáveis de ambiente
Crie um arquivo `services/analyzer/.env` com a conexão ao PostgreSQL:

```env
DATABASE_URL=postgresql://usuario:senha@localhost:5432/bankradar
```

### 3. Gerar relatórios e rodar testes
```powershell
# Imprime o relatório no terminal e gera ranking.csv, highlight.csv,
# source_matrix.csv e share_of_voice.png (quando houver >= 1 menção) em services/analyzer/output/
python main.py

# Rodar a suíte de testes do analisador
pytest -v
```

---

## 📂 Estrutura do projeto

```text
BankRadar/
├── README.md
├── docs/
│   └── regras-de-negocio.md                 # Especificação completa (RN-01 a RN-46), glossário e casos de borda
└── services/
    ├── crawler/
    │   ├── package.json
    │   ├── tsconfig.json
    │   ├── scripts/
    │   │   └── compact-reporter.mjs           # Reporter colorido dos testes
    │   └── src/                               # Código-fonte e suítes *.test.ts
    │       ├── index.ts                       # Ponto de entrada para execução única
    │       ├── runCrawler.ts                  # Orquestração de retentativas, coleta e persistência
    │       ├── scheduler.ts                   # Configuração do agendamento cron (RN-06)
    │       ├── start-scheduler.ts             # Ponto de entrada do modo contínuo com shutdown limpo
    │       ├── collect-articles.ts            # Coleta de páginas de seção
    │       ├── fetch-article-body.ts          # Download da matéria com delay e User-Agent
    │       ├── processArticles.ts             # Pipeline de leitura, detecção e persistência
    │       ├── schema.sql                     # Schema PostgreSQL (bankradar.articles e mentions)
    │       ├── config/
    │       │   ├── banks.ts                   # Bancos canônicos e termos de busca
    │       │   └── sites.ts                   # Fontes, seções e seletores HTML
    │       ├── database/
    │       │   ├── connection/db.ts           # Pool de conexão pg
    │       │   └── repository/
    │       │       ├── bankRepository.ts      # CRUD de artigos, pendentes e tentativas
    │       │       └── saveMention.ts         # Persistência de menções
    │       ├── detectors/
    │       │   ├── bank-detector.ts           # Detecção de bancos e contagem de ocorrências
    │       │   └── analyze-article-mentions.ts # Classificação destaque vs. citação
    │       ├── filters/
    │       │   └── bank-filters.ts            # Triagem pelo título (palavras do setor)
    │       ├── parsers/
    │       │   ├── data-parser.ts             # Extração de links e URL canônica
    │       │   └── extract-article-body.ts    # Extração do corpo por seletores do site
    │       ├── utils/
    │       │   └── normalize-text.ts          # Normalização (minúsculas, sem acentos, pontuação)
    │       └── interface/                     # Contratos TypeScript (Article.ts, Banks.ts, Site.ts)
    └── analyzer/
        ├── requirements.txt                   # Dependências Python
        ├── database.py                        # Consulta às tabelas de coleta no PostgreSQL (RN-29)
        ├── metrics.py                         # Ranking, Share of Voice, matriz de fontes e resumo
        ├── reports.py                         # Exportação de CSVs e gráfico PNG de Share of Voice
        ├── main.py                            # Execução do relatório e geração de saídas
        ├── test_metrics.py                    # Testes unitários das métricas (pytest)
        └── test_reports.py                    # Testes de exportação de relatórios e gráfico (pytest)
```

---

## 🗄️ Modelo de dados

Definido em [`services/crawler/src/schema.sql`](services/crawler/src/schema.sql):

| Tabela | Colunas principais | Status |
|---|---|---|
| `bankradar.articles` | `id`, `title`, `url` (única), `source`, `collected_at`, `published_at`, `estimated_date`, `body_unavailable`, `read_attempts`, `body_read_at` | Implementada |
| `bankradar.mentions` | `id`, `article_id` (FK), `bank`, `level` (`destaque` \| `citacao`), `body_occurrences` — única por `(article_id, bank)` | Implementada |
| `bankradar.coletas` | `id`, `fonte`, `iniciada_em`, `status`, `artigos_vistos`, `artigos_novos`, `erro` | Planejada |

---

## ✅ Status

**Já implementado e testado (coletor — 78 testes em 16 suítes):**
- [x] Coleta de várias fontes e seções, com seletores próprios por site (`RN-03`, `RN-05`)
- [x] `User-Agent` identificado e intervalo mínimo entre requisições ao mesmo site (`RN-08`)
- [x] Falha em uma fonte ou requisição não interrompe as demais (`RN-09`)
- [x] Descarte de URLs inválidas e de links não HTTP
- [x] Normalização de URL canônica sem `utm_*` e `#fragmento`, com deduplicação na coleta e no banco (`RN-19`, `RN-40`, `RN-41`)
- [x] Triagem pelo título com acentos, palavra inteira e variações de forma (`RN-37`, `RN-38`, `RN-39`)
- [x] Extração do corpo por seletores do site e detecção de paywall (`body_unavailable`) (`RN-42`, `RN-43`)
- [x] Detecção de bancos (acentos, palavra inteira, filtro de termos ambíguos), destaque vs. citação e contagem de ocorrências sem salvar texto (`RN-01`, `RN-02`, `RN-10`, `RN-13` a `RN-18`, `RN-44`, `RN-45`)
- [x] Persistência no PostgreSQL (`bankradar.articles` e `bankradar.mentions`)
- [x] Reprocessamento de artigos pendentes até 3 tentativas na coleta seguinte (`RN-46`)
- [x] Três coletas diárias agendadas às 11h, 15h e 19h em `America/Sao_Paulo` (`RN-06`)

**Já implementado e testado (analisador — 38 testes em `pytest`):**
- [x] Consulta sem escrita nas tabelas de coleta no PostgreSQL (`RN-29`, `RN-30`)
- [x] Ranking de menções e Share of Voice (geral e só destaques), com empates `1º, 1º, 3º` (`RN-23`, `RN-24`)
- [x] Matriz de menções por banco × fonte (`RN-28`)
- [x] Resumo com período, fontes e artigos com menções, sinalizando `< 14` dias (`insufficient_data` no terminal e aviso `"Dados insuficientes"` no PNG) (`RN-33`, `RN-34`)
- [x] Exportação reprodutível em CSV (`RN-31`) e geração de gráfico PNG de Share of Voice coberta por testes

**Planejado / pendente:**
- [ ] Série diária, variação semanal e detecção de picos (`RN-22`, `RN-25` a `RN-27`)
- [ ] Pausar fonte em caso de bloqueio (`403`, `429` ou captcha) (`RN-12`)
- [ ] Extração de data de publicação e filtro de artigos > 30 dias (`RN-11`, `RN-21`)
- [ ] Verificação de `robots.txt` e termos registrada (`RN-07`)
- [ ] Tabela `coletas` para log de execuções por fonte
- [ ] Validação da detecção em 30 artigos reais (`RN-32`)
- [ ] Docker e `docker-compose`

> A especificação completa e as limitações conhecidas estão em [`docs/regras-de-negocio.md`](docs/regras-de-negocio.md). Marque cada item apenas quando estiver implementado **e** coberto por teste.

---

## ⚠️ Limitações conhecidas

- **Contagem não é sentimento:** menção positiva e negativa valem o mesmo.
- O resultado depende das fontes escolhidas, e poucas fontes podem enviesar o ranking.
- Como a coleta parte de páginas de seção, a data de publicação costuma ser estimada pela data da primeira coleta (`estimated_date = true`).
- Seletores de HTML quebram quando o site muda o layout, exigindo manutenção em [`services/crawler/src/config/sites.ts`](services/crawler/src/config/sites.ts).
- A lista canônica dos 14 bancos é mantida em [`services/crawler/src/config/banks.ts`](services/crawler/src/config/banks.ts) e espelhada em `ALL_BANKS` ([`services/analyzer/metrics.py`](services/analyzer/metrics.py)); alterar bancos exige atualizar ambos os arquivos.
- Matérias com paywall só têm o título analisado (`body_unavailable = true`).
- Notícias de agência replicadas por vários veículos podem inflar a contagem (`RN-20`).
- Não cobre redes sociais, vídeo nem podcast.

---

## 🛠️ Tecnologias

- **Coletor:** Node.js, TypeScript, `axios`, `cheerio`, `pg`, `node-cron`, `dotenv`, `tsx` e `node:test`
- **Banco de dados:** PostgreSQL
- **Analisador:** Python, `pandas`, `matplotlib`, `psycopg`, `python-dotenv` e `pytest`
- **Infra (planejada):** Docker e `docker-compose`

---

## 👤 Autor

Desenvolvido por **Gustavo Baltieri**
