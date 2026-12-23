-- Additive, read-only analytical views for Power BI.
-- Run against hospitality_demand. These views use only the isolated project
-- schema; hospitality_demand.public is not referenced or modified.
BEGIN;

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_dim_date AS
SELECT d::date AS date_key,
       extract(year FROM d)::integer AS calendar_year,
       extract(quarter FROM d)::integer AS quarter_number,
       'Q' || extract(quarter FROM d)::integer::text AS quarter_label,
       extract(month FROM d)::integer AS month_number,
       to_char(d, 'Mon') AS month_short_name,
       to_char(d, 'YYYY-MM') AS year_month,
       date_trunc('month', d)::date AS month_start,
       extract(day FROM d)::integer AS day_of_month,
       trim(to_char(d, 'Day')) AS day_name,
       extract(isodow FROM d)::integer AS iso_day_of_week,
       true AS is_synthetic
FROM generate_series(
         timestamp '2025-01-01',
         timestamp '2025-12-31',
         interval '1 day'
     ) AS calendar(d);

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_dim_month AS
SELECT d::date AS month_start,
       extract(year FROM d)::integer AS calendar_year,
       extract(quarter FROM d)::integer AS quarter_number,
       'Q' || extract(quarter FROM d)::integer::text AS quarter_label,
       extract(month FROM d)::integer AS month_number,
       to_char(d, 'YYYY-MM') AS year_month,
       to_char(d, 'Mon') AS month_short_name,
       true AS is_synthetic
FROM generate_series(
         timestamp '2025-01-01',
         timestamp '2025-12-01',
         interval '1 month'
     ) AS months(d);

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_dim_category AS
SELECT category_id,
       category_name,
       description,
       is_synthetic
FROM hospitality_analytics.categories;

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_dim_product AS
WITH product_sales AS (
    SELECT od.product_id,
           sum(od.quantity)::bigint AS completed_units_sold,
           sum(od.line_total)::numeric(14, 2) AS annual_completed_revenue,
           count(DISTINCT date_trunc('month', o.order_date))::integer AS active_sales_months,
           max(o.order_date)::date AS last_completed_sale_date
    FROM hospitality_analytics.order_details AS od
    JOIN hospitality_analytics.orders AS o ON o.order_id = od.order_id
    WHERE o.order_status = 'completed'
    GROUP BY od.product_id
),
product_metrics AS (
    SELECT p.product_id,
           p.category_id,
           c.category_name,
           p.sku,
           p.product_name,
           p.unit_cost,
           p.unit_price,
           p.is_slow_moving AS generator_slow_moving_label,
           coalesce(ps.completed_units_sold, 0)::bigint AS completed_units_sold,
           coalesce(ps.annual_completed_revenue, 0)::numeric(14, 2)
               AS annual_completed_revenue,
           coalesce(ps.active_sales_months, 0)::integer AS active_sales_months,
           ps.last_completed_sale_date,
           p.is_synthetic
    FROM hospitality_analytics.products AS p
    JOIN hospitality_analytics.categories AS c ON c.category_id = p.category_id
    LEFT JOIN product_sales AS ps ON ps.product_id = p.product_id
),
ranked_revenue AS (
    SELECT *,
           sum(annual_completed_revenue) OVER ()::numeric(14, 2) AS total_annual_revenue,
           sum(annual_completed_revenue) OVER (
               ORDER BY annual_completed_revenue DESC, product_id
               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
           )::numeric(14, 2) AS cumulative_annual_revenue,
           row_number() OVER (
               ORDER BY annual_completed_revenue DESC, product_id
           )::integer AS annual_revenue_rank
    FROM product_metrics
),
classified_revenue AS (
    SELECT *,
           CASE
               WHEN total_annual_revenue = 0 THEN 'C'
               WHEN cumulative_annual_revenue - annual_completed_revenue
                    < total_annual_revenue * 0.80 THEN 'A'
               WHEN cumulative_annual_revenue - annual_completed_revenue
                    < total_annual_revenue * 0.95 THEN 'B'
               ELSE 'C'
           END AS abc_class
    FROM ranked_revenue
),
positive_sales_quartiles AS (
    SELECT product_id,
           ntile(4) OVER (
               PARTITION BY category_id
               ORDER BY completed_units_sold, product_id
           )::integer AS category_sales_quartile
    FROM classified_revenue
    WHERE completed_units_sold > 0
)
SELECT cr.product_id,
       cr.category_id,
       cr.category_name,
       cr.sku,
       cr.product_name,
       cr.unit_cost,
       cr.unit_price,
       cr.generator_slow_moving_label,
       cr.completed_units_sold,
       cr.annual_completed_revenue,
       round(
           100.0 * cr.annual_completed_revenue / nullif(cr.total_annual_revenue, 0),
           4
       ) AS annual_revenue_share_pct,
       round(
           100.0 * cr.cumulative_annual_revenue / nullif(cr.total_annual_revenue, 0),
           4
       ) AS annual_cumulative_revenue_pct,
       cr.annual_revenue_rank,
       cr.active_sales_months,
       cr.last_completed_sale_date,
       cr.abc_class,
       psq.category_sales_quartile,
       CASE
           WHEN cr.completed_units_sold = 0 THEN 'non-moving'
           WHEN psq.category_sales_quartile = 1 THEN 'slow-moving'
           ELSE 'regular'
       END AS movement_status,
       cr.is_synthetic
