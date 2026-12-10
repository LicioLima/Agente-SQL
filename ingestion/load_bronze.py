"""Ingestão da camada Bronze (RF01).

Carrega os 9 CSVs da Olist em tabelas bronze.* sem transformar os valores (todas as colunas TEXT),
acrescentando o arquivo de origem e a data de carga.

Idempotência:
- cada arquivo é identificado pelo hash SHA-256 do conteúdo;
- se o mesmo arquivo (mesmo hash) já foi carregado com sucesso, ele é IGNORADO;
- se o arquivo mudou, a tabela é recarregada por inteiro (TRUNCATE + COPY) numa única transação.
Toda execução fica registrada em audit.ingestao_bronze.

Uso (dentro do contêiner runner):
    python -m ingestion.load_bronze            # carrega o que for novo
    python -m ingestion.load_bronze --force    # recarrega tudo
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg import sql

from ingestion.config import ARQUIVOS

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("bronze")

csv.field_size_limit(10_000_000)


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def ler_cabecalho_e_contar(caminho: Path) -> tuple[list[str], int]:
    """Lê o cabeçalho e conta registros com o parser CSV (trata quebras de linha dentro de aspas)."""
    with caminho.open("r", encoding="utf-8-sig", newline="") as f:
        leitor = csv.reader(f)
        cabecalho = [c.strip() for c in next(leitor)]
        linhas = sum(1 for _ in leitor)
    return cabecalho, linhas


def ja_carregado(cur: psycopg.Cursor, arquivo: str, hash_: str) -> bool:
    cur.execute(
        "SELECT 1 FROM audit.ingestao_bronze WHERE arquivo = %s AND hash_sha256 = %s AND status = 'CARREGADO' LIMIT 1",
        (arquivo, hash_),
    )
    return cur.fetchone() is not None


def registrar(conn: psycopg.Connection, arquivo: str, tabela: str, hash_: str, linhas: int,
              status: str, inicio: datetime, mensagem: str | None = None) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """INSERT INTO audit.ingestao_bronze
                   (arquivo, tabela_destino, hash_sha256, linhas, status, mensagem, iniciado_em)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (arquivo, tabela, hash_, linhas, status, mensagem, inicio),
        )
    conn.commit()


def carregar_arquivo(conn: psycopg.Connection, caminho: Path, tabela: str, colunas_esperadas: list[str],
                     forcar: bool) -> str:
    inicio = datetime.now(timezone.utc)
    arquivo = caminho.name
    hash_ = sha256(caminho)
    destino = f"bronze.{tabela}"

    with conn.cursor() as cur:
        if not forcar and ja_carregado(cur, arquivo, hash_):
            log.info("%-45s IGNORADO (mesmo conteúdo já carregado)", arquivo)
            registrar(conn, arquivo, destino, hash_, 0, "IGNORADO", inicio, "hash já carregado")
            return "IGNORADO"

    ident_tabela = sql.Identifier("bronze", tabela)
    try:
        cabecalho, linhas_csv = ler_cabecalho_e_contar(caminho)
        if cabecalho != colunas_esperadas:
            raise ValueError(f"{arquivo}: cabeçalho diferente do esperado.\n  esperado: {colunas_esperadas}\n  recebido: {cabecalho}")
        cols = [sql.Identifier(c) for c in cabecalho]
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(sql.SQL(
                    "CREATE TABLE IF NOT EXISTS {t} ({cols}, _arquivo_origem TEXT NOT NULL, _carregado_em TIMESTAMPTZ NOT NULL)"
                ).format(t=ident_tabela, cols=sql.SQL(", ").join(sql.SQL("{} TEXT").format(c) for c in cols)))
                cur.execute(sql.SQL("TRUNCATE {t}").format(t=ident_tabela))

                # COPY para uma tabela temporária com as colunas do CSV; depois insere com os metadados.
                cur.execute(sql.SQL("CREATE TEMP TABLE _carga ({cols}) ON COMMIT DROP").format(
                    cols=sql.SQL(", ").join(sql.SQL("{} TEXT").format(c) for c in cols)))
                with caminho.open("rb") as f, cur.copy(
                    "COPY _carga FROM STDIN WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')"
                ) as copy:
                    while bloco := f.read(1024 * 1024):
                        copy.write(bloco)

                cur.execute(sql.SQL(
                    "INSERT INTO {t} SELECT *, %s, %s FROM _carga"
                ).format(t=ident_tabela), (arquivo, inicio))
                inseridas = cur.rowcount

                if inseridas != linhas_csv:
                    raise ValueError(f"{arquivo}: {inseridas} linhas inseridas, mas o CSV tem {linhas_csv}")
    except Exception as exc:
        conn.rollback()
        registrar(conn, arquivo, destino, hash_, 0, "FALHA", inicio, str(exc)[:1000])
        raise

    registrar(conn, arquivo, destino, hash_, inseridas, "CARREGADO", inicio)
    log.info("%-45s CARREGADO %10s linhas -> %s", arquivo, f"{inseridas:,}".replace(",", "."), destino)
    return "CARREGADO"


def main() -> int:
    parser = argparse.ArgumentParser(description="Carga da camada Bronze (Olist)")
    parser.add_argument("--force", action="store_true", help="recarrega mesmo se o arquivo não mudou")
    parser.add_argument("--data-dir", default=os.environ.get("RAW_DATA_DIR", "data/raw"))
    args = parser.parse_args()

    pasta = Path(args.data_dir)
    faltando = [a for a in ARQUIVOS if not (pasta / a).exists()]
    if faltando:
        log.error("Arquivos ausentes em %s: %s", pasta, ", ".join(faltando))
        return 1

    falhas = 0
    with psycopg.connect() as conn:  # usa PGHOST, PGUSER, PGPASSWORD etc. do ambiente
        for arquivo, (tabela, colunas) in ARQUIVOS.items():
            try:
                carregar_arquivo(conn, pasta / arquivo, tabela, colunas, args.force)
            except Exception as exc:  # segue para os demais arquivos e falha no final
                falhas += 1
                log.error("%s FALHOU: %s", arquivo, exc)

    if falhas:
        log.error("%d arquivo(s) com falha. Veja audit.ingestao_bronze.", falhas)
        return 1
    log.info("Ingestão concluída.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
