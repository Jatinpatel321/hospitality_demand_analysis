# DAX measures

Create a dedicated measure table named `Measures`. The expressions below
assume the Power Query table and column names in
[`Power_Query_M.md`](Power_Query_M.md). Use **Format** settings in Power BI
to display currency as USD, rates as percentages, and counts as whole
numbers. Measures return blank where a denominator is absent rather than
misleadingly displaying zero.

## Sales and order measures

```DAX
Total Revenue =
SUM ( FactSalesLine[completed_net_revenue] )

Total Orders =
DISTINCTCOUNT ( FactSalesLine[order_id] )

Completed Orders =
CALCULATE (
    DISTINCTCOUNT ( FactSalesLine[order_id] ),
    KEEPFILTERS ( FactSalesLine[order_status] = "completed" )
)

Cancelled Orders =
CALCULATE (
    DISTINCTCOUNT ( FactSalesLine[order_id] ),
    KEEPFILTERS ( FactSalesLine[order_status] = "cancelled" )
)

Cancellation Rate =
VAR OrdersAllStatuses =
    CALCULATE (
        DISTINCTCOUNT ( FactSalesLine[order_id] ),
        REMOVEFILTERS ( FactSalesLine[order_status] )
    )
VAR CancelledOrdersAllStatuses =
    CALCULATE (
        DISTINCTCOUNT ( FactSalesLine[order_id] ),
        REMOVEFILTERS ( FactSalesLine[order_status] ),
        FactSalesLine[order_status] = "cancelled"
    )
RETURN
    DIVIDE ( CancelledOrdersAllStatuses, OrdersAllStatuses )

Average Order Value =
DIVIDE ( [Total Revenue], [Completed Orders] )

Total Units Sold =
SUM ( FactSalesLine[completed_units] )

Total Customers =
COUNTROWS ( DimCustomer )

Completed Purchase Customers =
CALCULATE (
    DISTINCTCOUNT ( FactSalesLine[customer_id] ),
    KEEPFILTERS ( FactSalesLine[order_status] = "completed" )
)

Repeat Purchasers =
VAR CustomersInScope =
    VALUES ( DimCustomer[customer_id] )
RETURN
    COUNTROWS (
        FILTER (
            CustomersInScope,
            CALCULATE (
                DISTINCTCOUNT ( FactSalesLine[order_id] ),
                KEEPFILTERS ( FactSalesLine[order_status] = "completed" )
            ) > 1
        )
    )

Repeat Purchase Rate =
DIVIDE ( [Repeat Purchasers], [Completed Purchase Customers] )
```

`Total Customers` is the 500-row customer dimension count and intentionally
does not shrink with date or product filters. `Completed Purchase Customers`
and repeat measures respond to filters reaching sales. `Total Revenue` and
units are based on completed orders only. The order-status slicer filters
each status count; a cancellation-only selection therefore has no completed
revenue. `Cancellation Rate` intentionally ignores only the order-status
slicer so its denominator remains all orders in the other selected context.

## Product and ABC measures

```DAX
Total Products =
COUNTROWS ( DimProduct )

ABC A Product Count =
CALCULATE (
    DISTINCTCOUNT ( DimProduct[product_id] ),
    KEEPFILTERS ( DimProduct[abc_class] = "A" )
)

ABC B Product Count =
CALCULATE (
    DISTINCTCOUNT ( DimProduct[product_id] ),
    KEEPFILTERS ( DimProduct[abc_class] = "B" )
)

ABC C Product Count =
CALCULATE (
    DISTINCTCOUNT ( DimProduct[product_id] ),
    KEEPFILTERS ( DimProduct[abc_class] = "C" )
)

ABC Annual Revenue =
SUM ( DimProduct[annual_completed_revenue] )

ABC Annual Revenue Contribution =
DIVIDE (
    [ABC Annual Revenue],
    CALCULATE (
        [ABC Annual Revenue],
        REMOVEFILTERS ( DimProduct[abc_class] )
    )
)

ABC Annual Cumulative Revenue % =
DIVIDE ( MAX ( DimProduct[annual_cumulative_revenue_pct] ), 100 )

Slow-Moving Product Count =
CALCULATE (
    DISTINCTCOUNT ( DimProduct[product_id] ),
    KEEPFILTERS ( DimProduct[movement_status] = "slow-moving" )
)

Regular Product Count =
CALCULATE (
    DISTINCTCOUNT ( DimProduct[product_id] ),
    KEEPFILTERS ( DimProduct[movement_status] = "regular" )
)

Non-Moving Product Count =
CALCULATE (
    DISTINCTCOUNT ( DimProduct[product_id] ),
    KEEPFILTERS ( DimProduct[movement_status] = "non-moving" )
)
```

ABC and movement labels are fixed to the complete 2025 dataset, matching the
verified SQL methodology; they are not recalculated when a user selects a
month or a shorter date range. Annual ABC revenue and cumulative percentage
are fixed-year values, not the current-period revenue contribution. Product,
category, ABC, and movement filters may select subsets of the fixed labels.

## Inventory measures

```DAX
Observed Product-Days =
COUNTROWS ( FactInventoryDaily )

Stock-Out Product-Days =
CALCULATE (
    COUNTROWS ( FactInventoryDaily ),
    FactInventoryDaily[stockout_flag] = TRUE ()
)

Stock-Out Frequency =
DIVIDE ( [Stock-Out Product-Days], [Observed Product-Days] )

Zero Closing Stock Observations =
CALCULATE (
    COUNTROWS ( FactInventoryDaily ),
    FactInventoryDaily[closing_stock] = 0
)

Unmet Demand Units =
SUM ( FactInventoryDaily[unmet_demand_units] )

Fulfilled Inventory Units =
SUM ( FactInventoryDaily[units_sold] )

Inventory Fill Rate =
DIVIDE (
    [Fulfilled Inventory Units],
    [Fulfilled Inventory Units] + [Unmet Demand Units]
)

Average Closing Stock =
AVERAGE ( FactInventoryDaily[closing_stock] )
```

