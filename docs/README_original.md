# Métricas Governadas com dbt e Agente SQL para E-commerce

Projeto Aplicado da Pós-graduação em Engenharia e Arquitetura de Dados com IA (XP Educação).
Base: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle).

Arquitetura em camadas no PostgreSQL:

| Schema | Conteúdo | Quem cria |
|---|---|---|
| `bronze` | CSVs da Olist como chegaram, tudo texto, com arquivo de origem e data de carga | `ingestion/load_bronze.py` |
| `silver` | Dados tipados, padronizados e deduplicados | dbt (`models/staging`) |
| `gold` | Fatos, dimensões e métricas oficiais | dbt (Sprint 2) |
| `audit` | Registro das cargas e, depois, das perguntas ao agente | script e agente |

Tudo roda em Docker: não é preciso instalar Python, dbt ou PostgreSQL na máquina.

---

## Pré-requisitos

- Docker Desktop funcionando (no Windows, a virtualização precisa estar ativa na BIOS).
- Git.
- Conta no Kaggle para baixar a base.

## Passo a passo (PowerShell)

**1. Configurar a senha do banco**

```powershell
Copy-Item .env.example .env
notepad .env   # troque POSTGRES_PASSWORD
```

**2. Baixar os dados**

Baixe o zip da base no Kaggle e extraia os **9 arquivos CSV** dentro de `data/raw/`.
Eles não vão para o Git (estão no `.gitignore`).

**3. Subir o banco**

```powershell
docker compose up -d postgres
docker compose ps          # o postgres deve aparecer como "healthy"
```

Na primeira subida, `sql/init/01_schemas.sql` cria os schemas `bronze`, `silver`, `gold` e `audit`.

**4. Construir o contêiner de execução (uma vez)**

```powershell
docker compose build runner
```

**5. Carregar a Bronze (RF01)**

```powershell
docker compose run --rm runner python -m ingestion.load_bronze
```

Rode de novo: todos os arquivos devem aparecer como `IGNORADO` (o mesmo conteúdo não é recarregado).
Para recarregar tudo: `... load_bronze --force`.

**6. Validar o dbt e construir a Silver (RNF01 e RF03)**

```powershell
docker compose run --rm runner dbt debug --project-dir dbt
docker compose run --rm runner dbt build --project-dir dbt
```

**7. Gerar as evidências do problema (RF02)**

```powershell
docker compose run --rm runner psql -f sql/evidencias/rf02_divergencias.sql
```

**8. Documentação do dbt (opcional)**

```powershell
docker compose run --rm -p 8080:8080 runner sh -c "dbt docs generate --project-dir dbt && dbt docs serve --project-dir dbt --port 8080 --host 0.0.0.0"
```

Abra http://localhost:8080.

## Comandos úteis

```powershell
# Conferir as cargas
docker compose run --rm runner psql -c "SELECT tabela_destino, status, linhas, finalizado_em FROM audit.ingestao_bronze ORDER BY id"

# Abrir um console SQL
docker compose run --rm runner psql

# Apagar tudo e começar do zero (apaga o banco!)
docker compose down -v
```

## Estrutura

```
docker-compose.yml        PostgreSQL 16 + contêiner runner (Python, dbt, psql)
docker/runner/            Imagem do runner e versões fixadas
sql/init/                 Criação dos schemas e da tabela de controle de carga
sql/evidencias/           Consultas de evidência do relatório
ingestion/                Carga da Bronze (idempotente, com contrato de colunas)
dbt/                      Projeto dbt (Silver na Sprint 1, Gold na Sprint 2)
docs/evidencias/          Prints e saídas usados no relatório
data/raw/                 CSVs da Olist (não versionados)
```

## Segurança

- Senha só no `.env`, que não vai para o Git.
- O banco só aceita conexões da própria máquina (`127.0.0.1`).
- O usuário somente leitura do agente é criado na Sprint 3.

## Sprint 2 — Gold, métricas oficiais e testes

Pipeline completo em um comando (carga Bronze → dbt build com testes → dbt docs):

```powershell
.\scripts\pipeline.ps1
```

- Gold: `dim_clientes`, `dim_vendedores`, `dim_produtos`, `dim_datas`, `fct_pedidos`, `fct_itens_pedido`, `metricas_mensais`, `metricas_oficiais`.
- Regras das métricas centralizadas em `dbt/macros/regras_metricas.sql` e documentadas em `dbt/models/gold/_metricas.md`.
- Testes de reconciliação Silver × Gold em `dbt/tests/`; qualquer falha interrompe o `dbt build`.
- Documentação e linhagem: `docker compose run --rm -p 8080:8080 runner dbt docs serve --project-dir dbt --port 8080 --host 0.0.0.0` e abrir http://localhost:8080.
- Evidências: `docs/evidencias/sprint2/`.
