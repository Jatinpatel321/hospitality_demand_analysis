-- Read-only database-side integrity and reconciliation checks.
-- Run while connected to hospitality_demand.
SET search_path TO hospitality_analytics, public;
DO $validation$
BEGIN
    IF (SELECT count(*) FROM categories) <> 8
       OR (SELECT count(*) FROM products) <> 100
       OR (SELECT count(*) FROM customers) <> 500
       OR (SELECT count(*) FROM orders) <> 5000
       OR (SELECT count(*) FROM order_details) <> 15000
       OR (SELECT count(*) FROM inventory) <> 36500 THEN
        RAISE EXCEPTION 'One or more imported table row counts do not match the dataset contract';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM (
            SELECT is_synthetic FROM categories
            UNION ALL SELECT is_synthetic FROM products
            UNION ALL SELECT is_synthetic FROM customers
            UNION ALL SELECT is_synthetic FROM orders
            UNION ALL SELECT is_synthetic FROM order_details
            UNION ALL SELECT is_synthetic FROM inventory
        ) AS labels
        WHERE NOT is_synthetic
    ) THEN
        RAISE EXCEPTION 'Found a row not marked as synthetic';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM order_details
        WHERE line_total <> round(quantity * unit_price * (1 - discount_pct / 100), 2)
    ) THEN
        RAISE EXCEPTION 'Found an order line whose total does not reconcile';
    END IF;

    IF EXISTS (
        WITH detail_sales AS (
            SELECT od.product_id, o.order_date AS observation_date, sum(od.quantity)::bigint AS units_sold
            FROM orders AS o
            JOIN order_details AS od ON od.order_id = o.order_id
            WHERE o.order_status = 'completed'
            GROUP BY od.product_id, o.order_date
        )
        SELECT 1
        FROM inventory AS i
        FULL JOIN detail_sales AS s
            ON s.product_id = i.product_id
           AND s.observation_date = i.observation_date
        WHERE coalesce(i.units_sold, 0)::bigint <> coalesce(s.units_sold, 0)
    ) THEN
        RAISE EXCEPTION 'Inventory units sold do not reconcile to completed order details';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM inventory AS current_day
        JOIN inventory AS previous_day
          ON previous_day.product_id = current_day.product_id
         AND previous_day.observation_date = current_day.observation_date - 1
        WHERE current_day.opening_stock <> previous_day.closing_stock
    ) THEN
        RAISE EXCEPTION 'Inventory opening stock does not continue from the prior observation';
    END IF;
END
$validation$;

SELECT 'categories' AS table_name, count(*) AS row_count FROM categories
UNION ALL SELECT 'products', count(*) FROM products
UNION ALL SELECT 'customers', count(*) FROM customers
UNION ALL SELECT 'orders', count(*) FROM orders
UNION ALL SELECT 'order_details', count(*) FROM order_details
UNION ALL SELECT 'inventory', count(*) FROM inventory
ORDER BY table_name;

SELECT
    (SELECT count(*) FROM inventory WHERE stockout_flag) AS stockout_observations,
    (SELECT count(*) FROM inventory WHERE closing_stock = 0) AS zero_closing_stock_observations,
    (
        SELECT count(*)
        FROM (
            SELECT customer_id
            FROM orders
            GROUP BY customer_id
            HAVING count(*) > 1
        ) AS repeat_buyers
    ) AS repeat_customers;

SELECT round(sum(od.line_total), 2) AS completed_order_line_revenue
FROM orders AS o
JOIN order_details AS od ON od.order_id = o.order_id
WHERE o.order_status = 'completed';
