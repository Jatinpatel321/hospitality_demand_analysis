-- Product-level availability and inventory performance across observed days.
-- Stock-out frequency uses stockout_flag (a within-day stock-out with unmet
-- demand); zero closing stock is reported separately as an end-of-day state.
SET search_path TO hospitality_analytics, public;

WITH product_inventory AS (
    SELECT p.product_id,
           p.product_name,
           c.category_name,
           count(i.inventory_id)::integer AS observed_days,
           count(*) FILTER (WHERE i.stockout_flag)::integer AS stockout_days,
           count(*) FILTER (WHERE i.closing_stock = 0)::integer AS zero_closing_stock_days,
           sum(i.unmet_demand_units)::bigint AS unmet_demand_units,
           sum(i.units_sold)::bigint AS fulfilled_units,
           sum(i.units_sold + i.unmet_demand_units)::bigint AS estimated_demand_units,
           sum(i.receipts)::bigint AS units_received,
           round(avg(i.closing_stock), 4) AS average_closing_stock
    FROM products AS p
    JOIN categories AS c ON c.category_id = p.category_id
    JOIN inventory AS i ON i.product_id = p.product_id
    GROUP BY p.product_id, p.product_name, c.category_name
)
SELECT product_id,
       product_name,
       category_name,
       observed_days,
       stockout_days,
       round(100.0 * stockout_days / nullif(observed_days, 0), 4) AS stockout_frequency_pct,
       sum(stockout_days) OVER (PARTITION BY category_name) AS category_stockout_days,
       sum(observed_days) OVER (PARTITION BY category_name) AS category_observed_days,
       round(
           100.0 * sum(stockout_days) OVER (PARTITION BY category_name)
           / nullif(sum(observed_days) OVER (PARTITION BY category_name), 0),
           4
       ) AS category_stockout_frequency_pct,
       zero_closing_stock_days,
       unmet_demand_units,
       sum(unmet_demand_units) OVER (PARTITION BY category_name) AS category_unmet_demand_units,
       fulfilled_units,
       estimated_demand_units,
       round(100.0 * fulfilled_units / nullif(estimated_demand_units, 0), 4) AS estimated_fill_rate_pct,
       units_received,
       average_closing_stock
FROM product_inventory
ORDER BY stockout_days DESC, stockout_frequency_pct DESC, product_id;
