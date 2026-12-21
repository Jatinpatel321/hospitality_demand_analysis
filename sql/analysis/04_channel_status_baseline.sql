SET search_path TO hospitality_analytics, public;

WITH order_revenue AS (
    SELECT o.order_id,
           o.order_channel,
           o.order_status,
           coalesce(sum(od.line_total), 0)::numeric(12, 2) AS order_revenue
    FROM orders AS o
    LEFT JOIN order_details AS od ON od.order_id = o.order_id
    GROUP BY o.order_id, o.order_channel, o.order_status
)
SELECT order_channel,
       order_status,
       count(*) AS order_count,
       round(sum(order_revenue) FILTER (WHERE order_status = 'completed'), 2)
           AS completed_revenue
FROM order_revenue
GROUP BY order_channel, order_status
ORDER BY order_channel, order_status;
