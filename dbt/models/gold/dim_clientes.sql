-- Grão: um customer_id. customer_unique_id identifica a pessoa (a Olist cria um customer_id por pedido).
select
    c.customer_id,
    c.customer_unique_id,
    c.customer_city                as cidade,
    c.customer_state               as uf,
    c.customer_zip_code_prefix     as cep_prefixo,
    g.latitude,
    g.longitude
from {{ ref('stg_customers') }} c
left join {{ ref('stg_geolocation') }} g
    on g.zip_code_prefix = c.customer_zip_code_prefix
