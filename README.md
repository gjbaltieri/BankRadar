# 📊 BankRadar — Menções e Share of Voice no Setor Bancário

Pipeline que coleta notícias de **10 portais de finanças**, descobre **quais bancos são citados** e calcula — no acumulado, **por dia e por semana** — **quantas menções cada banco teve**, **sua participação no total (share of voice)**, **variação semanal** e **picos diários de cobertura**.

Dois serviços independentes comunicando-se exclusivamente via PostgreSQL (com suporte a execução via **Docker Compose** e coleta manual via **GitHub Actions**):
- **Coletor (Node.js + TypeScript):** lê as páginas de seção das 10 fontes, faz a triagem pelo título, lê as matérias relevantes, extrai a data de publicação (ignorando artigos com mais de 30 dias) e grava apenas as menções encontradas — sem armazenar o texto da matéria.
- **Analisador e Dashboard (Python + pandas + Streamlit + Plotly):** lê os dados do banco, calcula métricas (ranking geral e de destaques, share of voice, matriz banco × fonte, série diária, variação semanal e detecção de picos), exporta relatórios em CSV/PNG e disponibiliza um **dashboard interativo** com tema claro/escuro e feed editorial.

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
Baixa a matéria → extrai data de publicação + detecta bancos (título + corpo)
        │  ignora > 30 dias e grava só o resultado, nunca o texto da matéria
        ▼
   [ PostgreSQL ]  ◀── lê ──  [ Analisador & Dashboard — Python ]
                               ranking, share of voice, variação semanal,
                               picos, CSVs/PNG e painel Streamlit + Plotly
```

**Exemplo:** o título *"Bancos sofrem instabilidade no Pix, entenda"* não cita nenhum banco, mas passa na triagem por falar do setor. A matéria é lida, e os bancos citados nela (por exemplo, Itaú e Nubank) viram **citações**; bancos no título viram **destaques**.

### 📰 Fontes monitoradas (`RN-03`)

Configuradas em [`services/crawler/src/config/sites.ts`](services/crawler/src/config/sites.ts) (**10 fontes ativas** e 25 páginas de seção):

| Fonte | Seções monitoradas |
|---|---|
| **InfoMoney** | `mercados`, `economia`, `ultimas-noticias` |
| **Valor Econômico** | `financas`, `empresas`, `ultimas-noticias` |
| **Money Times** | `ultimas-noticias`, `empresas` |
| **Suno Notícias** | `noticias`, `noticias/todos`, `noticias/economia` |
| **Exame** | `economia`, `invest/mercados/ultimas-noticias` |
| **Finsiders Brasil** | página principal (`/`) |
| **Seu Dinheiro** | página principal (`/`), `empresas` |
| **InvestNews** | `ultimas`, `financas`, `negocios`, `economia` |
| **Bloomberg Línea** | página principal (`/`), `tags/mercados`, `negocios` |
| **CNN Brasil** | `economia`, `money` |

---

## 🐳 Como rodar com Docker

A orquestração em [`docker-compose.yml`](docker-compose.yml) usa **profiles** para separar o coletor contínuo do banco local opcional e do analisador sob demanda:

- **Sem profile (`crawler`):** sobe o coletor em modo agendado (`npm run scheduler`, fuso `America/Sao_Paulo`), conectando-se por padrão a um **PostgreSQL externo** (ex.: **Neon**) definido em `DATABASE_URL`.
- **Profile `local-db` (`db`):** sobe opcionalmente um container `postgres:16-alpine` local e aplica [`services/crawler/src/schema.sql`](services/crawler/src/schema.sql) automaticamente na primeira inicialização do volume.
- **Profile `report` (`analyzer`):** constrói e executa o analisador sob demanda, gravando os CSVs e o gráfico PNG diretamente em `services/analyzer/output/` no host.

### 1. Configurar o `.env` na raiz
Copie o [`.env.example`](.env.example) da raiz para `.env` e defina a conexão com o banco:

```bash
cp .env.example .env
```

- **Usando banco externo (ex.: Neon):**
  ```env
  DATABASE_URL=postgresql://usuario:senha@ep-exemplo.us-east-2.aws.neon.tech/bankradar?sslmode=require
  ```
  *(Certifique-se de aplicar `services/crawler/src/schema.sql` no banco externo antes da primeira coleta.)*

- **Usando o PostgreSQL do Docker (`--profile local-db`):**
  ```env
  POSTGRES_USER=bankradar
  POSTGRES_PASSWORD=bankradar
  POSTGRES_DB=bankradar
  DATABASE_URL=postgresql://bankradar:bankradar@db:5432/bankradar
  ```

### 2. Build, execução e testes nos containers
```bash
# Build das imagens (incluindo o analyzer no profile report)
docker compose --profile report build

