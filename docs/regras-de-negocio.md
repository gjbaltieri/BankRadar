# 📜 Regras de Negócio — BankRadar

> Documento de especificação funcional do projeto. Cada regra tem um identificador (`RN-xx`) citado nos testes automatizados (ex.: `it('RN-14: deve ignorar maiúsculas e acentos e exigir palavra inteira')`). **Os identificadores não mudam entre versões:** regras novas recebem um número novo no fim da lista.
>
> Voltar para a [visão geral e instruções de execução](../README.md).

---

## 📖 Glossário

| Termo | Significado |
|---|---|
| **Banco** | Instituição monitorada, com nome canônico e lista de termos de busca |
| **Fonte** | Site de finanças, com uma ou mais páginas de seção |
| **Artigo** | Notícia encontrada em uma página de seção |
| **Triagem** | Filtro pelo título que decide se a matéria vale ser lida |
| **Corpo** | Texto da matéria, lido em memória e descartado |
| **Menção** | Aparição de um banco no título ou no corpo de um artigo |
| **Destaque** | Menção no **título** do artigo |
| **Citação** | Menção só no **corpo** do artigo |
| **Share of voice** | Participação do banco no total de menções de todos os bancos no período |
| **Pico** | Dia com número de menções muito acima do habitual |

---

## Escopo e configuração

- **RN-01** O universo de bancos é fechado e definido em configuração. O padrão são os 14 bancos do código: Banco do Brasil, Bradesco, Itaú, Santander, Caixa Econômica Federal, BTG Pactual, Nubank, Banco Inter, C6 Bank, Banco Safra, Banco Pan, Banco BMG, Sicredi e Sicoob. Cada banco tem um nome canônico e uma lista de termos.
- **RN-02** Termos ambíguos **sozinhos** não contam: "Inter", "Caixa", "BB" e "Nu". Só contam termos específicos, como "Banco Inter", "Caixa Econômica" e "Banco do Brasil".
- **RN-03** O projeto começa com 2 fontes (InfoMoney e Valor Econômico), cada uma com várias seções, e pode crescer até 10. As fontes ficam em configuração. Quando uma fonte oferece RSS, o feed é preferido a raspar o HTML.
- **RN-04** Redes sociais (como Instagram) estão fora do escopo, porque as plataformas não permitem coleta livre.
- **RN-05** Trocar bancos ou fontes exige apenas alterar a configuração, sem mudar a lógica.

---

## Coleta

- **RN-06** Executa três coletas por dia, às 11h, 15h e 19h, agendadas com cron no fuso `America/Sao_Paulo`.
- **RN-07** O coletor respeita o `robots.txt` e os termos de uso de cada fonte. Fonte que proíbe a coleta é desativada, e a verificação fica registrada no README.
- **RN-08** Há um intervalo mínimo entre requisições ao mesmo site (padrão: 2 segundos), tanto nas páginas de seção quanto nas matérias, e um User-Agent identificado, com contato.
- **RN-09** A falha em uma fonte, seção ou matéria é registrada e não interrompe as demais.
- **RN-10** Só são guardados: título, URL, fonte, datas e o **resultado da leitura** (bancos citados e quantas vezes). O texto da matéria é lido em memória e descartado.
- **RN-11** Quando a data de publicação é conhecida, artigos com mais de 30 dias são ignorados.
- **RN-12** O coletor não contorna paywall, bloqueio ou captcha. Se a fonte bloquear, ela é pausada.

---

## Triagem e leitura da matéria

- **RN-37** A triagem compara o **título** com uma lista de termos do setor (nomes de bancos, reguladores, crédito, juros, Pix e semelhantes). Só passam para a leitura os artigos cujo título tiver pelo menos um termo.
- **RN-38** A triagem usa a mesma normalização da detecção (RN-14): sem maiúsculas, sem acentos e com palavra inteira. As variações de forma (`banco`, `bancos`, `bancário`, `bancária`, `bancários`, `bancárias`) são listadas uma a uma.
- **RN-39** Os termos de triagem que não são bancos (reguladores, indicadores, expressões do setor) servem **só** para decidir se a matéria será lida. Nunca contam como menção a banco.
- **RN-40** A URL dos artigos aprovados na triagem é salva **antes** da leitura da matéria.
- **RN-41** A matéria só é baixada se a URL ainda **não existir** no banco. O que já foi lido não é lido de novo.
- **RN-42** O corpo é extraído com um seletor próprio de cada site, e a detecção de bancos usa no corpo a mesma função usada no título.
- **RN-43** Matéria com paywall ou corpo indisponível é marcada como `body_unavailable = true` e fica só com a detecção do título. Não se contorna o bloqueio (RN-12).
- **RN-44** Banco citado só no corpo conta como **citação**. Banco no título conta como **destaque** (RN-17). Se o mesmo banco aparece nos dois lugares, conta como destaque, sem duplicar.
- **RN-45** Para cada banco em cada artigo, guarda-se o nível (`destaque` ou `citacao`) e o número de aparições no corpo. O texto em si é descartado (RN-10).
- **RN-46** Se a leitura de uma matéria falhar, a URL é tentada de novo na coleta seguinte, até 3 tentativas.

---

## O que é uma menção

