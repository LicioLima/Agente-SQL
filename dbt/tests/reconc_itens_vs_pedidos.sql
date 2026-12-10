-- Grão: a soma dos itens (fct_itens_pedido) deve ser igual à soma agregada por pedido (fct_pedidos).
-- Diferença indica valor duplicado ou perdido na junção.
with a as (
    select sum(preco) as v from {{ ref('fct_itens_pedido') }} where pedido_valido
), b as (
    select sum(valor_itens) as v from {{ ref('fct_pedidos') }} where pedido_valido
)
select a.v as itens, b.v as pedidos
from a cross join b
where a.v <> b.v
