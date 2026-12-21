-- Product velocity over the complete 2025 observation year.
-- Non-moving means zero completed units. Slow-moving means the bottom
-- quartile of completed units within the product's category, among products
-- with positive sales. This relative threshold is used because no operational
-- reorder point or product-specific minimum-sales target was supplied.
SET search_path TO hospitality_analytics, public;

WITH product_activity AS (
    SELECT p.product_id,
           p.category_id,
           p.product_name,
           c.category_name,
           coalesce(
               sum(od.quantity) FILTER (WHERE o.order_id IS NOT NULL),
               0
           )::bigint AS completed_units_sold,
           count(DISTINCT date_trunc('month', o.order_date))::integer AS active_sales_months,
           max(o.order_date) AS last_completed_sale_date,
           coalesce(
               sum(od.line_total) FILTER (WHERE o.order_id IS NOT NULL),
               0
           )::numeric(14, 2) AS completed_net_revenue
    FROM products AS p
    JOIN categories AS c ON c.category_id = p.category_id
    LEFT JOIN order_details AS od ON od.product_id = p.product_id
    LEFT JOIN orders AS o
        ON o.order_id = od.order_id
       AND o.order_status = 'completed'
    GROUP BY p.product_id, p.category_id, p.product_name, c.category_name
),
positive_sales_quartiles AS (
    SELECT product_id,
           ntile(4) OVER (
               PARTITION BY category_id
               ORDER BY completed_units_sold, product_id
           ) AS category_sales_quartile
    FROM product_activity
    WHERE completed_units_sold > 0
)
SELECT product_id,
       product_name,
       category_name,
       completed_units_sold,
       active_sales_months,
       last_completed_sale_date,
       completed_net_revenue,
       category_sales_quartile,
       CASE
           WHEN completed_units_sold = 0 THEN 'non-moving'
           WHEN category_sales_quartile = 1 THEN 'slow-moving'
           ELSE 'regular'
       END AS movement_status
FROM product_activity
LEFT JOIN positive_sales_quartiles USING (product_id)
ORDER BY CASE
             WHEN completed_units_sold = 0 THEN 1
             WHEN category_sales_quartile = 1 THEN 2
             ELSE 3
         END,
         completed_units_sold,
         product_id;