FROM classified_revenue AS cr
LEFT JOIN positive_sales_quartiles AS psq USING (product_id);

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_dim_customer AS
WITH customer_orders AS (
    SELECT customer_id,
           count(*) FILTER (WHERE order_status = 'completed')::integer
               AS completed_order_count_2025,
           min(order_date) FILTER (WHERE order_status = 'completed')::date
               AS first_completed_order_date
    FROM hospitality_analytics.orders
    GROUP BY customer_id
)
SELECT c.customer_id,
       c.guest_segment,
       c.loyalty_tier,
       c.signup_date,
       coalesce(co.completed_order_count_2025, 0)::integer
           AS completed_order_count_2025,
       co.first_completed_order_date,
       date_trunc('month', co.first_completed_order_date)::date
           AS first_completed_cohort_month,
       c.is_synthetic
FROM hospitality_analytics.customers AS c
LEFT JOIN customer_orders AS co ON co.customer_id = c.customer_id;

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_fact_sales_line AS
SELECT od.order_detail_id,
       od.order_id,
       o.customer_id,
       od.product_id,
       o.order_date,
       o.order_channel,
       o.order_status,
       od.quantity,
       od.unit_price,
       od.discount_pct,
       od.line_total,
       CASE WHEN o.order_status = 'completed' THEN od.line_total ELSE 0 END
           AS completed_net_revenue,
       CASE WHEN o.order_status = 'completed' THEN od.quantity ELSE 0 END
           AS completed_units,
       (o.is_synthetic AND od.is_synthetic) AS is_synthetic
FROM hospitality_analytics.order_details AS od
JOIN hospitality_analytics.orders AS o ON o.order_id = od.order_id;

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_fact_inventory_daily AS
SELECT inventory_id,
       product_id,
       observation_date,
       opening_stock,
       receipts,
       units_sold,
       unmet_demand_units,
       closing_stock,
       stockout_flag,
       is_synthetic
