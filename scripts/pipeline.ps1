# Atalho para Windows: sobe o Postgres e roda o pipeline dentro do container runner.
$ErrorActionPreference = "Stop"
docker compose up -d postgres
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
docker compose run --rm runner bash scripts/pipeline.sh
exit $LASTEXITCODE
