-- Read-only inspection of the original public sample tables.
-- Connect to hospitality_demand before running.
SELECT table_schema, table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_type = 'BASE TABLE'
  AND table_name IN ('categories', 'products', 'customers', 'orders', 'order_details', 'inventory')
ORDER BY table_name;

SELECT constraint_type, count(*) AS constraint_count
FROM information_schema.table_constraints
WHERE table_schema = 'public'
  AND table_name IN ('categories', 'products', 'customers', 'orders', 'order_details', 'inventory')
  AND constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY')
GROUP BY constraint_type
ORDER BY constraint_type;
