-- fct_pedidos deve ter exatamente um registro por pedido da Silver.
with s as (select count(*) as n from {{ ref('stg_orders') }}),
     g as (select count(*) as n from {{ ref('fct_pedidos') }})
select s.n as silver, g.n as gold
from s cross join g
where s.n <> g.n
