-- Purchase cohorts are based on each customer's first completed-order month
-- inside the 2025 observation window (not signup date or pre-2025 history).
-- Retention denominator is the distinct cohort size; retained means at least
-- one completed order in that cohort-age month.
SET search_path TO hospitality_analytics, public;

WITH customer_order_months AS (
    SELECT DISTINCT o.customer_id,
           date_trunc('month', o.order_date)::date AS order_month
    FROM orders AS o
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
               cs.cohort_month
               + make_interval(months => age.month_index)
           )::date AS activity_month
    FROM cohort_sizes AS cs
    CROSS JOIN LATERAL generate_series(
        0,
        (
            (date_part('year', date '2025-12-01') - date_part('year', cs.cohort_month)) * 12
            + date_part('month', date '2025-12-01') - date_part('month', cs.cohort_month)
        )::integer
    ) AS age(month_index)
),
retention_rows AS (
    SELECT rs.cohort_month,
           rs.activity_month,
           rs.month_index AS cohort_age_month,
           rs.cohort_size,
           coalesce(ca.retained_customers, 0) AS retained_customers,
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
       sum(retained_customers) OVER (PARTITION BY cohort_age_month) AS eligible_cohorts_retained_customers,
       sum(cohort_size) OVER (PARTITION BY cohort_age_month) AS eligible_cohorts_size,
       round(
           100.0 * sum(retained_customers) OVER (PARTITION BY cohort_age_month)
           / nullif(sum(cohort_size) OVER (PARTITION BY cohort_age_month), 0),
           4
       ) AS eligible_cohorts_weighted_retention_pct
FROM retention_rows
ORDER BY cohort_month, cohort_age_month;