# Iniciar o coletor em background (com banco externo configurado no .env)
docker compose up -d crawler

# (Opcional) Iniciar banco PostgreSQL local + coletor
docker compose --profile local-db up -d db crawler

# Executar o analisador sob demanda (gera saídas em services/analyzer/output/)
docker compose run --rm analyzer

# Rodar os testes do coletor no container (87 testes)
docker compose run --rm crawler npm test

# Rodar os testes do analisador no container (48 testes — instala requirements-dev.txt em execução efêmera)
docker compose run --build --rm analyzer sh -c "pip install -q -r requirements-dev.txt && python -m pytest -v --tb=short"
```

> 💡 **Execução manual via GitHub Actions:** o repositório também inclui [`.github/workflows/crawler.yml`](.github/workflows/crawler.yml) (`workflow_dispatch`), permitindo disparar uma coleta avulsa na nuvem a partir da aba **Actions** (requer o secret `DATABASE_URL` configurado no repositório).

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
Copie [`services/crawler/.env.example`](services/crawler/.env.example) para `services/crawler/.env`:

```env
DATABASE_URL=postgresql://usuario:senha@localhost:5432/bankradar
REQUEST_DELAY_MS=2000
COLLECT_CRON="0 11,15,19 * * *"
MAX_AGE_DAYS=30
MAX_READ_ATTEMPTS=3
```

| Variável | Padrão | Status | Descrição |
|---|---|---|---|
| `DATABASE_URL` | — | Ativa | Conexão com o PostgreSQL |
| `REQUEST_DELAY_MS` | `2000` | Ativa | Intervalo entre requisições ao mesmo site (ms) |
| `COLLECT_CRON` | `0 11,15,19 * * *` | Ativa | Horários das três coletas diárias (`America/Sao_Paulo`) |
| `MAX_AGE_DAYS` | `30` | Ativa | Idade máxima (em dias) dos artigos quando `published_at` é conhecida (`RN-11`) |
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

## 📊 Como rodar localmente (Analisador e Dashboard — Python)

### Pré-requisitos
- **Python** (3.12+)
- Banco PostgreSQL populado pelo coletor

### 1. Criar ambiente virtual e instalar dependências
*(Use `requirements-dev.txt` para instalar as dependências de execução + `pytest`; ou `requirements.txt` apenas para execução.)*

**Windows (PowerShell):**
```powershell
cd services/analyzer
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

**Linux / macOS:**
```bash
cd services/analyzer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

### 2. Configurar variáveis de ambiente
Copie [`services/analyzer/.env.example`](services/analyzer/.env.example) para `services/analyzer/.env` com a conexão ao PostgreSQL:

```env
DATABASE_URL=postgresql://usuario:senha@localhost:5432/bankradar
```

### 3. Abrir o dashboard, gerar relatórios e rodar testes
```powershell
# Iniciar o dashboard interativo (Streamlit + Plotly, tema claro/escuro e feed editorial)
streamlit run dashboard.py

# Imprime o relatório no terminal e gera ranking.csv, highlight.csv,
# source_matrix.csv e share_of_voice.png (quando houver >= 1 menção) em services/analyzer/output/
python main.py

