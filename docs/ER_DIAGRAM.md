# Entity–relationship diagram

This diagram reflects the six project tables, primary keys, and foreign keys
in schema `hospitality_analytics` of database `hospitality_demand`, as defined
in [`sql/schema.sql`](../sql/schema.sql). The existing `public` sample tables
remain separate. All project rows are synthetic.

```mermaid
erDiagram
    CATEGORIES ||--o{ PRODUCTS : categorizes
    CUSTOMERS ||--o{ ORDERS : places
    ORDERS ||--o{ ORDER_DETAILS : contains
    PRODUCTS ||--o{ ORDER_DETAILS : appears_in
    PRODUCTS ||--o{ INVENTORY : observed_daily

    CATEGORIES {
        integer category_id PK
        text category_name UK
        text description
        boolean is_synthetic
    }
    PRODUCTS {
        integer product_id PK
        integer category_id FK
        text sku UK
        text product_name
        numeric unit_cost
        numeric unit_price
        boolean is_slow_moving
        boolean is_synthetic
    }
    CUSTOMERS {
        integer customer_id PK
        text first_name
        text last_name
        text email UK
        text guest_segment
        text loyalty_tier
        date signup_date
        boolean is_synthetic
    }
    ORDERS {
        integer order_id PK
        integer customer_id FK
        date order_date
        text order_channel
        text order_status
        boolean is_synthetic
    }
    ORDER_DETAILS {
        integer order_detail_id PK
        integer order_id FK
        integer product_id FK
        integer quantity
        numeric unit_price
        numeric discount_pct
        numeric line_total
        boolean is_synthetic
    }
    INVENTORY {
        integer inventory_id PK
        integer product_id FK
        date observation_date
        integer opening_stock
        integer receipts
        integer units_sold
        integer unmet_demand_units
        integer closing_stock
        boolean stockout_flag
        boolean is_synthetic
    }
```

`ORDER_DETAILS` also has a unique constraint on `(order_id, product_id)`.
`INVENTORY` has a unique constraint on `(product_id, observation_date)`.
