-- Executado automaticamente na primeira subida do contêiner (volume vazio).
-- Para reexecutar: docker compose down -v && docker compose up -d

CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS audit;

COMMENT ON SCHEMA bronze IS 'Dados brutos da Olist como chegaram nos CSVs, com metadados de carga.';
COMMENT ON SCHEMA silver IS 'Dados tipados, padronizados e deduplicados (modelos dbt de staging).';
COMMENT ON SCHEMA gold   IS 'Camada semântica: fatos, dimensões e métricas oficiais.';
COMMENT ON SCHEMA audit  IS 'Registros de execução do pipeline e do agente.';

-- Controle de ingestão: um registro por arquivo carregado (garante idempotência).
CREATE TABLE IF NOT EXISTS audit.ingestao_bronze (
    id             BIGSERIAL PRIMARY KEY,
    arquivo        TEXT        NOT NULL,
    tabela_destino TEXT        NOT NULL,
    hash_sha256    TEXT        NOT NULL,
    linhas         BIGINT      NOT NULL,
    status         TEXT        NOT NULL CHECK (status IN ('CARREGADO', 'IGNORADO', 'FALHA')),
    mensagem       TEXT,
    iniciado_em    TIMESTAMPTZ NOT NULL,
    finalizado_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_ingestao_bronze_arquivo
    ON audit.ingestao_bronze (arquivo, hash_sha256, status);
