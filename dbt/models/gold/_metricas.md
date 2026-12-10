{% docs __overview__ %}
# Métricas Governadas — Olist

Projeto Aplicado da Pós-graduação em Engenharia e Arquitetura de Dados com IA (XP Educação).

- **bronze**: CSVs da Olist como chegaram (carga em Python, fora do dbt).
- **silver** (`stg_*`): dados tipados, padronizados e deduplicados.
- **gold**: dimensões (`dim_*`), fatos (`fct_*`) e métricas oficiais (`metricas_*`).

As regras das métricas ficam em `macros/regras_metricas.sql` e estão descritas abaixo.
Os testes de reconciliação em `tests/` interrompem o pipeline com erro se a Gold divergir da Silver.
{% enddocs %}

{% docs pedido_valido %}
**Pedido válido**: pedido cujo status não é `canceled` nem `unavailable`.
Pedidos `shipped`, `invoiced`, `processing`, `created` e `approved` contam como venda.
{% enddocs %}

{% docs faturamento %}
**Faturamento (oficial)**: soma do preço dos itens (`price`) dos pedidos válidos, **sem frete**.
Não usa a soma dos pagamentos, que inclui juros de parcelamento e vouchers.
Na base inteira: regra D da Sprint 1.
{% enddocs %}

{% docs frete %}
**Frete**: soma do `freight_value` dos itens dos pedidos válidos. É publicado separado do faturamento.
{% enddocs %}

{% docs pedidos %}
**Pedidos**: quantidade de pedidos válidos com pelo menos um item.
{% enddocs %}

{% docs ticket_medio %}
**Ticket médio**: faturamento dividido por pedidos (sem frete).
{% enddocs %}

{% docs pct_atraso %}
**Percentual de atraso**: pedidos entregues depois da data estimada, dividido pelos pedidos entregues, × 100.
Compara a data de entrega ao cliente com a data estimada informada na compra.
Pedidos não entregues ficam fora do cálculo.
{% enddocs %}

{% docs nota_media %}
**Nota média**: média da nota (1 a 5) considerando **uma avaliação por pedido**, a mais recente.
{% enddocs %}
