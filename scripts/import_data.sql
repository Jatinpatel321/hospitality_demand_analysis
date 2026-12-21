\set ON_ERROR_STOP on
SET search_path TO hospitality_analytics, public;
BEGIN;

-- Guard against duplicate loads. This script never truncates or deletes rows.
DO $guard$
BEGIN
    IF EXISTS (SELECT 1 FROM categories)
       OR EXISTS (SELECT 1 FROM products)
       OR EXISTS (SELECT 1 FROM customers)
       OR EXISTS (SELECT 1 FROM orders)
       OR EXISTS (SELECT 1 FROM order_details)
       OR EXISTS (SELECT 1 FROM inventory) THEN
        RAISE EXCEPTION 'Import refused: at least one target table is not empty';
    END IF;
END
$guard$;

\copy categories (category_id, category_name, description, is_synthetic) FROM 'data/cleaned/categories.csv' WITH (FORMAT csv, HEADER true)
\copy products (product_id, category_id, sku, product_name, unit_cost, unit_price, is_slow_moving, is_synthetic) FROM 'data/cleaned/products.csv' WITH (FORMAT csv, HEADER true)
\copy customers (customer_id, first_name, last_name, email, guest_segment, loyalty_tier, signup_date, is_synthetic) FROM 'data/cleaned/customers.csv' WITH (FORMAT csv, HEADER true)
\copy orders (order_id, customer_id, order_date, order_channel, order_status, is_synthetic) FROM 'data/cleaned/orders.csv' WITH (FORMAT csv, HEADER true)
\copy order_details (order_detail_id, order_id, product_id, quantity, unit_price, discount_pct, line_total, is_synthetic) FROM 'data/cleaned/order_details.csv' WITH (FORMAT csv, HEADER true)
\copy inventory (inventory_id, product_id, observation_date, opening_stock, receipts, units_sold, unmet_demand_units, closing_stock, stockout_flag, is_synthetic) FROM 'data/cleaned/inventory.csv' WITH (FORMAT csv, HEADER true)

COMMIT;
