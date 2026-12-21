-- ABC product classification by completed-order net revenue.
-- Boundary rule: a product stays in the class whose cumulative contribution
-- it starts in, so the SKU crossing 80% remains A and the SKU crossing 95%
-- remains B. Zero-revenue SKUs are retained and fall into C.
SET search_path TO hospitality_analytics, public;

WITH product_revenue AS (
    SELECT p.product_id,
           p.product_name,
           c.category_name,
           coalesce(r.net_revenue, 0)::numeric(14, 2) AS net_revenue
    FROM products AS p
    JOIN categories AS c ON c.category_id = p.category_id
    LEFT JOIN (
        SELECT od.product_id,
               sum(od.line_total)::numeric(14, 2) AS net_revenue
        FROM order_details AS od
        JOIN orders AS o ON o.order_id = od.order_id
        WHERE o.order_status = 'completed'
        GROUP BY od.product_id
    ) AS r ON r.product_id = p.product_id
),
cumulative_revenue AS (
    SELECT product_id,
           product_name,
           category_name,
           net_revenue,
           sum(net_revenue) OVER () AS total_revenue,
           sum(net_revenue) OVER (
               ORDER BY net_revenue DESC, product_id
               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
           ) AS cumulative_revenue
    FROM product_revenue
),
classified AS (
    SELECT *,
           CASE
               WHEN total_revenue = 0 THEN 'C'
               WHEN cumulative_revenue - net_revenue < total_revenue * 0.80 THEN 'A'
               WHEN cumulative_revenue - net_revenue < total_revenue * 0.95 THEN 'B'
               ELSE 'C'
           END AS abc_class
    FROM cumulative_revenue
)
SELECT product_id,
       product_name,
       category_name,
       net_revenue,
       round(100 * net_revenue / nullif(total_revenue, 0), 4) AS revenue_share_pct,
       round(100 * cumulative_revenue / nullif(total_revenue, 0), 4) AS cumulative_revenue_pct,
       abc_class,
       count(*) OVER (PARTITION BY abc_class) AS class_product_count,
       sum(net_revenue) OVER (PARTITION BY abc_class) AS class_net_revenue,
       round(
           100 * sum(net_revenue) OVER (PARTITION BY abc_class)
           / nullif(total_revenue, 0),
           4
       ) AS class_revenue_share_pct
FROM classified
ORDER BY net_revenue DESC, product_id;
