-- Grão: um pedido.
select
    order_id,
    customer_id,
    lower(trim(order_status))                         as order_status,
    order_purchase_timestamp::timestamp               as purchased_at,
    order_approved_at::timestamp                      as approved_at,
    order_delivered_carrier_date::timestamp           as delivered_carrier_at,
    order_delivered_customer_date::timestamp          as delivered_customer_at,
    order_estimated_delivery_date::timestamp::date    as estimated_delivery_date,
    _carregado_em                                     as bronze_loaded_at
from {{ source('bronze', 'orders') }}
