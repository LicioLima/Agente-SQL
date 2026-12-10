-- Grão: um pagamento (order_id + payment_sequential). Um pedido pode ter vários.
select
    order_id,
    payment_sequential::int              as payment_sequential,
    lower(trim(payment_type))            as payment_type,
    payment_installments::int            as payment_installments,
    payment_value::numeric(12, 2)        as payment_value
from {{ source('bronze', 'order_payments') }}
