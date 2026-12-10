-- Grão: um mês de compra (ano_mes). As cinco métricas oficiais e o frete, calculados pelas regras de
-- macros/regras_metricas.sql e documentados em models/gold/_metricas.md.
select
    to_char(data_compra, 'YYYY-MM')                                               as ano_mes,
    count(*) filter (where pedido_valido and qtd_itens > 0)                       as pedidos,
    coalesce(sum(valor_itens) filter (where pedido_valido), 0)::numeric(14, 2)    as faturamento,
    coalesce(sum(valor_frete) filter (where pedido_valido), 0)::numeric(14, 2)    as frete,
    round(
        sum(valor_itens) filter (where pedido_valido)
        / nullif(count(*) filter (where pedido_valido and qtd_itens > 0), 0), 2
    )                                                                              as ticket_medio,
    count(*) filter (where entregue)                                              as pedidos_entregues,
    count(*) filter (where entregue_com_atraso)                                   as pedidos_atrasados,
    round(
        100.0 * count(*) filter (where entregue_com_atraso)
        / nullif(count(*) filter (where entregue), 0), 2
    )                                                                              as pct_atraso,
    count(nota_avaliacao)                                                         as avaliacoes,
    round(avg(nota_avaliacao), 4)                                                 as nota_media
from {{ ref('fct_pedidos') }}
group by 1
