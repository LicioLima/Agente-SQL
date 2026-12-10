# 📐 Métricas Governadas com dbt + Agente SQL (Olist)

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![dbt](https://img.shields.io/badge/dbt--core-1.12-FF694B?logo=dbt&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-agent-1C3C3C)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Testes](https://img.shields.io/badge/dbt%20build-92%20PASS-brightgreen)
![Agente](https://img.shields.io/badge/agente-30%2F30-brightgreen)

> **EN — TL;DR.** Governed metrics layer on the public Olist e-commerce dataset: Bronze → Silver → Gold on PostgreSQL with dbt, metric rules centralized in macros, and reconciliation tests that **fail the pipeline** when Gold diverges from Silver (92 checks, 0 failures). On top of it, a LangChain SQL agent with read-only access to Gold. Evaluated against a 30-question answer key, it scored **30/30 with the metric definitions and 28/30 without them** (one run per scenario).

---

## 🎯 O problema

Num e-commerce, "faturamento", "pedido" e "ticket médio" mudam de valor conforme quem calcula: com ou sem frete, contando ou não os pedidos cancelados, juntando itens e pagamentos antes ou depois de agregar. Quando um LLM passa a responder perguntas direto no banco, ele herda essa ambiguidade e devolve números **plausíveis e errados**, sem dar erro nenhum.

**Pergunta do projeto:** uma camada de métricas governada (regra única, testada e documentada) torna um agente SQL mais confiável?

## ✅ Resultado

| Entrega | Número |
|---|---|
| `dbt build` | **92 verificações aprovadas** (16 modelos + 76 testes), 0 falhas |
| Reconciliação Silver × Gold | 4 testes que **interrompem o pipeline com erro** se algum valor divergir |
| Agente **com** as definições do dbt | **30/30** acertos no gabarito |
| Agente **sem** as definições | **28/30** (dois números "quase certos") |
| Usuário só leitura do agente | **9/9** permissões conferidas por teste (não lê Silver nem Bronze e não altera a Gold) |
| Ingestão Bronze | idempotente por hash: rodar de novo não recarrega nada |

Os dois erros sem as definições:

| Pergunta | Gabarito | Agente sem definições |
|---|---|---|
| Pedidos vendidos para clientes do RJ | 12.697 | 12.698 |
| Clientes distintos que fizeram compras | 94.983 | 94.990 |

> **Como ler o placar.** A primeira versão do avaliador aceitava pequenas diferenças e deu 30/30 nos dois cenários. Passei a exigir valor exato nas contagens e repontuei **as mesmas respostas**, sem chamar o modelo de novo (`agente/repontuar.py`): 30/30 com definições e 28/30 sem. Os arquivos `avaliacao_*` (`.txt` e `.csv`) mantêm o placar antigo; o válido está em [`placar_corrigido.txt`](docs/evidencias/sprint3/placar_corrigido.txt).
>
> **Limite do teste.** Foi uma rodada de 30 perguntas por cenário, e nos dois o agente consultou a mesma Gold já tratada. A diferença é um indício a favor das definições, não uma prova estatística.

Métricas oficiais calculadas na Gold:

| Métrica | Regra | Valor |
|---|---|---|
| Pedidos válidos | status ≠ `canceled`/`unavailable`, com ≥ 1 item | 98.199 |
| Faturamento | soma de `price` dos pedidos válidos, **sem frete** | R$ 13.494.400,74 |
| Frete | métrica separada | R$ 2.241.126,29 |
| Ticket médio | faturamento ÷ pedidos | R$ 137,42 |
| % de atraso | entregue depois da data estimada, entre os entregues | 6,77% |
| Nota média | uma avaliação por pedido (a mais recente) | 4,0864 |

## 🏛️ Arquitetura

```mermaid
flowchart LR
    K[Kaggle<br/>9 CSVs Olist] -->|load_bronze.py<br/>hash + audit| B[(bronze<br/>texto cru)]
    B -->|dbt staging| S[(silver<br/>tipado, deduplicado)]
    S -->|dbt gold| G[(gold<br/>dim_* · fct_* · metricas_*)]
    S -. reconc_*.sql .-> G
    G -->|usuário só leitura| A[Agente SQL<br/>LangChain]
    A --> L[(audit<br/>log de perguntas)]
    U[Usuário] -->|pergunta em PT| A
```

| Schema | Conteúdo | Quem cria |
|---|---|---|
| `bronze` | CSVs como chegaram (tudo texto), com arquivo de origem e data de carga | `ingestion/load_bronze.py` |
| `silver` | Dados tipados, padronizados e deduplicados | dbt `models/staging` |
| `gold` | `dim_clientes`, `dim_vendedores`, `dim_produtos`, `dim_datas`, `fct_pedidos`, `fct_itens_pedido`, `metricas_mensais`, `metricas_oficiais` | dbt `models/gold` |
| `audit` | Controle das cargas (`ingestao_bronze`) e log de cada pergunta ao agente (`agente_log`) | script e agente |

## 🔧 Decisões técnicas

- **Grão antes da junção.** Itens e pagamentos têm várias linhas por pedido. Em `fct_pedidos`, cada fonte é agregada por pedido **antes** do join; juntar as tabelas brutas multiplica valores.
- **Uma regra, um lugar.** "Pedido válido" e "entregue com atraso" são macros (`dbt/macros/regras_metricas.sql`). Toda tabela que calcula a métrica usa a mesma definição.
- **Teste que para o pipeline, não só relata.** Se uma reconciliação falha, o `dbt build` termina com erro e o pipeline é interrompido. **Limitação conhecida:** as tabelas são gravadas direto no schema `gold` e testadas em seguida, então um valor errado pode ficar visível até a correção. Veja [Próximos passos](#-próximos-passos).
- **Ingestão idempotente.** A Bronze calcula o hash do arquivo e registra em `audit.ingestao_bronze`; o mesmo conteúdo é ignorado (`--force` para recarregar).
- **Menor privilégio para a IA.** O agente conecta com um papel que só tem `SELECT` na Gold e `INSERT` no próprio log de auditoria. Ler a Silver, a Bronze ou o log e alterar a Gold são ações negadas, verificadas por `agente/testar_permissoes.py`.
- **IA avaliada, não demonstrada.** `agente/perguntas.json` tem 30 perguntas, cada uma com a consulta que calcula o gabarito direto na Gold; `agente/avaliar.py` roda o agente com e sem as definições das métricas (lidas da documentação do dbt, `--sem-definicoes`) e compara a linha `RESPOSTA:` com o gabarito.
- **Resposta rastreável.** O prompt instrui o agente a tirar todo número de uma consulta, e o SQL usado fica registrado. Há limite de 8 passos por pergunta e 50 linhas por consulta.

## ▶️ Como executar

Pré-requisitos: Docker Desktop e Git. Não é preciso instalar Python, dbt ou PostgreSQL.

```bash
cp .env.example .env            # senhas do banco e do usuário do agente + ANTHROPIC_API_KEY
# baixe os 9 CSVs do Kaggle (Brazilian E-Commerce Public Dataset by Olist) em data/raw/
docker compose up -d postgres
docker compose build runner
docker compose run --rm runner bash scripts/pipeline.sh   # Bronze → dbt build (com testes) → dbt docs
# Windows: .\scripts\pipeline.ps1 faz o mesmo (sobe o banco e roda dentro do runner)
```

Consultar as métricas:
```bash
docker compose run --rm runner psql -x -c "select * from gold.metricas_oficiais"
```

Documentação e linhagem (http://localhost:8080):
```bash
docker compose run --rm -p 8080:8080 runner dbt docs serve --project-dir dbt --port 8080 --host 0.0.0.0
```

Agente (requer `ANTHROPIC_API_KEY` no `.env`; as chamadas à API são pagas). Depois do pipeline, crie uma vez o usuário somente leitura e confira as permissões:
```bash
docker compose run --rm runner sh -c 'psql -v senha=$AGENTE_DB_PASSWORD -f sql/sprint3/01_agente_leitor.sql'
docker compose run --rm runner python agente/testar_permissoes.py
```

Perguntar e avaliar:
```bash
docker compose run --rm runner python agente/agente.py "Qual foi o faturamento de 2017?"
docker compose run --rm runner python agente/avaliar.py                    # 30 perguntas, com definições
docker compose run --rm runner python agente/avaliar.py --sem-definicoes   # mesmo teste, sem definições
```

## 📁 Estrutura

```
docker-compose.yml     PostgreSQL 16 + contêiner runner (Python, dbt, psql)
ingestion/             Carga da Bronze (idempotente, com contrato de colunas)
dbt/                   models/staging (silver), models/gold, macros, tests de reconciliação
agente/                Agente LangChain, gabarito de 30 perguntas, avaliação e teste de permissões
sql/                   Criação de schemas, papel só leitura do agente, consultas de evidência
scripts/               Pipeline em um comando (sh e ps1)
docs/evidencias/       Logs e prints de cada etapa
```

## 🔒 Segurança

- Credenciais só no `.env` (fora do Git); o banco aceita conexão apenas de `127.0.0.1`.
- Dados brutos do Kaggle não são versionados.
- O agente nunca usa o usuário dono do banco.

## 📚 O que eu aprendi

- O agente não "errou feio": errou **por pouco**, com SQL válido e sem mensagem de erro. A causa provável é a regra de que "pedido" exige pelo menos um item, que só está nas definições. Esse tipo de erro só aparece com gabarito.
- O avaliador também precisa ser avaliado: a tolerância da primeira versão escondia justamente os dois erros.
- Testes de reconciliação valem mais do que testes de `not_null`: eles comparam o total da Gold com o recalculado a partir da Silver.
- Grão é a primeira decisão de qualquer fato; quase todo número inflado vem de um join no grão errado.

## 🔭 Próximos passos

- Construir e testar a Gold em um schema temporário e só trocar para o oficial se tudo passar (*write-audit-publish*).
- Repetir a avaliação várias vezes por cenário, para medir a variação do modelo.

## 👤 Autor

**Lício Martins de Lima**, engenheiro de dados · [LinkedIn](https://www.linkedin.com/in/liciolima/) · [GitHub](https://github.com/LicioLima)

Projeto Aplicado da Pós-graduação em Engenharia e Arquitetura de Dados com IA (XP Educação, 2026). Base pública: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
