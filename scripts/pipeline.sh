#!/usr/bin/env bash
# Pipeline completo (RNF04): carga Bronze -> dbt build (Silver, Gold e testes) -> dbt docs.
# Para no primeiro erro: se um teste falhar, a Gold não é considerada publicada.
set -euo pipefail

echo "== 1/3 Carga Bronze =="
python -m ingestion.load_bronze

echo "== 2/3 dbt build (modelos + testes) =="
dbt build --project-dir dbt

echo "== 3/3 dbt docs generate =="
dbt docs generate --project-dir dbt

echo "Pipeline concluído com sucesso."
