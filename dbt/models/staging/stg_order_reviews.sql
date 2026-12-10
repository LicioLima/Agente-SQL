-- Grão: um pedido. A Olist tem pedidos com mais de uma avaliação (e review_id repetido entre pedidos);
-- mantemos a avaliação mais recente de cada pedido (regra da Tabela 9 do relatório).
with avaliacoes as (
    select
        review_id,
        order_id,
        review_score::int                        as review_score,
        nullif(trim(review_comment_title), '')   as review_comment_title,
        nullif(trim(review_comment_message), '') as review_comment_message,
        review_creation_date::timestamp          as review_created_at,
        review_answer_timestamp::timestamp       as review_answered_at
    from {{ source('bronze', 'order_reviews') }}
),

ordenadas as (
    select
        *,
        count(*)     over (partition by order_id)  as reviews_no_pedido,
        row_number() over (
            partition by order_id
            order by review_answered_at desc nulls last, review_created_at desc nulls last, review_id desc
        ) as ordem
    from avaliacoes
)

select
    order_id,
    review_id,
    review_score,
    review_comment_title,
    review_comment_message,
    review_comment_message is not null as has_comment,
    review_created_at,
    review_answered_at,
    reviews_no_pedido
from ordenadas
where ordem = 1
