-- A soma dos meses deve reproduzir o total oficial (faturamento, frete e pedidos).
with m as (
    select sum(faturamento) as faturamento, sum(frete) as frete, sum(pedidos) as pedidos
    from {{ ref('metricas_mensais') }}
)
select m.*, o.faturamento as of_faturamento, o.frete as of_frete, o.pedidos as of_pedidos
from m cross join {{ ref('metricas_oficiais') }} o
where m.faturamento <> o.faturamento or m.frete <> o.frete or m.pedidos <> o.pedidos
