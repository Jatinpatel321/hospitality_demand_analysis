-- Monthly completed units and net revenue for every category, including
-- zero-activity months, with month-over-month changes within each category.
SET search_path TO hospitality_analytics, public;

WITH months AS (
    SELECT generate_series(
        date '2025-01-01',
        date '2025-12-01',
        interval '1 month'
    )::date AS month_start
),
category_months AS (
    SELECT c.category_id,
           c.category_name,
           m.month_start
    FROM categories AS c
    CROSS JOIN months AS m
),
monthly_sales AS (
    SELECT p.category_id,
           date_trunc('month', o.order_date)::date AS month_start,
           sum(od.quantity)::bigint AS completed_units,
           sum(od.line_total)::numeric(14, 2) AS completed_net_revenue
    FROM orders AS o
    JOIN order_details AS od ON od.order_id = o.order_id
    JOIN products AS p ON p.product_id = od.product_id
    WHERE o.order_status = 'completed'
    GROUP BY p.category_id, date_trunc('month', o.order_date)::date
),
monthly_series AS (
    SELECT cm.category_id,
           cm.category_name,
           cm.month_start,
           coalesce(ms.completed_units, 0)::bigint AS completed_units,
           coalesce(ms.completed_net_revenue, 0)::numeric(14, 2) AS completed_net_revenue
    FROM category_months AS cm
    LEFT JOIN monthly_sales AS ms
      ON ms.category_id = cm.category_id
     AND ms.month_start = cm.month_start
),
with_previous_month AS (
    SELECT *,
           lag(completed_units) OVER (
               PARTITION BY category_id ORDER BY month_start
           ) AS previous_month_units,
           lag(completed_net_revenue) OVER (
               PARTITION BY category_id ORDER BY month_start
           ) AS previous_month_revenue
    FROM monthly_series
)
SELECT category_id,
       category_name,
       month_start,
       completed_units,
       previous_month_units,
       CASE
           WHEN previous_month_units IS NULL OR previous_month_units = 0 THEN NULL
           ELSE round(
               100.0 * (completed_units - previous_month_units)
               / previous_month_units,
               4
           )
       END AS unit_demand_mom_growth_pct,
       completed_net_revenue,
       previous_month_revenue,
       CASE
           WHEN previous_month_revenue IS NULL OR previous_month_revenue = 0 THEN NULL
           ELSE round(
               100.0 * (completed_net_revenue - previous_month_revenue)
               / previous_month_revenue,
               4
           )
       END AS revenue_mom_growth_pct,
       sum(completed_units) OVER (PARTITION BY category_id) AS category_annual_completed_units,
       sum(completed_net_revenue) OVER (PARTITION BY category_id) AS category_annual_net_revenue,
       first_value(month_start) OVER (
           PARTITION BY category_id
           ORDER BY completed_units DESC, month_start
       ) AS category_peak_units_month,
       max(completed_units) OVER (PARTITION BY category_id) AS category_peak_month_units
FROM with_previous_month
ORDER BY category_id, month_start;
