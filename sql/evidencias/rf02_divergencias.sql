-- RF02 – Evidência do problema: a mesma métrica muda conforme a regra usada.
-- Roda sobre a Silver (dbt) e a Bronze. Uso:
--   docker compose run --rm runner psql -f sql/evidencias/rf02_divergencias.sql

\pset footer off
\echo
\echo '=== 1. FATURAMENTO: cinco definições possíveis ==='

WITH itens_por_pedido AS (
    SELECT order_id,
           SUM(price)                 AS preco,
           SUM(price + freight_value) AS preco_com_frete
    FROM silver.stg_order_items
    GROUP BY order_id
),
pagos_por_pedido AS (
    SELECT order_id, SUM(payment_value) AS pago
    FROM silver.stg_order_payments
    GROUP BY order_id
),
base AS (
    SELECT o.order_id,
           o.order_status,
           o.order_status NOT IN ('canceled', 'unavailable') AS pedido_valido,
           COALESCE(i.preco, 0)           AS preco,
           COALESCE(i.preco_com_frete, 0) AS preco_com_frete,
           COALESCE(p.pago, 0)            AS pago
    FROM silver.stg_orders o
    LEFT JOIN itens_por_pedido i ON i.order_id = o.order_id
    LEFT JOIN pagos_por_pedido p ON p.order_id = o.order_id
),
definicoes AS (
    SELECT 1 AS ordem, 'A. Soma dos pagamentos, todos os pedidos'          AS definicao, SUM(pago)            AS valor FROM base
    UNION ALL
    SELECT 2, 'B. Preço + frete, todos os pedidos',                                   SUM(preco_com_frete)        FROM base
    UNION ALL
    SELECT 3, 'C. Preço sem frete, todos os pedidos',                                 SUM(preco)                  FROM base
    UNION ALL
    SELECT 4, 'D. Preço sem frete, pedidos válidos (PROPOSTA OFICIAL)',               SUM(preco) FILTER (WHERE pedido_valido) FROM base
    UNION ALL
    SELECT 5, 'E. Preço sem frete, só pedidos entregues',                             SUM(preco) FILTER (WHERE order_status = 'delivered') FROM base
)
SELECT d.definicao,
       TO_CHAR(d.valor, 'FM999G999G999D00')                                           AS valor_rs,
       TO_CHAR(d.valor - oficial.valor, 'FM999G999G990D00')                           AS diferenca_rs,
       ROUND(100.0 * (d.valor - oficial.valor) / NULLIF(oficial.valor, 0), 2) || '%'  AS diferenca_pct
FROM definicoes d
CROSS JOIN (SELECT valor FROM definicoes WHERE ordem = 4) oficial
ORDER BY d.ordem;

\echo
\echo '=== 2. TICKET MÉDIO: com e sem frete (pedidos válidos) ==='

WITH pedidos AS (
    SELECT o.order_id,
           SUM(i.price)                   AS preco,
           SUM(i.price + i.freight_value) AS preco_com_frete
    FROM silver.stg_orders o
    JOIN silver.stg_order_items i ON i.order_id = o.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY o.order_id
)
SELECT 'Sem frete (PROPOSTA OFICIAL)' AS definicao, ROUND(AVG(preco), 2) AS ticket_medio_rs,
       ROUND(AVG(preco_com_frete), 2) AS ticket_com_frete_rs
FROM pedidos;

\echo
\echo '=== 3. JUNÇÃO ERRADA: itens x pagamentos sem respeitar o grão ==='
-- Juntar itens e pagamentos direto pelo order_id multiplica as linhas de pedidos
-- com mais de um item e mais de um pagamento.

SELECT 'Correto: soma dos itens'                                AS calculo,
       TO_CHAR(SUM(price), 'FM999G999G999D00')                  AS faturamento_rs
FROM silver.stg_order_items
UNION ALL
SELECT 'Errado: soma dos itens após JOIN com pagamentos',
       TO_CHAR(SUM(i.price), 'FM999G999G999D00')
FROM silver.stg_order_items i
JOIN silver.stg_order_payments p ON p.order_id = i.order_id;

\echo
\echo '=== 4. NOTA MÉDIA: com e sem deduplicação das avaliações ==='

SELECT definicao, avaliacoes, nota_media FROM (
    SELECT 1 AS ordem, 'Todas as avaliações (bronze, sem deduplicar)' AS definicao,
           COUNT(*) AS avaliacoes, ROUND(AVG(review_score::int), 4) AS nota_media
    FROM bronze.order_reviews
    UNION ALL
    SELECT 2, 'Uma por pedido, a mais recente (PROPOSTA OFICIAL)',
           COUNT(*), ROUND(AVG(review_score), 4)
    FROM silver.stg_order_reviews
) t ORDER BY ordem;

\echo
\echo '=== 5. TAMANHO DO PROBLEMA ==='

SELECT situacao, pedidos FROM (
    SELECT 1 AS ordem, 'Pedidos com mais de um item' AS situacao, COUNT(*) AS pedidos
    FROM (SELECT order_id FROM silver.stg_order_items GROUP BY order_id HAVING COUNT(*) > 1) x
    UNION ALL
    SELECT 2, 'Pedidos com mais de um pagamento', COUNT(*)
    FROM (SELECT order_id FROM silver.stg_order_payments GROUP BY order_id HAVING COUNT(*) > 1) x
    UNION ALL
    SELECT 3, 'Pedidos com mais de uma avaliação', COUNT(*)
    FROM silver.stg_order_reviews WHERE reviews_no_pedido > 1
    UNION ALL
    SELECT 4, 'Pedidos cancelados ou indisponíveis', COUNT(*)
    FROM silver.stg_orders WHERE order_status IN ('canceled', 'unavailable')
) t ORDER BY ordem;
