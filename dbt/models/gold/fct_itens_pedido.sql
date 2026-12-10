-- Grão: um item de pedido (order_id + order_item_id). Base do faturamento e dos rankings.
select
    i.order_id,
    i.order_item_id,
    o.purchased_at::date                         as data_compra,
    o.customer_id,
    i.seller_id,
    i.product_id,
    o.order_status                               as status_pedido,
    {{ pedido_valido('o.order_status') }}        as pedido_valido,
    i.price                                      as preco,
    i.freight_value                              as frete
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o
    on o.order_id = i.order_id