FROM hospitality_analytics.inventory;

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_fact_category_monthly AS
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
    FROM hospitality_analytics.categories AS c
    CROSS JOIN months AS m
),
monthly_sales AS (
    SELECT p.category_id,
           date_trunc('month', o.order_date)::date AS month_start,
           sum(od.quantity)::bigint AS completed_units,
           sum(od.line_total)::numeric(14, 2) AS completed_net_revenue
    FROM hospitality_analytics.orders AS o
    JOIN hospitality_analytics.order_details AS od ON od.order_id = o.order_id
    JOIN hospitality_analytics.products AS p ON p.product_id = od.product_id
    WHERE o.order_status = 'completed'
    GROUP BY p.category_id, date_trunc('month', o.order_date)::date
),
monthly_series AS (
    SELECT cm.category_id,
           cm.category_name,
           cm.month_start,
           coalesce(ms.completed_units, 0)::bigint AS completed_units,
           coalesce(ms.completed_net_revenue, 0)::numeric(14, 2)
               AS completed_net_revenue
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
       sum(completed_units) OVER (PARTITION BY category_id)
           AS category_annual_completed_units,
       sum(completed_net_revenue) OVER (PARTITION BY category_id)
           AS category_annual_net_revenue,
       first_value(month_start) OVER (
           PARTITION BY category_id
           ORDER BY completed_units DESC, month_start
       ) AS category_peak_units_month,
       max(completed_units) OVER (PARTITION BY category_id)
           AS category_peak_month_units,
       true AS is_synthetic
FROM with_previous_month;

CREATE OR REPLACE VIEW hospitality_analytics.vw_dashboard_fact_customer_cohort_month AS
WITH customer_order_months AS (
    SELECT DISTINCT o.customer_id,
           date_trunc('month', o.order_date)::date AS order_month
    FROM hospitality_analytics.orders AS o
    WHERE o.order_status = 'completed'
),
customer_cohorts AS (
    SELECT customer_id,
           order_month,
           min(order_month) OVER (PARTITION BY customer_id) AS cohort_month
    FROM customer_order_months
),
cohort_sizes AS (
    SELECT cohort_month,
           count(DISTINCT customer_id)::integer AS cohort_size
    FROM customer_cohorts
    GROUP BY cohort_month
),
cohort_activity AS (
    SELECT cohort_month,
           order_month,
           count(DISTINCT customer_id)::integer AS retained_customers
    FROM customer_cohorts
    GROUP BY cohort_month, order_month
),
retention_spine AS (
    SELECT cs.cohort_month,
           cs.cohort_size,
           age.month_index,
           (
               cs.cohort_month + make_interval(months => age.month_index)
           )::date AS activity_month
    FROM cohort_sizes AS cs
    CROSS JOIN LATERAL generate_series(
        0,
        (
            (date_part('year', date '2025-12-01') - date_part('year', cs.cohort_month)) * 12
            + date_part('month', date '2025-12-01')
            - date_part('month', cs.cohort_month)
        )::integer
    ) AS age(month_index)
),
retention_rows AS (
    SELECT rs.cohort_month,
           rs.activity_month,
           rs.month_index::integer AS cohort_age_month,
           rs.cohort_size,
           coalesce(ca.retained_customers, 0)::integer AS retained_customers,
           round(
               100.0 * coalesce(ca.retained_customers, 0) / nullif(rs.cohort_size, 0),
               4
           ) AS retention_pct
    FROM retention_spine AS rs
    LEFT JOIN cohort_activity AS ca
      ON ca.cohort_month = rs.cohort_month
     AND ca.order_month = rs.activity_month
)
SELECT cohort_month,
       activity_month,
       cohort_age_month,
       cohort_size,
       retained_customers,
       retention_pct,
       sum(retained_customers) OVER (PARTITION BY cohort_age_month)
           AS eligible_cohorts_retained_customers,
       sum(cohort_size) OVER (PARTITION BY cohort_age_month)
           AS eligible_cohorts_size,
       round(
           100.0 * sum(retained_customers) OVER (PARTITION BY cohort_age_month)
           / nullif(sum(cohort_size) OVER (PARTITION BY cohort_age_month), 0),
           4
       ) AS eligible_cohorts_weighted_retention_pct,
       true AS is_synthetic
FROM retention_rows;

COMMIT;