# Rodar a suíte de testes do analisador (48 testes)
pytest -v
```

---

## 📂 Estrutura do projeto

```text
BankRadar/
├── README.md
├── .env.example                               # Exemplo de variáveis de ambiente na raiz (Docker Compose)
├── docker-compose.yml                         # Orquestração Docker (crawler + profiles local-db e report)
├── .github/
│   └── workflows/
│       └── crawler.yml                        # Coleta avulsa sob demanda no GitHub Actions (workflow_dispatch)
├── design-system/
│   └── assets/logos/                          # Identidade visual e logos dos bancos monitorados
├── docs/
│   └── regras-de-negocio.md                   # Especificação completa (RN-01 a RN-46), glossário e casos de borda
└── services/
    ├── crawler/
    │   ├── Dockerfile                         # Imagem Node 22 Alpine (executa scheduler por padrão)
    │   ├── .dockerignore
    │   ├── .env.example                       # Exemplo de variáveis de ambiente do coletor
    │   ├── package.json
    │   ├── tsconfig.json
    │   ├── scripts/
    │   │   └── compact-reporter.mjs           # Reporter colorido dos testes
    │   └── src/                               # Código-fonte e suítes *.test.ts (87 testes em 17 suítes)
    │       ├── index.ts                       # Ponto de entrada para execução única
    │       ├── runCrawler.ts                  # Orquestração de retentativas, coleta e persistência
    │       ├── scheduler.ts                   # Configuração do agendamento cron (RN-06)
    │       ├── start-scheduler.ts             # Ponto de entrada do modo contínuo com shutdown limpo
    │       ├── collect-articles.ts            # Coleta de páginas de seção
    │       ├── fetch-article-body.ts          # Download da matéria com delay, corpo e data de publicação
    │       ├── processArticles.ts             # Pipeline de leitura, filtro > 30 dias, detecção e persistência
    │       ├── schema.sql                     # Schema PostgreSQL (bankradar.articles e mentions)
    │       ├── config/
    │       │   ├── banks.ts                   # 14 bancos canônicos e termos de busca
    │       │   └── sites.ts                   # 10 fontes ativas, seções e seletores HTML
    │       ├── database/
    │       │   ├── connection/db.ts           # Pool de conexão pg
    │       │   └── repository/
    │       │       ├── bankRepository.ts      # CRUD de artigos, datas, pendentes e tentativas
    │       │       └── saveMention.ts         # Persistência de menções
    │       ├── detectors/
    │       │   ├── bank-detector.ts           # Detecção de bancos e contagem de ocorrências
    │       │   └── analyze-article-mentions.ts # Classificação destaque vs. citação
    │       ├── filters/
    │       │   └── bank-filters.ts            # Triagem pelo título (palavras do setor)
    │       ├── parsers/
    │       │   ├── data-parser.ts             # Extração de links e URL canônica
    │       │   ├── extract-article-body.ts    # Extração do corpo por seletores do site
    │       │   └── extract-published-at.ts    # Extração de data de publicação (meta, JSON-LD e <time>)
    │       ├── utils/
    │       │   └── normalize-text.ts          # Normalização (minúsculas, sem acentos, pontuação)
    │       └── interface/                     # Contratos TypeScript (Article.ts, ArticleDetails.ts, Banks.ts, Site.ts)
    └── analyzer/
        ├── Dockerfile                         # Imagem Python 3.12 Slim (executa main.py por padrão)
        ├── .dockerignore
        ├── .env.example                       # Exemplo de variáveis de ambiente do analisador
        ├── requirements.txt                   # Dependências de execução (pandas, streamlit, plotly, matplotlib, psycopg)
        ├── requirements-dev.txt               # Dependências de desenvolvimento e testes (inclui pytest)
        ├── assets/                            # Fontes (Inter, IBM Plex Mono) e ícones Lucide locais do dashboard
        ├── dashboard.py                       # Dashboard interativo em Streamlit + Plotly (tema claro/escuro e feed)
        ├── database.py                        # Consulta às tabelas de coleta com COALESCE de datas (RN-21, RN-29)
        ├── metrics.py                         # Ranking, Share of Voice, matriz, variação semanal e picos
        ├── reports.py                         # Exportação de CSVs e gráfico PNG de Share of Voice
        ├── main.py                            # Execução do relatório CLI e geração de saídas estáticas
        ├── test_database.py                   # Testes de leitura do PostgreSQL (pytest)
        ├── test_main.py                       # Testes do fluxo completo do relatório (pytest)
        ├── test_metrics.py                    # Testes de métricas, variação semanal e picos (pytest)
        └── test_reports.py                    # Testes de exportação de CSVs e gráfico PNG (pytest)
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

**Total de testes automatizados no projeto: 135 testes** (`87` no coletor em Node.js + `48` no analisador em Python).

**Já implementado e testado (coletor — 87 testes em 17 suítes):**
- [x] Coleta de 10 fontes financeiras e 25 páginas de seção, com seletores próprios por site (`RN-03`, `RN-05`)
- [x] `User-Agent` identificado e intervalo mínimo entre requisições ao mesmo site (`RN-08`)
- [x] Falha em uma fonte ou requisição não interrompe as demais (`RN-09`)
- [x] Descarte de URLs inválidas e de links não HTTP
- [x] Normalização de URL canônica sem `utm_*` e `#fragmento`, com deduplicação na coleta e no banco (`RN-19`, `RN-40`, `RN-41`)
- [x] Triagem pelo título com acentos, palavra inteira e variações de forma (`RN-37`, `RN-38`, `RN-39`)
- [x] Extração do corpo por seletores do site e detecção de paywall (`body_unavailable`) (`RN-42`, `RN-43`)
- [x] Extração da data de publicação da matéria (`article:published_time`, JSON-LD e `<time>`), fallback com `estimated_date = true` e descarte de menções em artigos `> 30` dias (`RN-11`, `RN-21`)
- [x] Detecção de bancos (acentos, palavra inteira, filtro de termos ambíguos), destaque vs. citação e contagem de ocorrências sem salvar texto (`RN-01`, `RN-02`, `RN-10`, `RN-13` a `RN-18`, `RN-44`, `RN-45`)
- [x] Persistência no PostgreSQL (`bankradar.articles` e `bankradar.mentions`)
- [x] Reprocessamento de artigos pendentes até 3 tentativas na coleta seguinte (`RN-46`)
- [x] Três coletas diárias agendadas às 11h, 15h e 19h em `America/Sao_Paulo` (`RN-06`)

