# 🤖 Agente SQL com métricas governadas (Olist)

![dbt build](https://img.shields.io/badge/dbt%20build-92%20PASS-brightgreen)
![Agente](https://img.shields.io/badge/agente-30%2F30-brightgreen)

**Pergunte ao e-commerce em português.** Um LLM sobre SQL cru devolve números plausíveis e errados. Aqui, um agente somente leitura consulta uma camada Gold com métricas definidas e testadas em dbt.

> **EN:** A read-only LangChain SQL agent on dbt-governed metrics (Bronze → Silver → Gold). 30/30 with metric definitions, 28/30 without (one run each).

![Demonstração do fluxo e do resultado](assets/img/demo.gif)

## ✅ Resultados

- **30/30** acertos com as definições das métricas e **28/30** sem elas ([placar](docs/evidencias/sprint3/placar_corrigido.txt)).
- **92 verificações** no `dbt build` (16 modelos + 76 testes), com 4 reconciliações Silver × Gold.
- **9/9** permissões do usuário do agente conferidas por teste.
- Ingestão **idempotente** por hash do arquivo.

**Stack:** PostgreSQL 16 · dbt · Python · LangChain · Docker

## 🔧 Decisões técnicas

- **Grão antes do join:** itens e pagamentos são agregados por pedido, o que evita multiplicar valores.
- **Uma regra, um lugar:** as regras de métrica ficam em macros dbt.
- **Menor privilégio:** o agente lê só a Gold e grava apenas no próprio log.

## ▶️ Como executar

Requer Docker Desktop, Git e uma chave da Anthropic (chamadas pagas). Baixe os 9 CSVs do [dataset Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) em `data/raw/`.

```bash
cp .env.example .env   # defina as senhas e a ANTHROPIC_API_KEY
docker compose up -d postgres
docker compose build runner
docker compose run --rm runner bash scripts/pipeline.sh
docker compose run --rm runner sh -c 'psql -v senha=$AGENTE_DB_PASSWORD -f sql/sprint3/01_agente_leitor.sql'
docker compose run --rm runner python agente/agente.py "Qual foi o faturamento de 2017?"
```

<details>
<summary><b>Métricas oficiais</b></summary>

| Métrica | Regra | Valor |
|---|---|---|
| Pedidos válidos | não cancelado nem indisponível, com item | 98.199 |
| Faturamento | soma de `price`, sem frete | R$ 13.494.400,74 |
| Frete | métrica separada | R$ 2.241.126,29 |
| Ticket médio | faturamento ÷ pedidos | R$ 137,42 |
| % de atraso | entregue após a data estimada | 6,77% |
| Nota média | avaliação mais recente por pedido | 4,0864 |

</details>

<details>
<summary><b>Testes e avaliação</b></summary>

```bash
docker compose run --rm runner python agente/testar_permissoes.py
docker compose run --rm runner python agente/avaliar.py
docker compose run --rm runner python agente/avaliar.py --sem-definicoes
```

O avaliador inicial tolerava pequenas diferenças e deu 30/30 nos dois cenários. Passei a exigir contagens exatas e repontuei as mesmas respostas (`agente/repontuar.py`). Os arquivos `avaliacao_*` mantêm o placar antigo.

</details>

## ⚠️ Limitações e próximos passos

- A Gold é testada depois de gravada. O próximo passo é *write-audit-publish*.
- Foi uma rodada de 30 perguntas por cenário: é um indício, não uma prova estatística.

## 👤 Autor

**Lício Martins de Lima** · [LinkedIn](https://www.linkedin.com/in/liciolima/) · [GitHub](https://github.com/LicioLima)

Projeto Aplicado da Pós em Engenharia e Arquitetura de Dados com IA (XP Educação, 2026).