- **RN-13** Há menção quando o nome (ou termo) de um banco aparece no **título** (destaque) ou no **corpo** da matéria (citação).
- **RN-14** A comparação ignora maiúsculas e acentos e exige a **palavra inteira** (ex.: "Itau" casa com "Itaú"; "Bradescard" não casa com "Bradesco").
- **RN-15** Um artigo conta **uma vez por banco**, não importa quantas vezes o nome apareça. O número de aparições no corpo é guardado à parte (RN-45).
- **RN-16** Um artigo que cita vários bancos conta para **cada um** deles.
- **RN-17** Menção no título é marcada como **destaque**, e é uma métrica separada.
- **RN-18** Marcas e subsidiárias do grupo só contam se estiverem listadas como termo do banco. Exemplo: "Itaú Unibanco" conta como Itaú; "Bradescard" não conta, a menos que seja adicionado à configuração.

---

## Duplicados e datas

- **RN-19** A chave de deduplicação é a **URL canônica** (sem parâmetros `utm_*` e sem fragmento `#`). A deduplicação vale dentro de uma coleta e entre coletas, pelo banco.
- **RN-20** A mesma notícia publicada por veículos diferentes conta **uma vez por veículo**, porque cada veículo é uma fonte.
- **RN-21** A data da menção é a de **publicação** quando a página da matéria a informa. Caso contrário, usa-se a data da **primeira coleta** da URL, e o registro é marcado como `estimated_date = true`. Na v1, como a coleta parte de páginas de seção, a data costuma ser estimada.
- **RN-22** Dia sem menção vale **0** e entra normalmente na série diária.

---

## Métricas

- **RN-23** **Share of voice** = menções do banco ÷ total de menções de todos os bancos no período, contando destaques e citações. A versão que considera só destaques é apresentada em separado. A soma é 100%.
- **RN-24** O ranking é ordenado por menções. Empate divide a posição, e a seguinte é pulada (1º, 1º, 3º).
- **RN-25** **Variação semanal** = (semana atual − semana anterior) ÷ semana anterior. Se a semana anterior tiver menos de 5 menções, a variação é `n/d`, para não gerar percentuais enganosos.
- **RN-26** A semana vai de segunda a domingo, em `America/Sao_Paulo`. A semana em andamento é marcada como **parcial**.
- **RN-27** Há **pico** quando as menções do dia superam a média mais 2 desvios padrão dos dias anteriores, com no mínimo 14 dias de histórico.
- **RN-28** O relatório inclui a matriz de menções por **banco × fonte**.

**Exemplo fictício de uma semana:**

| Banco | Menções | Share of voice | Posição |
|---|---|---|---|
| Nubank | 42 | 23,3% | 1º |
| Itaú | 35 | 19,4% | 2º |
| Bradesco | 28 | 15,6% | 3º |
| Santander | 25 | 13,9% | 4º |
| Banco Inter | 20 | 11,1% | 5º |
| Banco do Brasil | 18 | 10,0% | 6º |
| Caixa Econômica Federal | 12 | 6,7% | 7º |
| **Total** | **180** | **100%** | |

---

## Serviços e dados

- **RN-29** O coletor (Node) só **escreve** nas tabelas de coleta. O analisador (Python) só **lê** essas tabelas e escreve nas tabelas e arquivos de relatório.
- **RN-30** Os serviços são independentes: se um cair, o outro continua. A comunicação é feita **somente pelo banco**.
- **RN-31** A análise é reprodutível: a mesma base gera sempre o mesmo relatório.

---

## Qualidade dos dados

- **RN-32** Antes de publicar qualquer número, a detecção de bancos é validada em uma **amostra de 30 artigos conferida manualmente**, com meta de pelo menos 90% de acerto. O resultado fica registrado no README.
- **RN-33** Todo relatório informa o período, a quantidade de fontes ativas e a de artigos analisados.
- **RN-34** Com menos de 14 dias de coleta, o relatório é rotulado como **"dados insuficientes"**.
- **RN-35** Toda menção mantém o link e a fonte do artigo original (atribuição).
- **RN-36** O projeto não coleta nem armazena dados pessoais.

---

## 🧩 Casos de borda

| Situação | Comportamento |
|---|---|
| Título fala de Pix sem citar banco | Passa na triagem; os bancos do corpo viram citações (RN-37, RN-44) |
| Título "banco de dados" ou "banco de horas" | Passa na triagem, mas sem bancos no corpo gera 0 menções (RN-38, RN-39) |
| Título cita o Itaú e o corpo também | Conta como destaque, sem duplicar, e registra ocorrências no corpo (RN-44, RN-45) |
| Artigo cita dois bancos | Uma menção para cada banco (RN-16) |
| Artigo repete o nome do banco 10 vezes | Uma menção, com 10 aparições registradas (RN-15, RN-45) |
| Texto diz "Inter" sem "Banco" | Não conta (RN-02) |
| Matéria com paywall | `body_unavailable = true`: só vale o título (RN-43) |
| URL já existe no banco | A matéria não é baixada de novo (RN-41) |
| Falha ao ler uma matéria | Registra o erro e incrementa `read_attempts` para tentar até 3 vezes (RN-46) |
| Mesma URL com `utm_*` ou `#fragmento` diferente | Normalizada para a mesma URL canônica (RN-19) |
| Fonte fora do ar ou bloqueada | Registra e segue com as demais, sem contornar (RN-09, RN-12) |
| Sem data de publicação | Usa a data da primeira coleta, com `estimated_date = true` (RN-21) |
| Banco sem menção na semana | Aparece com 0 menções e 0% de share |
| Semana anterior com menos de 5 menções | Variação mostrada como `n/d` (RN-25) |
| Total de menções da semana é 0 | Share indefinido, e o relatório avisa |