**Já implementado e testado (analisador — 48 testes em `pytest`):**
- [x] Consulta sem escrita nas tabelas de coleta no PostgreSQL, priorizando `published_at` com fallback para `collected_at` (`RN-21`, `RN-29`, `RN-30`)
- [x] Ranking de menções e Share of Voice (geral e só destaques), com empates `1º, 1º, 3º` (`RN-23`, `RN-24`)
- [x] Matriz de menções por banco × fonte (`RN-28`)
- [x] Série diária com preenchimento de dias sem menção (`0`), variação semanal (`seg–dom` em `America/Sao_Paulo`, semana parcial e `n/d` com `< 5` menções) e detecção de picos acima de `média + 2σ` após 14 dias (`RN-22`, `RN-25`, `RN-26`, `RN-27`)
- [x] Resumo com período, fontes e artigos com menções, sinalizando `< 14` dias (`insufficient_data` no terminal e aviso `"Dados insuficientes"` no PNG) (`RN-33`, `RN-34`)
- [x] Exportação reprodutível em CSV (`RN-31`) e geração de gráfico PNG de Share of Voice coberta por testes (`test_database.py`, `test_main.py`, `test_metrics.py`, `test_reports.py`)
- [x] Dashboard interativo em Streamlit + Plotly (`dashboard.py`) com tema claro/escuro, identidade visual dos bancos, feed editorial e indicação da origem da data (`published_at` vs. `collected_at`)

**Infraestrutura entregue:**
- [x] Containerização com `Dockerfile` por serviço e orquestração via `docker-compose.yml` (suporte a banco externo como Neon, profile `local-db` e profile `report`)
- [x] Workflow no GitHub Actions (`.github/workflows/crawler.yml`) para execução manual da coleta (`workflow_dispatch`)

**Planejado / pendente:**
- [ ] Pausar fonte em caso de bloqueio (`403`, `429` ou captcha) (`RN-12`)
- [ ] Verificação de `robots.txt` e termos registrada (`RN-07`)
- [ ] Tabela `coletas` para log de execuções por fonte
- [ ] Validação da detecção em 30 artigos reais (`RN-32`)

> A especificação completa e as limitações conhecidas estão em [`docs/regras-de-negocio.md`](docs/regras-de-negocio.md). Marque cada item apenas quando estiver implementado **e** coberto por teste.

---

## ⚠️ Limitações conhecidas

- **Contagem não é sentimento:** menção positiva e negativa valem o mesmo.
- O resultado depende das fontes escolhidas, e poucas fontes podem enviesar o ranking.
- Quando a página da matéria não informa metadados de data (`article:published_time`, JSON-LD `datePublished` ou `<time datetime>`), a data da menção usa como fallback a primeira coleta da URL (`estimated_date = true`, `RN-21`).
- Seletores de HTML quebram quando o site muda o layout, exigindo manutenção em [`services/crawler/src/config/sites.ts`](services/crawler/src/config/sites.ts).
- A lista canônica dos 14 bancos é mantida em [`services/crawler/src/config/banks.ts`](services/crawler/src/config/banks.ts) e espelhada em `ALL_BANKS` ([`services/analyzer/metrics.py`](services/analyzer/metrics.py)); alterar bancos exige atualizar ambos os arquivos.
- Matérias com paywall só têm o título analisado (`body_unavailable = true`).
- Notícias de agência replicadas por vários veículos podem inflar a contagem (`RN-20`).
- Não cobre redes sociais, vídeo nem podcast.

---

## 🛠️ Tecnologias

- **Coletor:** Node.js, TypeScript, `axios`, `cheerio`, `pg`, `node-cron`, `dotenv`, `tsx` e `node:test`
- **Banco de dados:** PostgreSQL
- **Analisador e Dashboard:** Python, `pandas`, `streamlit`, `plotly`, `matplotlib`, `psycopg`, `python-dotenv` e `pytest`
- **Infra:** Docker, `docker-compose` e GitHub Actions

---

## 👤 Autor

Desenvolvido por **Gustavo Baltieri**
