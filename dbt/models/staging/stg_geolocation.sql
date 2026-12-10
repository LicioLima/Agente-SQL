-- Grão: um prefixo de CEP. A base original tem várias coordenadas por prefixo; usamos a média.
select
    lpad(geolocation_zip_code_prefix, 5, '0')          as zip_code_prefix,
    avg(geolocation_lat::numeric)::numeric(9, 6)       as latitude,
    avg(geolocation_lng::numeric)::numeric(9, 6)       as longitude,
    min(lower(trim(geolocation_city)))                 as city,
    min(upper(trim(geolocation_state)))                as state,
    count(*)                                           as pontos_na_origem
from {{ source('bronze', 'geolocation') }}
group by 1
