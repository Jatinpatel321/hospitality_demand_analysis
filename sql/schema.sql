-- Run only while connected to hospitality_demand.
-- No DROP, TRUNCATE, or cascade operations are used.
CREATE SCHEMA IF NOT EXISTS hospitality_analytics;
SET search_path TO hospitality_analytics, public;

CREATE TABLE IF NOT EXISTS categories (
    category_id integer PRIMARY KEY,
    category_name text NOT NULL UNIQUE,
    description text NOT NULL,
    is_synthetic boolean NOT NULL DEFAULT true CHECK (is_synthetic)
);

CREATE TABLE IF NOT EXISTS products (
    product_id integer PRIMARY KEY,
    category_id integer NOT NULL REFERENCES categories(category_id) ON DELETE RESTRICT,
    sku text NOT NULL UNIQUE,
    product_name text NOT NULL,
    unit_cost numeric(10, 2) NOT NULL CHECK (unit_cost >= 0),
    unit_price numeric(10, 2) NOT NULL CHECK (unit_price > 0),
    is_slow_moving boolean NOT NULL,
    is_synthetic boolean NOT NULL DEFAULT true CHECK (is_synthetic)
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id integer PRIMARY KEY,
    first_name text NOT NULL,
    last_name text NOT NULL,
    email text NOT NULL UNIQUE,
    guest_segment text NOT NULL CHECK (guest_segment IN ('leisure', 'business', 'wellness', 'event')),
    loyalty_tier text NOT NULL CHECK (loyalty_tier IN ('standard', 'silver', 'gold', 'platinum')),
    signup_date date NOT NULL,
    is_synthetic boolean NOT NULL DEFAULT true CHECK (is_synthetic)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    order_date date NOT NULL CHECK (order_date >= DATE '2025-01-01' AND order_date < DATE '2026-01-01'),
    order_channel text NOT NULL CHECK (order_channel IN ('direct', 'website', 'online_travel_agency', 'corporate', 'phone')),
    order_status text NOT NULL CHECK (order_status IN ('completed', 'cancelled')),
    is_synthetic boolean NOT NULL DEFAULT true CHECK (is_synthetic)
);

CREATE TABLE IF NOT EXISTS order_details (
    order_detail_id integer PRIMARY KEY,
    order_id integer NOT NULL REFERENCES orders(order_id) ON DELETE RESTRICT,
    product_id integer NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(10, 2) NOT NULL CHECK (unit_price > 0),
    discount_pct numeric(5, 2) NOT NULL CHECK (discount_pct BETWEEN 0 AND 22),
    line_total numeric(12, 2) NOT NULL CHECK (line_total >= 0),
    is_synthetic boolean NOT NULL DEFAULT true CHECK (is_synthetic),
    UNIQUE (order_id, product_id)
);

CREATE TABLE IF NOT EXISTS inventory (
    inventory_id integer PRIMARY KEY,
    product_id integer NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    observation_date date NOT NULL CHECK (
        observation_date >= DATE '2025-01-01'
        AND observation_date < DATE '2026-01-01'
    ),
    opening_stock integer NOT NULL CHECK (opening_stock >= 0),
    receipts integer NOT NULL CHECK (receipts >= 0),
    units_sold integer NOT NULL CHECK (units_sold >= 0),
    unmet_demand_units integer NOT NULL CHECK (unmet_demand_units >= 0),
    closing_stock integer NOT NULL CHECK (closing_stock >= 0),
    stockout_flag boolean NOT NULL,
    is_synthetic boolean NOT NULL DEFAULT true CHECK (is_synthetic),
    UNIQUE (product_id, observation_date),
    CHECK (opening_stock + receipts - units_sold = closing_stock),
    CHECK (
        (stockout_flag AND unmet_demand_units > 0)
        OR
        (NOT stockout_flag AND unmet_demand_units = 0)
    )
);

CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_orders_date_status ON orders(order_date, order_status);
CREATE INDEX IF NOT EXISTS idx_orders_customer_date ON orders(customer_id, order_date);
CREATE INDEX IF NOT EXISTS idx_order_details_product ON order_details(product_id);
CREATE INDEX IF NOT EXISTS idx_inventory_product_date ON inventory(product_id, observation_date);
