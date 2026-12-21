SET search_path TO hospitality_analytics, public;

WITH completed_sales AS (
    SELECT date_trunc('month', o.order_date)::date AS month_start,
           o.order_id,
           od.quantity,
           od.line_total
    FROM orders AS o
    JOIN order_details AS od ON od.order_id = o.order_id
    WHERE o.order_status = 'completed'
)
SELECT month_start,
       count(DISTINCT order_id) AS completed_orders,
       sum(quantity) AS units_ordered,
       round(sum(line_total), 2) AS net_revenue
FROM completed_sales
GROUP BY month_start
ORDER BY month_start;
