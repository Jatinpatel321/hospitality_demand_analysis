-- Read-only verification. Run while connected to hospitality_demand.
SELECT table_name, table_type
FROM information_schema.tables
WHERE table_schema = 'hospitality_analytics'
  AND table_name IN ('categories', 'products', 'customers', 'orders', 'order_details', 'inventory')
ORDER BY table_name;

SELECT constraint_type, count(*) AS constraint_count
FROM information_schema.table_constraints
WHERE table_schema = 'hospitality_analytics'
  AND table_name IN ('categories', 'products', 'customers', 'orders', 'order_details', 'inventory')
  AND constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY')
GROUP BY constraint_type
ORDER BY constraint_type;
