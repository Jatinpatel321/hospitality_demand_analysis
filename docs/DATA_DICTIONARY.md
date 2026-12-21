# Data dictionary

All six CSV datasets and all rows in schema
`hospitality_demand.hospitality_analytics` are synthetic.
The date range is the full 2025 calendar year for orders and inventory.
Numeric money fields are USD-like synthetic amounts and are not client
financial records.

## `categories` — 8 rows

| Column | PostgreSQL type | Meaning / rules |
|---|---|---|
| `category_id` | integer, PK | Stable synthetic category identifier. |
| `category_name` | text, unique, required | One of the eight synthetic product/demand categories. |
| `description` | text, required | Synthetic category description. |
| `is_synthetic` | boolean, required | Always `true`; database check prevents non-synthetic rows. |

## `products` — 100 rows

| Column | PostgreSQL type | Meaning / rules |
|---|---|---|
| `product_id` | integer, PK | Stable synthetic product identifier. |
| `category_id` | integer, FK → `categories.category_id` | Product's category. |
| `sku` | text, unique, required | Synthetic SKU. |
| `product_name` | text, required | Synthetic product name. |
| `unit_cost` | numeric(10,2) | Synthetic unit cost; non-negative. |
| `unit_price` | numeric(10,2) | Synthetic reference list price; positive. |
| `is_slow_moving` | boolean | Generator metadata marking seeded low-propensity products; not the analytical movement classification. |
| `is_synthetic` | boolean, required | Always `true`. |

## `customers` — 500 rows

| Column | PostgreSQL type | Meaning / rules |
|---|---|---|
| `customer_id` | integer, PK | Stable synthetic customer identifier. |
| `first_name` | text, required | Faker-generated synthetic name. |
| `last_name` | text, required | Faker-generated synthetic name. |
| `email` | text, unique, required | Synthetic address at reserved `example.test`; not a real contact. |
| `guest_segment` | text, required | Synthetic segment: `leisure`, `business`, `wellness`, or `event`. |
| `loyalty_tier` | text, required | Synthetic tier: `standard`, `silver`, `gold`, or `platinum`. |
| `signup_date` | date, required | Synthetic signup date in 2024, before the observation year. |
| `is_synthetic` | boolean, required | Always `true`. |

## `orders` — 5,000 rows

| Column | PostgreSQL type | Meaning / rules |
|---|---|---|
| `order_id` | integer, PK | Stable synthetic order identifier. |
| `customer_id` | integer, FK → `customers.customer_id` | Synthetic purchasing customer. |
| `order_date` | date, required | Order date from 2025-01-01 through 2025-12-31. |
| `order_channel` | text, required | `direct`, `website`, `online_travel_agency`, `corporate`, or `phone`. |
| `order_status` | text, required | `completed` or `cancelled`; cancelled sales are excluded from revenue analyses. |
| `is_synthetic` | boolean, required | Always `true`. |

## `order_details` — 15,000 rows

| Column | PostgreSQL type | Meaning / rules |
|---|---|---|
| `order_detail_id` | integer, PK | Stable synthetic line identifier. |
| `order_id` | integer, FK → `orders.order_id` | Parent order. |
| `product_id` | integer, FK → `products.product_id` | Purchased product. |
| `quantity` | integer, required | Positive number of units. |
| `unit_price` | numeric(10,2) | Synthetic transaction unit price, which can differ slightly from reference list price. |
| `discount_pct` | numeric(5,2) | Synthetic percentage discount from 0 to 22. |
| `line_total` | numeric(12,2) | Rounded quantity × transaction price × (1 − discount/100). |
| `is_synthetic` | boolean, required | Always `true`. |

The `(order_id, product_id)` pair is unique; each generated order has three
distinct product lines.

## `inventory` — 36,500 rows

| Column | PostgreSQL type | Meaning / rules |
|---|---|---|
| `inventory_id` | integer, PK | Stable synthetic observation identifier. |
| `product_id` | integer, FK → `products.product_id` | Observed product. |
| `observation_date` | date, required | One row per product per day in 2025. |
| `opening_stock` | integer, required | Units available at the start of the modeled day. |
| `receipts` | integer, required | Synthetic replenishment received that day. |
| `units_sold` | integer, required | Completed-order units, reconciled by product and date. |
| `unmet_demand_units` | integer, required | Synthetic unfulfilled demand on a stock-out day. |
| `closing_stock` | integer, required | End-of-day units; obeys opening + receipts − units sold. |
| `stockout_flag` | boolean, required | Synthetic within-day stock-out event with unmet demand; not equivalent to zero closing stock. |
| `is_synthetic` | boolean, required | Always `true`. |

The `(product_id, observation_date)` pair is unique. Inventory fill rate is
defined as fulfilled units divided by fulfilled plus synthetic unmet-demand
units.
