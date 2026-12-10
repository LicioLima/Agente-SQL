-- Grão: um produto. Produtos sem categoria na origem ficam como 'sem_categoria' para não sumirem dos rankings.
select
    product_id,
    coalesce(product_category_name, 'sem_categoria')           as categoria,
    coalesce(product_category_name_english, 'no_category')     as categoria_en,
    product_photos_qty                                          as qtd_fotos,
    product_weight_g                                            as peso_g
from {{ ref('stg_products') }}