The stock-out numerator counts `stockout_flag` events (simulated within-day
stock-outs with unmet demand), and the denominator counts observed
product-days. Zero closing stock is a separate end-of-day condition and is
not the stock-out numerator. Fill rate is weighted from fulfilled units
divided by fulfilled plus unmet demand; do not average product-level
percentages. Because unmet demand is simulated, display this measure as
**Estimated Inventory Fill Rate** in the report.

## Time comparisons

```DAX
Prior Month Revenue =
CALCULATE (
    [Total Revenue],
    DATEADD ( DimDate[date_key], -1, MONTH )
)

Monthly Revenue Growth =
DIVIDE ( [Total Revenue] - [Prior Month Revenue], [Prior Month Revenue] )

Prior Month Demand =
CALCULATE (
    [Total Units Sold],
    DATEADD ( DimDate[date_key], -1, MONTH )
)

Monthly Demand Growth =
DIVIDE ( [Total Units Sold] - [Prior Month Demand], [Prior Month Demand] )

Highest Demand Category =
VAR CategoryStats =
    ADDCOLUMNS (
        VALUES ( DimCategory[category_name] ),
        "__Units", COALESCE ( [Total Units Sold], 0 )
    )
VAR Winner =
    TOPN (
        1,
        CategoryStats,
        [__Units], DESC,
        DimCategory[category_name], ASC
    )
RETURN
    CONCATENATEX ( Winner, DimCategory[category_name], ", " )

Lowest Demand Category =
VAR CategoryStats =
    ADDCOLUMNS (
        VALUES ( DimCategory[category_name] ),
        "__Units", COALESCE ( [Total Units Sold], 0 )
    )
VAR Winner =
    TOPN (
        1,
        CategoryStats,
        [__Units], ASC,
        DimCategory[category_name], ASC
    )
RETURN
    CONCATENATEX ( Winner, DimCategory[category_name], ", " )
```

Mark `DimDate` as a date table and use its contiguous daily `date_key`.
Growth is blank when the previous period is missing or has zero revenue/units.
The first month has no prior-month value in the 2025 dataset; January growth
is therefore blank, not zero.

## Cohort measures

```DAX
Cohort Retention Rate =
DIVIDE (
    SUM ( FactCustomerCohortMonthly[retained_customers] ),
    SUM ( FactCustomerCohortMonthly[cohort_size] )
)

Weighted First-Month Retention =
CALCULATE (
    [Cohort Retention Rate],
    KEEPFILTERS ( FactCustomerCohortMonthly[cohort_age_month] = 1 )
)

Customer Cohorts =
DISTINCTCOUNT ( FactCustomerCohortMonthly[cohort_month] )

Cohort Size =
MAX ( FactCustomerCohortMonthly[cohort_size] )

New Cohort Customers =
CALCULATE (
    SUM ( FactCustomerCohortMonthly[retained_customers] ),
    KEEPFILTERS ( FactCustomerCohortMonthly[cohort_age_month] = 0 )
)

Returning Cohort Customers =
CALCULATE (
    SUM ( FactCustomerCohortMonthly[retained_customers] ),
    KEEPFILTERS ( FactCustomerCohortMonthly[cohort_age_month] > 0 )
)

Customers by 2025 Purchase Frequency =
DISTINCTCOUNT ( DimCustomer[customer_id] )
```

Define the cohort as first completed-purchase month observed in 2025. The
heatmap cell denominator is the distinct cohort size for that cohort; an
age-month aggregate uses only cohorts that have reached that age. The
weighted first-month measure uses the 11 cohorts with an observable
age-one month. Do not fill blank future cohort cells with zero.

## Dynamic title examples

```DAX
Executive Page Title =
"Demand & Inventory Overview | "
    & FORMAT ( MIN ( DimDate[date_key] ), "dd MMM yyyy" )
    & " - "
    & FORMAT ( MAX ( DimDate[date_key] ), "dd MMM yyyy" )

Category Trend Title =
"Monthly Category Demand | "
    & COALESCE ( SELECTEDVALUE ( DimCategory[category_name] ), "All Categories" )

ABC Page Title =
"ABC Classification | Fixed 2025 Completed Revenue"

Slow-Moving Page Title =
"Product Movement | "
    & COALESCE ( SELECTEDVALUE ( DimCategory[category_name] ), "All Categories" )

Inventory Page Title =
"Inventory & Stock-Outs | "
    & FORMAT ( MIN ( DimDate[date_key] ), "dd MMM yyyy" )
    & " - "
    & FORMAT ( MAX ( DimDate[date_key] ), "dd MMM yyyy" )

Cohort Page Title =
"Customer Cohorts | "
    & COALESCE ( SELECTEDVALUE ( DimCohortMonth[year_month] ), "All Cohorts" )
```

These are authoring examples; test visual-specific filter context in Desktop
before adopting them as production titles. Format `ABC Annual Revenue
Contribution` and the cumulative measure as percentages. Use `Cohort Size`
in a visual grouped by cohort month; it uses `MAX` because cohort size is
repeated across each cohort's observable age months. Use
`Customers by 2025 Purchase Frequency` with Power BI bins over
`DimCustomer[completed_order_count_2025]`.
