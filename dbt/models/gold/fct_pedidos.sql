-- Grão: um pedido. Cada fonte com mais de uma linha por pedido (itens, pagamentos) é agregada
-- antes da junção, para que nenhum valor seja multiplicado (hipótese H2).
with itens as (
    select
        order_id,
        count(*)            as qtd_itens,
        sum(price)          as valor_itens,
        sum(freight_value)  as valor_frete
    from {{ ref('stg_order_items') }}
    group by order_id
),

pagamentos as (
    select
        order_id,
        count(*)            as qtd_pagamentos,
        sum(payment_value)  as valor_pago
    from {{ ref('stg_order_payments') }}
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    o.purchased_at::date                                             as data_compra,
    o.order_status                                                   as status_pedido,
    {{ pedido_valido('o.order_status') }}                            as pedido_valido,
    coalesce(i.qtd_itens, 0)                                         as qtd_itens,
    coalesce(i.valor_itens, 0)                                       as valor_itens,
    coalesce(i.valor_frete, 0)                                       as valor_frete,
    coalesce(p.qtd_pagamentos, 0)                                    as qtd_pagamentos,
    coalesce(p.valor_pago, 0)                                        as valor_pago,
    o.delivered_customer_at is not null                              as entregue,
    o.estimated_delivery_date                                        as data_entrega_estimada,
    o.delivered_customer_at::date                                    as data_entrega,
    (o.delivered_customer_at::date - o.purchased_at::date)           as dias_entrega,
    case
        when o.delivered_customer_at is null then null
        else {{ entregue_com_atraso('o.delivered_customer_at', 'o.estimated_delivery_date') }}
    end                                                              as entregue_com_atraso,
    r.review_score                                                   as nota_avaliacao,
    coalesce(r.reviews_no_pedido, 0)                                 as avaliacoes_na_origem
from {{ ref('stg_orders') }} o
left join itens i       on i.order_id = o.order_id
left join pagamentos p  on p.order_id = o.order_id
left join {{ ref('stg_order_reviews') }} r on r.order_id = o.order_id
