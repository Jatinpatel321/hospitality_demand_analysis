\set ON_ERROR_STOP on
BEGIN READ ONLY;

SELECT 'source_records' AS check_group,
       'categories' AS item,
       count(*)::bigint AS actual_rows
FROM hospitality_analytics.categories
UNION ALL
SELECT 'source_records', 'products', count(*) FROM hospitality_analytics.products
UNION ALL
SELECT 'source_records', 'customers', count(*) FROM hospitality_analytics.customers
UNION ALL
SELECT 'source_records', 'orders', count(*) FROM hospitality_analytics.orders
UNION ALL
SELECT 'source_records', 'order_details', count(*) FROM hospitality_analytics.order_details
UNION ALL
SELECT 'source_records', 'inventory', count(*) FROM hospitality_analytics.inventory
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_dim_date',
       count(*) FROM hospitality_analytics.vw_dashboard_dim_date
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_dim_month',
       count(*) FROM hospitality_analytics.vw_dashboard_dim_month
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_dim_category',
       count(*) FROM hospitality_analytics.vw_dashboard_dim_category
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_dim_product',
       count(*) FROM hospitality_analytics.vw_dashboard_dim_product
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_dim_customer',
       count(*) FROM hospitality_analytics.vw_dashboard_dim_customer
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_fact_sales_line',
       count(*) FROM hospitality_analytics.vw_dashboard_fact_sales_line
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_fact_inventory_daily',
       count(*) FROM hospitality_analytics.vw_dashboard_fact_inventory_daily
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_fact_category_monthly',
       count(*) FROM hospitality_analytics.vw_dashboard_fact_category_monthly
UNION ALL
SELECT 'dashboard_view_rows', 'vw_dashboard_fact_customer_cohort_month',
       count(*) FROM hospitality_analytics.vw_dashboard_fact_customer_cohort_month
ORDER BY check_group, item;

SELECT count(DISTINCT order_id) FILTER (WHERE order_status = 'completed')
           AS completed_orders,
       count(DISTINCT order_id) FILTER (WHERE order_status = 'cancelled')
           AS cancelled_orders,
       round(sum(completed_net_revenue), 2) AS completed_net_revenue,
       sum(completed_units) AS completed_units,
       count(DISTINCT customer_id) FILTER (WHERE order_status = 'completed')
           AS completed_customers
FROM hospitality_analytics.vw_dashboard_fact_sales_line;

SELECT abc_class,
       count(*) AS product_count,
       sum(annual_completed_revenue)::numeric(14, 2) AS annual_revenue
FROM hospitality_analytics.vw_dashboard_dim_product
GROUP BY abc_class
ORDER BY abc_class;

SELECT movement_status,
       count(*) AS product_count
FROM hospitality_analytics.vw_dashboard_dim_product
GROUP BY movement_status
ORDER BY movement_status;

SELECT count(*) FILTER (WHERE stockout_flag) AS stockout_product_days,
       count(*) FILTER (WHERE closing_stock = 0) AS zero_closing_stock_observations,
       sum(unmet_demand_units) AS unmet_demand_units,
       sum(units_sold) AS fulfilled_units,
       sum(units_sold + unmet_demand_units) AS estimated_demand_units,
       round(
           100.0 * sum(units_sold)
           / nullif(sum(units_sold + unmet_demand_units), 0),
           4
       ) AS estimated_fill_rate_pct,
       round(
           100.0 * count(*) FILTER (WHERE stockout_flag) / nullif(count(*), 0),
           4
       ) AS stockout_frequency_pct
FROM hospitality_analytics.vw_dashboard_fact_inventory_daily;

SELECT sum(completed_units) AS category_month_completed_units,
       sum(completed_net_revenue)::numeric(14, 2) AS category_month_completed_revenue,
       count(*) AS category_month_rows
FROM hospitality_analytics.vw_dashboard_fact_category_monthly;

