"""RF07: avalia o agente com 30 perguntas e gabarito calculado direto na Gold.
RF08: com --sem-definicoes, roda o mesmo teste sem passar as definições das métricas.

Uso:  python agente/avaliar.py                 (com definições)
      python agente/avaliar.py --sem-definicoes
      python agente/avaliar.py --so-gabarito   (só calcula e mostra o gabarito, sem chamar o modelo)
"""
import argparse
import csv
import json
import re
import unicodedata
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from conexao import conectar_admin

RAIZ = Path(__file__).resolve().parent.parent
PERGUNTAS = Path(__file__).with_name("perguntas.json")
SAIDA = RAIZ / "docs" / "evidencias" / "sprint3"


def calcular_gabarito(perguntas: list) -> None:
    with conectar_admin() as conn:
        for p in perguntas:
            valor = conn.execute(p["gabarito_sql"]).fetchone()[0]
            p["gabarito"] = float(valor) if isinstance(valor, (Decimal, int, float)) else str(valor)


def extrair_resposta(texto: str) -> str:
    achados = re.findall(r"RESPOSTA:\s*(.+)", texto or "", flags=re.I)
    return achados[-1].strip() if achados else ""


def normalizar(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9_-]", "", s)


def para_numero(s: str) -> float | None:
    m = re.search(r"-?\d[\d.,]*", s or "")
    if not m:
        return None
    n = m.group(0).rstrip(".,")
    if "," in n and "." in n:  # 13.494.400,74 -> formato brasileiro
        n = n.replace(".", "").replace(",", ".")
    elif "," in n:
        n = n.replace(",", ".")
    try:
        return float(n)
    except ValueError:
        return None


def acertou(p: dict, resposta: str) -> bool:
    if p["tipo"] == "texto":
        return normalizar(p["gabarito"]) == normalizar(resposta) or normalizar(p["gabarito"]) in normalizar(resposta)
    valor = para_numero(resposta)
    if valor is None:
        return False
    # Contagens: valor exato. Decimais: aceita só arredondamento, com no mínimo 2 casas.
    esperado = float(p["gabarito"])
    if esperado.is_integer():
        return valor == esperado
    m = re.search(r"[.,](\d+)\D*$", resposta)
    casas = max(2, len(m.group(1)) if m else 0)
    return abs(round(esperado, casas) - valor) < 1e-6


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem-definicoes", action="store_true")
    ap.add_argument("--so-gabarito", action="store_true")
    args = ap.parse_args()

    perguntas = json.loads(PERGUNTAS.read_text(encoding="utf-8"))
    calcular_gabarito(perguntas)
    if args.so_gabarito:
        for p in perguntas:
            print(f"{p['id']:>2}  {p['gabarito']!s:<16}  {p['pergunta']}")
        return

    from agente import perguntar  # importado só aqui: o gabarito não precisa da API

    com_def = not args.sem_definicoes
    execucao = f"avaliacao_{'com' if com_def else 'sem'}_definicoes_{datetime.now():%Y%m%d_%H%M}"
    linhas = []
    for p in perguntas:
        r = perguntar(p["pergunta"], com_definicoes=com_def, execucao=execucao)
        resposta = extrair_resposta(r["resposta"])
        ok = acertou(p, resposta)
        linhas.append({
            "id": p["id"], "grupo": p["grupo"], "pergunta": p["pergunta"], "gabarito": p["gabarito"],
            "resposta_agente": resposta, "acertou": ok, "segundos": r["segundos"],
            "tokens_entrada": r["tokens_entrada"], "tokens_saida": r["tokens_saida"], "erro": r["erro"] or "",
        })
        print(f"{p['id']:>2} {'OK  ' if ok else 'ERRO'} esperado={p['gabarito']!s:<14} agente={resposta}")

    acertos = sum(l["acertou"] for l in linhas)
    SAIDA.mkdir(parents=True, exist_ok=True)
    arquivo = SAIDA / f"{execucao}.csv"
    with arquivo.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=";")
        w.writeheader()
        w.writerows(linhas)

    print(f"\nAcertos: {acertos}/{len(linhas)} ({100 * acertos / len(linhas):.1f}%)")
    for g in dict.fromkeys(l["grupo"] for l in linhas):
        do_grupo = [l for l in linhas if l["grupo"] == g]
        print(f"  {g:<18} {sum(l['acertou'] for l in do_grupo)}/{len(do_grupo)}")
    print(f"Tempo médio: {sum(l['segundos'] for l in linhas) / len(linhas):.1f}s por pergunta")
    print(f"Tokens: {sum(l['tokens_entrada'] for l in linhas)} entrada, {sum(l['tokens_saida'] for l in linhas)} saída")
    print(f"Detalhes: {arquivo.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
