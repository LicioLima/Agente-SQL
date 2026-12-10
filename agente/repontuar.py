"""Recalcula o placar de um CSV de avaliação já gravado, sem chamar o modelo."""
import csv, json, sys
from avaliar import PERGUNTAS, acertou, calcular_gabarito

perguntas = json.loads(PERGUNTAS.read_text(encoding="utf-8"))
calcular_gabarito(perguntas)
for arq in sys.argv[1:]:
    linhas = {int(l["id"]): l for l in csv.DictReader(open(arq, encoding="utf-8-sig"), delimiter=";")}
    erros = [p for p in perguntas if not acertou(p, linhas[p["id"]]["resposta_agente"])]
    print(f"{arq}: {len(perguntas) - len(erros)}/{len(perguntas)}")
    for p in erros:
        print(f"   {p['id']} esperado={p['gabarito']} agente={linhas[p['id']]['resposta_agente']}")
