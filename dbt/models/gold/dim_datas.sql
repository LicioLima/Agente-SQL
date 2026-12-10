-- Grão: um dia, do primeiro ao último pedido da base.
with limites as (
    select min(purchased_at)::date as inicio, max(purchased_at)::date as fim
    from {{ ref('stg_orders') }}
)

select
    d::date                                   as data,
    extract(year from d)::int                 as ano,
    extract(quarter from d)::int              as trimestre,
    extract(month from d)::int                as mes,
    to_char(d, 'YYYY-MM')                     as ano_mes,
    extract(isodow from d)::int               as dia_semana,
    extract(isodow from d) in (6, 7)          as fim_de_semana
from limites, generate_series(limites.inicio, limites.fim, interval '1 day') as d
