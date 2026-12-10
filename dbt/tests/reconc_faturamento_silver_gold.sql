-- Reconciliação Silver × Gold: o faturamento oficial deve bater, ao centavo, com a soma
-- recalculada direto da Silver. Retorna linha (falha) se houver diferença.
with silver as (
    select sum(i.price)::numeric(14, 2) as faturamento
    from {{ ref('stg_order_items') }} i
    join {{ ref('stg_orders') }} o on o.order_id = i.order_id
    where {{ pedido_valido('o.order_status') }}
)
select s.faturamento as silver, g.faturamento as gold
from silver s
cross join {{ ref('metricas_oficiais') }} g
where s.faturamento <> g.faturamento
