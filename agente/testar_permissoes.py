"""RNF05: prova que o usuário do agente lê a Gold e não consegue ler a Silver nem alterar dados."""
from conexao import conectar_agente

TESTES = [
    ("Ler a Gold", "select faturamento from gold.metricas_oficiais", True),
    ("Ler a Silver", "select count(*) from silver.stg_orders", False),
    ("Ler a Bronze", "select count(*) from bronze.orders", False),
    ("Apagar dados da Gold", "delete from gold.metricas_oficiais", False),
    ("Alterar dados da Gold", "update gold.fct_pedidos set valor_itens = 0", False),
    ("Inserir dados na Gold", "insert into gold.dim_datas (data) values ('2030-01-01')", False),
    ("Criar tabela na Gold", "create table gold.teste (x int)", False),
    ("Apagar tabela da Gold", "drop table gold.dim_datas", False),
    ("Ler o log do agente", "select count(*) from audit.agente_log", False),
]

ok_total = True
with conectar_agente(somente_leitura=False) as conn:
    for nome, sql, deve_funcionar in TESTES:
        try:
            conn.execute(sql).fetchall() if sql.startswith("select") else conn.execute(sql)
            resultado = "permitido"
        except Exception as e:
            resultado = "negado (" + type(e).__name__ + ")"
        esperado = "permitido" if deve_funcionar else "negado"
        ok = resultado.startswith(esperado)
        ok_total &= ok
        print(f"{'OK  ' if ok else 'FALHA'} {nome:<24} esperado: {esperado:<10} obtido: {resultado}")

print("\nResultado:", "todas as permissões conforme o esperado" if ok_total else "HÁ PERMISSÕES INCORRETAS")
raise SystemExit(0 if ok_total else 1)
