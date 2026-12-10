-- Grão: um vendedor.
select
    s.seller_id,
    s.seller_city                  as cidade,
    s.seller_state                 as uf,
    s.seller_zip_code_prefix       as cep_prefixo,
    g.latitude,
    g.longitude
from {{ ref('stg_sellers') }} s
left join {{ ref('stg_geolocation') }} g
    on g.zip_code_prefix = s.seller_zip_code_prefix
