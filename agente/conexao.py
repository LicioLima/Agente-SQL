"""Conexões com o banco: o agente usa sempre o usuário agente_leitor (RNF05)."""
import os

import psycopg


def conectar_agente(somente_leitura: bool = True) -> psycopg.Connection:
    conn = psycopg.connect(
        host=os.environ["PGHOST"],
        port=os.environ.get("PGPORT", "5432"),
        dbname=os.environ["PGDATABASE"],
        user="agente_leitor",
        password=os.environ["AGENTE_DB_PASSWORD"],
        autocommit=True,
    )
    if somente_leitura:
        conn.execute("set session characteristics as transaction read only")
    return conn


def conectar_admin() -> psycopg.Connection:
    """Usado só pelo avaliador para calcular o gabarito, nunca pelo agente."""
    return psycopg.connect(autocommit=True)