SELECT max(eligible_cohorts_retained_customers) AS age_1_retained_customers,
       max(eligible_cohorts_size) AS age_1_eligible_cohort_customers,
       max(eligible_cohorts_weighted_retention_pct) AS age_1_weighted_retention_pct
FROM hospitality_analytics.vw_dashboard_fact_customer_cohort_month
WHERE cohort_age_month = 1;

DO $dashboard_validation$
DECLARE
    v_count bigint;
    v_revenue numeric;
    v_completed_orders bigint;
    v_cancelled_orders bigint;
    v_stockout_days bigint;
    v_zero_closing bigint;
    v_unmet_units bigint;
    v_age1_retained bigint;
    v_age1_eligible bigint;
    v_age1_retention numeric;
    v_a_count bigint;
    v_b_count bigint;
    v_c_count bigint;
    v_slow_count bigint;
    v_regular_count bigint;
    v_nonmoving_count bigint;
    v_month_units bigint;
    v_month_revenue numeric;
BEGIN
    IF current_database() <> 'hospitality_demand' THEN
        RAISE EXCEPTION 'Unexpected database: %', current_database();
    END IF;

    SELECT count(*) INTO v_count FROM hospitality_analytics.vw_dashboard_dim_date;
    IF v_count <> 365 THEN
        RAISE EXCEPTION 'Expected 365 date rows; found %', v_count;
    END IF;

    SELECT count(*) INTO v_count FROM hospitality_analytics.vw_dashboard_dim_month;
    IF v_count <> 12 THEN
        RAISE EXCEPTION 'Expected 12 month rows; found %', v_count;
    END IF;

    SELECT count(*) INTO v_count FROM hospitality_analytics.vw_dashboard_dim_category;
    IF v_count <> 8 THEN
        RAISE EXCEPTION 'Expected 8 category rows; found %', v_count;
    END IF;

    SELECT count(*) INTO v_count FROM hospitality_analytics.vw_dashboard_dim_product;
    IF v_count <> 100 THEN
        RAISE EXCEPTION 'Expected 100 product rows; found %', v_count;
    END IF;

    SELECT count(*) INTO v_count FROM hospitality_analytics.vw_dashboard_dim_customer;
    IF v_count <> 500 THEN
        RAISE EXCEPTION 'Expected 500 customer rows; found %', v_count;
    END IF;

    SELECT count(*) INTO v_count FROM hospitality_analytics.vw_dashboard_fact_sales_line;
    IF v_count <> 15000 THEN
        RAISE EXCEPTION 'Expected 15,000 sales-line rows; found %', v_count;
    END IF;

    SELECT count(*) INTO v_count FROM hospitality_analytics.vw_dashboard_fact_inventory_daily;
    IF v_count <> 36500 THEN
        RAISE EXCEPTION 'Expected 36,500 inventory rows; found %', v_count;
    END IF;

    SELECT count(*) INTO v_count FROM hospitality_analytics.vw_dashboard_fact_category_monthly;
    IF v_count <> 96 THEN
        RAISE EXCEPTION 'Expected 96 category-month rows; found %', v_count;
    END IF;

    SELECT count(*) INTO v_count
    FROM hospitality_analytics.vw_dashboard_fact_customer_cohort_month;
    IF v_count <> 78 THEN
        RAISE EXCEPTION 'Expected 78 observable cohort-month rows; found %', v_count;
    END IF;

    SELECT count(*) - count(DISTINCT date_key)
    INTO v_count
    FROM hospitality_analytics.vw_dashboard_dim_date;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Date dimension contains duplicate keys';
    END IF;

    SELECT count(*) - count(DISTINCT product_id)
    INTO v_count
    FROM hospitality_analytics.vw_dashboard_dim_product;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Product dimension contains duplicate keys';
    END IF;

    SELECT count(*) - count(DISTINCT customer_id)
    INTO v_count
    FROM hospitality_analytics.vw_dashboard_dim_customer;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Customer dimension contains duplicate keys';
    END IF;

    SELECT count(*) - count(DISTINCT order_detail_id)
    INTO v_count
    FROM hospitality_analytics.vw_dashboard_fact_sales_line;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Sales-line view duplicates order-detail grain';
    END IF;

    SELECT count(*) - count(DISTINCT (product_id, observation_date))
    INTO v_count
    FROM hospitality_analytics.vw_dashboard_fact_inventory_daily;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Inventory view duplicates product-day grain';
    END IF;

    SELECT count(*) - count(DISTINCT (category_id, month_start))
    INTO v_count
    FROM hospitality_analytics.vw_dashboard_fact_category_monthly;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Category-month view duplicates category-month grain';
    END IF;

    SELECT count(*) - count(DISTINCT (cohort_month, activity_month))
    INTO v_count
    FROM hospitality_analytics.vw_dashboard_fact_customer_cohort_month;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Cohort view duplicates cohort/activity-month grain';
    END IF;

    WITH ranked AS (
        SELECT product_id,
               annual_completed_revenue,
               sum(annual_completed_revenue) OVER () AS total_revenue,
               sum(annual_completed_revenue) OVER (
                   ORDER BY annual_completed_revenue DESC, product_id
                   ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
               ) AS cumulative_revenue
        FROM hospitality_analytics.vw_dashboard_dim_product
    ),
    expected AS (
        SELECT product_id,
               CASE
                   WHEN total_revenue = 0 THEN 'C'
                   WHEN cumulative_revenue - annual_completed_revenue
                        < total_revenue * 0.80 THEN 'A'
                   WHEN cumulative_revenue - annual_completed_revenue
                        < total_revenue * 0.95 THEN 'B'
                   ELSE 'C'
               END AS expected_class
        FROM ranked
    )
    SELECT count(*) INTO v_count
    FROM hospitality_analytics.vw_dashboard_dim_product AS p
    JOIN expected AS e USING (product_id)
    WHERE p.abc_class IS DISTINCT FROM e.expected_class;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'ABC classes differ from the 80%%/95%% boundary-crossing rule';
    END IF;

    WITH positive_sales AS (
        SELECT product_id,
               ntile(4) OVER (
                   PARTITION BY category_id
                   ORDER BY completed_units_sold, product_id
               ) AS category_quartile
        FROM hospitality_analytics.vw_dashboard_dim_product
        WHERE completed_units_sold > 0
    )
    SELECT count(*) INTO v_count
    FROM hospitality_analytics.vw_dashboard_dim_product AS p
    LEFT JOIN positive_sales AS q USING (product_id)
    WHERE p.movement_status IS DISTINCT FROM
        CASE
            WHEN p.completed_units_sold = 0 THEN 'non-moving'
            WHEN q.category_quartile = 1 THEN 'slow-moving'
            ELSE 'regular'
        END;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Movement labels differ from the category-relative quartile rule';
    END IF;

    SELECT count(*) FILTER (WHERE abc_class = 'A'),
           count(*) FILTER (WHERE abc_class = 'B'),
           count(*) FILTER (WHERE abc_class = 'C')
    INTO v_a_count, v_b_count, v_c_count
    FROM hospitality_analytics.vw_dashboard_dim_product;
    IF v_a_count <> 34 OR v_b_count <> 30 OR v_c_count <> 36 THEN
        RAISE EXCEPTION 'ABC count reconciliation failed: A %, B %, C %',
            v_a_count, v_b_count, v_c_count;
    END IF;

    SELECT count(*) FILTER (WHERE movement_status = 'slow-moving'),
           count(*) FILTER (WHERE movement_status = 'regular'),
           count(*) FILTER (WHERE movement_status = 'non-moving')
    INTO v_slow_count, v_regular_count, v_nonmoving_count
    FROM hospitality_analytics.vw_dashboard_dim_product;
    IF v_slow_count <> 28 OR v_regular_count <> 72 OR v_nonmoving_count <> 0 THEN
        RAISE EXCEPTION
            'Movement count reconciliation failed: slow %, regular %, non-moving %',
            v_slow_count, v_regular_count, v_nonmoving_count;
    END IF;

    SELECT count(DISTINCT order_id) FILTER (WHERE order_status = 'completed'),
           count(DISTINCT order_id) FILTER (WHERE order_status = 'cancelled'),
           round(sum(completed_net_revenue), 2)
    INTO v_completed_orders, v_cancelled_orders, v_revenue
    FROM hospitality_analytics.vw_dashboard_fact_sales_line;

    IF v_completed_orders <> 4874 OR v_cancelled_orders <> 126
       OR v_revenue <> 3854111.10 THEN
        RAISE EXCEPTION
            'Sales reconciliation failed: completed %, cancelled %, revenue %',
            v_completed_orders, v_cancelled_orders, v_revenue;
    END IF;

    SELECT sum(completed_units), round(sum(completed_net_revenue), 2)
    INTO v_month_units, v_month_revenue
    FROM hospitality_analytics.vw_dashboard_fact_category_monthly;
    IF v_month_units <> 36375 OR v_month_revenue <> 3854111.10
       OR v_month_units <> (
           SELECT sum(completed_units)
           FROM hospitality_analytics.vw_dashboard_fact_sales_line
       )
       OR v_month_revenue <> v_revenue THEN
        RAISE EXCEPTION
            'Category-month totals do not reconcile to sales lines: units %, revenue %',
            v_month_units, v_month_revenue;
    END IF;

    SELECT count(*) FILTER (WHERE stockout_flag),
           count(*) FILTER (WHERE closing_stock = 0),
           sum(unmet_demand_units)
    INTO v_stockout_days, v_zero_closing, v_unmet_units
    FROM hospitality_analytics.vw_dashboard_fact_inventory_daily;

    IF v_stockout_days <> 600 OR v_zero_closing <> 35 OR v_unmet_units <> 1551 THEN
        RAISE EXCEPTION
            'Inventory reconciliation failed: stockout %, zero-close %, unmet %',
            v_stockout_days, v_zero_closing, v_unmet_units;
    END IF;

    SELECT max(eligible_cohorts_retained_customers),
           max(eligible_cohorts_size),
           max(eligible_cohorts_weighted_retention_pct)
    INTO v_age1_retained, v_age1_eligible, v_age1_retention
    FROM hospitality_analytics.vw_dashboard_fact_customer_cohort_month
    WHERE cohort_age_month = 1;

    IF v_age1_retained <> 200 OR v_age1_eligible <> 494
       OR v_age1_retention <> 40.4858 THEN
        RAISE EXCEPTION
            'Cohort age-1 reconciliation failed: retained %, eligible %, rate %',
            v_age1_retained, v_age1_eligible, v_age1_retention;
    END IF;

    SELECT count(*) INTO v_count
    FROM hospitality_analytics.vw_dashboard_dim_product
    WHERE is_synthetic IS DISTINCT FROM true;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Found non-synthetic product dimension rows';
    END IF;

    SELECT count(*) INTO v_count
    FROM hospitality_analytics.vw_dashboard_fact_sales_line
    WHERE is_synthetic IS DISTINCT FROM true;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Found non-synthetic sales fact rows';
    END IF;

    SELECT count(*) INTO v_count
    FROM hospitality_analytics.vw_dashboard_fact_inventory_daily
    WHERE is_synthetic IS DISTINCT FROM true;
    IF v_count <> 0 THEN
        RAISE EXCEPTION 'Found non-synthetic inventory fact rows';
    END IF;
END;
$dashboard_validation$;

SELECT 'PASS' AS dashboard_sql_validation;
COMMIT;
