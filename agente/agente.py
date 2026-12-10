"""RF06: agente SQL em LangChain que responde em português consultando somente a Gold.

Uso:  python agente/agente.py "Qual foi o faturamento de 2017?"
      python agente/agente.py --sem-definicoes "..."   (RF08: sem as definições das métricas)
"""
import argparse
import json
import re
import time
from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

from conexao import conectar_agente

MODELO = "claude-opus-5-5"
MAX_PASSOS = 8
MAX_LINHAS = 50
RAIZ = Path(__file__).resolve().parent.parent
DEFINICOES = RAIZ / "dbt" / "models" / "gold" / "_metricas.md"


def esquema_gold(conn) -> str:
    """Lista tabelas e colunas da Gold, como o próprio agente as enxerga."""
    linhas = conn.execute(
        """
        select table_name, string_agg(column_name || ' ' || data_type, ', ' order by ordinal_position)
        from information_schema.columns
        where table_schema = 'gold'
        group by table_name order by table_name
        """
    ).fetchall()
    return "\n".join(f"- gold.{t}: {cols}" for t, cols in linhas)


def definicoes_metricas() -> str:
    """Texto das definições oficiais (docs do dbt), sem as tags Jinja."""
    texto = DEFINICOES.read_text(encoding="utf-8")
    texto = re.sub(r"\{%\s*docs __overview__\s*%\}.*?\{%\s*enddocs\s*%\}", "", texto, flags=re.S)
    return re.sub(r"\{%.*?%\}", "", texto).strip()


def montar_prompt(conn, com_definicoes: bool) -> str:
    partes = [
        "Você é um analista de dados da Olist. Responda em português do Brasil, de forma curta.",
        "Use a ferramenta executar_sql para consultar o PostgreSQL. Só existe acesso ao schema gold.",
        "Nunca invente números: toda resposta numérica deve vir de uma consulta.",
        "Tabelas disponíveis:\n" + esquema_gold(conn),
    ]
    if com_definicoes:
        partes.append(
            "Definições oficiais das métricas (siga exatamente; para totais sem filtro, "
            "a tabela gold.metricas_oficiais já tem o valor oficial):\n" + definicoes_metricas()
        )
    partes.append(
        "Termine sempre com uma última linha no formato 'RESPOSTA: <valor>', com números sem "
        "separador de milhar e com ponto decimal (ex.: RESPOSTA: 13494400.74), ou com o texto "
        "da resposta quando ela não for um número (ex.: RESPOSTA: SP)."
    )
    return "\n\n".join(partes)


def criar_ferramenta(conn, consultas: list):
    @tool
    def executar_sql(consulta: str) -> str:
        """Executa uma consulta SELECT no schema gold e devolve até 50 linhas em JSON."""
        consultas.append(consulta)
        if not re.match(r"^\s*(with|select)\b", consulta, flags=re.I):
            return "Erro: apenas consultas SELECT são permitidas."
        try:
            cur = conn.execute(consulta)
            colunas = [c.name for c in cur.description]
            linhas = cur.fetchmany(MAX_LINHAS)
            return json.dumps([dict(zip(colunas, l)) for l in linhas], default=str, ensure_ascii=False)
        except Exception as e:  # o erro volta para o modelo corrigir a consulta
            return f"Erro do banco: {e}"

    return executar_sql


def texto_da_mensagem(msg) -> str:
    if isinstance(msg.content, str):
        return msg.content
    return "".join(b.get("text", "") for b in msg.content if isinstance(b, dict) and b.get("type") == "text")


def perguntar(pergunta: str, com_definicoes: bool = True, execucao: str | None = None) -> dict:
    conn = conectar_agente()
    consultas: list[str] = []
    ferramenta = criar_ferramenta(conn, consultas)
    llm = ChatAnthropic(model=MODELO, max_tokens=8000).bind_tools([ferramenta])
    mensagens = [SystemMessage(montar_prompt(conn, com_definicoes)), HumanMessage(pergunta)]

    inicio, tokens_in, tokens_out, erro, resposta = time.time(), 0, 0, None, ""
    try:
        for _ in range(MAX_PASSOS):
            ai = llm.invoke(mensagens)
            mensagens.append(ai)
            uso = ai.usage_metadata or {}
            tokens_in += uso.get("input_tokens", 0)
            tokens_out += uso.get("output_tokens", 0)
            if not ai.tool_calls:
                resposta = texto_da_mensagem(ai)
                break
            for chamada in ai.tool_calls:
                resultado = ferramenta.invoke(chamada["args"])
                mensagens.append(ToolMessage(content=resultado, tool_call_id=chamada["id"]))
        else:
            erro = f"limite de {MAX_PASSOS} passos atingido"
    except Exception as e:
        erro = str(e)

    resultado = {
        "pergunta": pergunta,
        "resposta": resposta,
        "consultas_sql": consultas,
        "segundos": round(time.time() - inicio, 2),
        "tokens_entrada": tokens_in,
        "tokens_saida": tokens_out,
        "erro": erro,
    }
    registrar(resultado, com_definicoes, execucao)
    conn.close()
    return resultado


def registrar(r: dict, com_definicoes: bool, execucao: str | None) -> None:
    """RNF06: grava a interação em audit.agente_log."""
    with conectar_agente(somente_leitura=False) as conn:
        conn.execute(
            """insert into audit.agente_log
               (execucao, pergunta, com_definicoes, consultas_sql, resposta, segundos,
                tokens_entrada, tokens_saida, erro)
               values (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (execucao, r["pergunta"], com_definicoes, json.dumps(r["consultas_sql"]), r["resposta"],
             r["segundos"], r["tokens_entrada"], r["tokens_saida"], r["erro"]),
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pergunta")
    ap.add_argument("--sem-definicoes", action="store_true")
    args = ap.parse_args()
    r = perguntar(args.pergunta, com_definicoes=not args.sem_definicoes, execucao="manual")
    print(r["resposta"] or f"[erro] {r['erro']}")
    print("\nSQL usado:")
    for c in r["consultas_sql"]:
        print(" ", " ".join(c.split()))
