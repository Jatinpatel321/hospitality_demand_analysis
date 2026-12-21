SET search_path TO hospitality_analytics, public;

SELECT 'categories' AS entity, count(*) AS rows, count(*) FILTER (WHERE is_synthetic) AS synthetic_rows
FROM categories
UNION ALL
SELECT 'products', count(*), count(*) FILTER (WHERE is_synthetic) FROM products
UNION ALL
SELECT 'customers', count(*), count(*) FILTER (WHERE is_synthetic) FROM customers
UNION ALL
SELECT 'orders', count(*), count(*) FILTER (WHERE is_synthetic) FROM orders
UNION ALL
SELECT 'order_details', count(*), count(*) FILTER (WHERE is_synthetic) FROM order_details
UNION ALL
SELECT 'inventory', count(*), count(*) FILTER (WHERE is_synthetic) FROM inventory
ORDER BY entity;

SELECT min(order_date) AS first_order_date,
       max(order_date) AS last_order_date,
       count(DISTINCT date_trunc('month', order_date)) AS months_covered
FROM orders;
