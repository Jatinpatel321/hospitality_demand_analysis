import json
import pandas as pd
from .config import LIVE_MODE
from .database import read_only_dataframe
from .analytics import filter_sales, filter_products, filter_inventory, calculate_kpis


def rows(df):
    return json.loads(
        df.to_json(orient="records", date_format="iso", double_precision=7)
    )


def aggregate(df, keys):
    return df.groupby(keys, as_index=False).agg(
        revenue=("completed_net_revenue", "sum"),
        units=("completed_units", "sum"),
        orders=("order_id", "nunique"),
    )


def stock(df, keys):
    a = df.groupby(keys, as_index=False).agg(
        days=("observations", "sum"),
        events=("stockout_flag", "sum"),
        fulfilled=("units_sold", "sum"),
        unmet=("unmet_demand_units", "sum"),
        zero=("zero", "sum"),
    )
    a["frequency_pct"] = 100 * a.events / a.days
    a["availability_pct"] = 100 - a.frequency_pct
    a["fill_pct"] = 100 * a.fulfilled / (a.fulfilled + a.unmet)
    return a.sort_values("frequency_pct", ascending=False) if keys != "month" else a


def report(ctx, page):
    get = ctx.dataset
    f = ctx.filters
    p = get("products")
    selected = filter_products(p, f)
    if page in ("abc", "movement"):
        col = "abc_class" if page == "abc" else "movement_status"
        groups = selected.groupby(col, as_index=False).agg(
            products=("product_id", "size"),
            revenue=("annual_completed_revenue", "sum"),
            share_pct=("annual_revenue_share_pct", "sum"),
        )
        groups["share_pct"] = 100 * groups.revenue / p.annual_completed_revenue.sum()
        k = dict(zip(groups[col], groups.products))
        for label in p[col].unique():
            k.setdefault(label, 0)
        if page == "abc":
            k["A share %"] = round(
                float(groups.loc[groups.abc_class == "A", "share_pct"].sum()), 4
            )
        else:
            k.setdefault("non-moving", 0)
            k["Products"] = len(selected)
        fields = (
            [
                "annual_revenue_rank",
                "product_name",
                "category_name",
                "annual_completed_revenue",
                "annual_revenue_share_pct",
                "annual_cumulative_revenue_pct",
                col,
            ]
            if page == "abc"
            else [
                "product_name",
                "category_name",
                "completed_units_sold",
                "annual_completed_revenue",
                "active_sales_months",
                col,
            ]
        )
        return dict(
            k=k,
            groups=rows(groups),
            categories=rows(
                pd.crosstab(selected.category_name, selected[col]).reset_index()
            ),
            table=rows(selected[fields].sort_values(fields[0 if page == "abc" else 2])),
        )
    sales = get("sales")
    customers = get("customers")

    def inventory():
        if ctx.mode != LIVE_MODE:
            return get("inventory").assign(observations=1)
        return read_only_dataframe(
            """
            SELECT product_id, MIN(observation_date) AS observation_date,
                COUNT(*) AS observations,
                COUNT(*) FILTER (WHERE stockout_flag) AS stockout_flag,
                COUNT(*) FILTER (WHERE closing_stock=0) AS zero,
                SUM(units_sold) AS units_sold,
                SUM(unmet_demand_units) AS unmet_demand_units
            FROM hospitality_analytics.vw_dashboard_fact_inventory_daily
            WHERE observation_date BETWEEN :start AND :end
              AND product_id = ANY(CAST(:ids AS integer[]))
            GROUP BY product_id, date_trunc('month', observation_date)
            """,
            {
                "ids": selected.product_id.astype(int).tolist(),
                "start": f.start_date,
                "end": f.end_date,
            },
        )

    inv = (
        inventory()
        if page in ("overview", "inventory")
        else pd.DataFrame(
            columns=[
                "stockout_flag",
                "closing_stock",
                "unmet_demand_units",
                "units_sold",
                "product_id",
            ]
        )
    )
    k = calculate_kpis(sales, inv, customers, p, f)

    def metrics(names):
        return {x: k[x] for x in names.split()}

    dim = p[["product_id", "product_name", "category_name"]]
    if page == "inventory":
        a = filter_inventory(inv, p, f).merge(dim, on="product_id")
        a["month"] = pd.to_datetime(a.observation_date).dt.strftime("%Y-%m")
        if "zero" not in a:
            a["zero"] = a.closing_stock.eq(0)
        return dict(
            k=metrics(
                "observed_inventory_days stockout_product_days stockout_frequency inventory_fill_rate zero_closing_stock_observations unmet_demand_units"
            ),
            monthly=rows(stock(a, "month")),
            table=rows(stock(a, ["product_name", "category_name"])),
            categories=rows(stock(a, "category_name")),
            heat=rows(stock(a, ["product_name", "month"])),
        )
    s = filter_sales(sales, p, f)
    a = s[s.order_status == "completed"].merge(dim, on="product_id")
    dates = pd.to_datetime(a.order_date)
    a["month"] = dates.dt.strftime("%Y-%m")
    a["quarter"] = "Q" + dates.dt.quarter.astype(str)
    if page == "retention":
        c = get("cohorts")
        curve = c.drop_duplicates("cohort_age_month").sort_values("cohort_age_month")
        cohort = metrics(
            "total_customers completed_customers repeat_purchasers repeat_purchase_rate"
        )
        cohort["Cohorts"] = int(c.cohort_month.nunique())
        cohort["Month 1 %"] = float(
            curve.loc[
                curve.cohort_age_month == 1, "eligible_cohorts_weighted_retention_pct"
            ].iloc[0]
        )
        u = a[["customer_id", "month"]].drop_duplicates().copy()
        u["type"] = u.month.eq(u.groupby("customer_id").month.transform("min")).map(
            {True: "New", False: "Returning"}
        )
        return dict(
            k=cohort,
            table=rows(c),
            curve=rows(curve),
            sizes=rows(c[c.cohort_age_month == 0]),
            mix=rows(pd.crosstab(u.month, u.type).reset_index()),
            frequency=rows(
                a.groupby("customer_id")
                .order_id.nunique()
                .value_counts()
                .sort_index()
                .rename_axis("orders")
                .reset_index(name="customers")
            ),
            segments=rows(
                aggregate(
                    a.merge(customers[["customer_id", "guest_segment"]]),
                    "guest_segment",
                )
            ),
        )
    m = aggregate(a, "month")
    cat = aggregate(a, "category_name").sort_values("revenue", ascending=False)
    if page == "demand":
        d = metrics("total_units_sold total_revenue")
        periods = pd.PeriodIndex(m.month, freq="M")
        valid = pd.Series(periods.astype("int64")).diff().eq(1)
        if f.start_date and f.start_date.day != 1:
            valid &= m.month.shift() != str(f.start_date)[:7]
        if f.end_date and not pd.Timestamp(f.end_date).is_month_end:
            valid &= m.month != str(f.end_date)[:7]
        for v in ["units", "revenue"]:
            m[v + "_growth_pct"] = (100 * m[v].pct_change()).where(
                valid & m[v].shift().gt(0)
            )
        if len(m):
            d.update(
                {
                    "Top category by units": cat.loc[
                        cat.units.idxmax(), "category_name"
                    ],
                    "Peak units": m.loc[m.units.idxmax(), "month"],
                    "Latest units MoM %": rows(m)[-1]["units_growth_pct"],
                }
            )
        table = aggregate(a, ["category_name", "month"])
        return dict(
            k=d,
            monthly=rows(m),
            categories=rows(cat),
            quarterly=rows(aggregate(a, "quarter")),
            table=rows(table),
        )
    return dict(
        k=metrics(
            "total_revenue total_orders total_units_sold inventory_fill_rate completed_orders cancelled_orders cancellation_rate total_customers total_products average_order_value repeat_purchase_rate stockout_frequency"
        ),
        monthly=rows(m),
        categories=rows(cat),
        table=rows(
            aggregate(a, ["product_name", "category_name"]).sort_values(
                "revenue", ascending=False
            )
        ),
        quarterly=rows(aggregate(a, "quarter")),
        status=rows(
            s.groupby("order_status").order_id.nunique().reset_index(name="orders")
        ),
    )
