-- Grão: um customer_id (a Olist gera um customer_id por pedido; a pessoa é customer_unique_id).
select
    customer_id,
    customer_unique_id,
    lpad(customer_zip_code_prefix, 5, '0')   as customer_zip_code_prefix,
    lower(trim(customer_city))               as customer_city,
    upper(trim(customer_state))              as customer_state
from {{ source('bronze', 'customers') }}
