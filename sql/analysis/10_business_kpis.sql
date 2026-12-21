-- Overall completed-order business and inventory KPIs for calendar 2025.
SET search_path TO hospitality_analytics, public;

WITH order_revenue AS (
    SELECT o.order_id,
           o.customer_id,
           o.order_status,
           coalesce(sum(od.line_total), 0)::numeric(14, 2) AS net_revenue,
           coalesce(sum(od.quantity), 0)::bigint AS units
    FROM orders AS o
    LEFT JOIN order_details AS od ON od.order_id = o.order_id
    GROUP BY o.order_id, o.customer_id, o.order_status
),
order_kpis AS (
    SELECT count(*) FILTER (WHERE order_status = 'completed')::integer AS completed_orders,
           count(*) FILTER (WHERE order_status = 'cancelled')::integer AS cancelled_orders,
           round(sum(net_revenue) FILTER (WHERE order_status = 'completed'), 2) AS completed_net_revenue,
           round(avg(net_revenue) FILTER (WHERE order_status = 'completed'), 2) AS average_order_value,
           sum(units) FILTER (WHERE order_status = 'completed')::bigint AS fulfilled_units,
           count(DISTINCT customer_id) FILTER (WHERE order_status = 'completed')::integer AS completed_customers
    FROM order_revenue
),
customer_frequency AS (
    SELECT customer_id, count(*)::integer AS completed_order_count
    FROM orders
    WHERE order_status = 'completed'
    GROUP BY customer_id
),
customer_kpis AS (
    SELECT count(*)::integer AS purchasing_customers,
           count(*) FILTER (WHERE completed_order_count > 1)::integer AS repeat_customers
    FROM customer_frequency
),
inventory_kpis AS (
    SELECT count(*)::integer AS observed_inventory_days,
           count(*) FILTER (WHERE stockout_flag)::integer AS stockout_days,
           count(*) FILTER (WHERE closing_stock = 0)::integer AS zero_closing_stock_days,
           sum(unmet_demand_units)::bigint AS unmet_demand_units,
           sum(units_sold)::bigint AS fulfilled_inventory_units,
           sum(units_sold + unmet_demand_units)::bigint AS estimated_demand_units
    FROM inventory
)
SELECT ok.completed_orders,
       ok.cancelled_orders,
       round(100.0 * ok.cancelled_orders / nullif(ok.completed_orders + ok.cancelled_orders, 0), 4)
           AS cancellation_rate_pct,
       ok.completed_customers,
       ck.repeat_customers,
       round(100.0 * ck.repeat_customers / nullif(ck.purchasing_customers, 0), 4)
           AS repeat_customer_rate_pct,
       ok.completed_net_revenue,
       ok.average_order_value,
       ok.fulfilled_units,
       ik.observed_inventory_days,
       ik.stockout_days,
       round(100.0 * ik.stockout_days / nullif(ik.observed_inventory_days, 0), 4)
           AS stockout_frequency_pct,
       ik.zero_closing_stock_days,
       ik.unmet_demand_units,
       round(
           100.0 * ik.fulfilled_inventory_units / nullif(ik.estimated_demand_units, 0),
           4
       ) AS estimated_inventory_fill_rate_pct
FROM order_kpis AS ok
CROSS JOIN customer_kpis AS ck
CROSS JOIN inventory_kpis AS ik;
