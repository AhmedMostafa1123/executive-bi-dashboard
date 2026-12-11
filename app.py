"""Executive BI dashboard for the online retail sales data.

Run with:  streamlit run app.py
"""

from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Executive Sales Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

AMBER = "#F59E0B"
TEAL = "#2DD4BF"
INDIGO = "#818CF8"
ROSE = "#FB7185"
MUTED = "#94A3B8"
GRID = "#233149"

DATA_FILE = Path(__file__).parent / "data" / "retail_sales_2011.csv.gz"


def executive_theme() -> go.layout.Template:
    """Dark theme shared by every chart so the page feels like one product."""
    return go.layout.Template(
        layout=go.Layout(
            colorway=[AMBER, TEAL, INDIGO, ROSE, "#38BDF8", "#A3E635"],
            font=dict(family="Inter, Helvetica, Arial, sans-serif", color="#E6EDF7", size=13),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            hoverlabel=dict(bgcolor="#151F32", bordercolor=GRID, font=dict(color="#E6EDF7")),
            xaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID),
            yaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID),
            margin=dict(l=10, r=10, t=48, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
    )


px.defaults.template = executive_theme()
px.defaults.color_discrete_sequence = [AMBER, TEAL, INDIGO, ROSE, "#38BDF8", "#A3E635"]


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading sales data...")
def load_data() -> pd.DataFrame:
    """Load the cleaned sales extract that lives next to this file."""
    df = pd.read_csv(
        DATA_FILE,
        parse_dates=["InvoiceDate"],
        dtype={"Invoice": str, "StockCode": str, "Description": str, "Country": str},
    )
    df["Revenue"] = df["Quantity"] * df["UnitPrice"]
    df["Month"] = df["InvoiceDate"].dt.to_period("M").dt.to_timestamp()
    df["MonthLabel"] = df["Month"].dt.strftime("%b %Y")
    df["Weekday"] = df["InvoiceDate"].dt.day_name()
    df["Hour"] = df["InvoiceDate"].dt.hour
    return df


def money(value: float) -> str:
    if pd.isna(value):
        return "–"
    if abs(value) >= 1_000_000:
        return f"£{value / 1_000_000:,.2f}M"
    if abs(value) >= 1_000:
        return f"£{value / 1_000:,.1f}K"
    return f"£{value:,.0f}"


def change(current: float, previous: float):
    """Percentage change, or None when there is nothing to compare against."""
    if previous is None or pd.isna(previous) or previous == 0:
        return None
    return (current - previous) / previous * 100


def kpi_delta(current: float, previous: float) -> str:
    pct = change(current, previous)
    return "no prior period" if pct is None else f"{pct:+.1f}% vs prior period"


def summarise(frame: pd.DataFrame) -> dict:
    """Headline numbers for one slice of orders."""
    if frame.empty:
        return {}
    orders = frame["Invoice"].nunique()
    customers = frame.loc[frame["CustomerID"].notna(), "CustomerID"].nunique()
    revenue = frame["Revenue"].sum()
    per_customer = frame.loc[frame["CustomerID"].notna()].groupby("CustomerID")["Invoice"].nunique()
    return {
        "revenue": revenue,
        "orders": orders,
        "aov": revenue / orders if orders else 0,
        "customers": customers,
        "units": frame["Quantity"].sum(),
        "repeat_share": (per_customer > 1).mean() * 100 if len(per_customer) else 0,
    }


raw = load_data()

# ----------------------------------------------------------------------------
# Sidebar filters
# ----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Filters")
    st.caption("Every card, chart and download follows these choices.")

    min_day = raw["InvoiceDate"].min().date()
    max_day = raw["InvoiceDate"].max().date()
    default_start = (pd.Timestamp(max_day) - pd.DateOffset(months=6)).date()
    picked = st.date_input(
        "Reporting period",
        value=(default_start, max_day),
        min_value=min_day,
        max_value=max_day,
        help="Pick the first and last day you want to report on.",
    )
    if isinstance(picked, (tuple, list)) and len(picked) == 2:
        start_day, end_day = picked
    else:  # the user is halfway through picking a range
        start_day, end_day = min_day, max_day

    country_rank = raw.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
    countries = st.multiselect(
        "Markets",
        options=list(country_rank.index),
        default=list(country_rank.index),
        help="Country the order was billed to. All markets are selected by default.",
    )

    categories = st.multiselect(
        "Product category",
        options=sorted(raw["Category"].unique()),
        default=sorted(raw["Category"].unique()),
    )

    customer_type = st.radio(
        "Customer type",
        options=["All orders", "Registered only", "Guest only"],
        horizontal=False,
    )

    st.divider()
    top_n = st.slider("Products to list", min_value=5, max_value=25, value=10, step=5)

    st.divider()
    st.caption(
        f"Source: {raw['InvoiceDate'].min():%d %b %Y} – {raw['InvoiceDate'].max():%d %b %Y} · "
        f"{len(raw):,} order lines · {raw['Country'].nunique()} markets"
    )


def slice_orders(frame: pd.DataFrame, start, end) -> pd.DataFrame:
    mask = (
        (frame["InvoiceDate"].dt.date >= start)
        & (frame["InvoiceDate"].dt.date <= end)
        & (frame["Country"].isin(countries))
        & (frame["Category"].isin(categories))
    )
    if customer_type == "Registered only":
        mask &= frame["CustomerID"].notna()
    elif customer_type == "Guest only":
        mask &= frame["CustomerID"].isna()
    return frame.loc[mask]


selected = slice_orders(raw, start_day, end_day)

# previous period of the same length, used for the deltas on the KPI cards
span = (end_day - start_day).days + 1
prev_end = start_day - timedelta(days=1)
prev_start = prev_end - timedelta(days=span - 1)
previous = slice_orders(raw, prev_start, prev_end)

# ----------------------------------------------------------------------------
# Header
# ----------------------------------------------------------------------------
st.title("Executive Sales Dashboard")
st.markdown(
    f"**Online retail performance · {start_day:%d %b %Y} – {end_day:%d %b %Y}**  \n"
    "A single view of revenue, demand and market mix for the management team."
)

if selected.empty:
    st.info(
        "No orders match the current filters. Widen the reporting period or add "
        "markets and categories back in the sidebar to see the dashboard."
    )
    st.stop()

current = summarise(selected)
prior = summarise(previous)

# ----------------------------------------------------------------------------
# KPI cards
# ----------------------------------------------------------------------------
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue", money(current["revenue"]), kpi_delta(current["revenue"], prior.get("revenue")))
c2.metric("Orders", f"{current['orders']:,}", kpi_delta(current["orders"], prior.get("orders")))
c3.metric("Average order value", f"£{current['aov']:,.2f}", kpi_delta(current["aov"], prior.get("aov")))
c4.metric("Registered customers", f"{current['customers']:,}", kpi_delta(current["customers"], prior.get("customers")))
c5.metric("Units sold", f"{current['units']:,.0f}", kpi_delta(current["units"], prior.get("units")))

st.caption(
    f"Deltas compare with {prev_start:%d %b %Y} – {prev_end:%d %b %Y}, "
    "the period of the same length just before the one selected."
)

st.divider()

# ----------------------------------------------------------------------------
# Insight callout
# ----------------------------------------------------------------------------
monthly = (
    selected.groupby("MonthLabel", sort=False)
    .agg(revenue=("Revenue", "sum"), orders=("Invoice", "nunique"))
    .reset_index()
)
best_month = monthly.loc[monthly["revenue"].idxmax()]

by_market = selected.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
by_category = selected.groupby("Category")["Revenue"].sum().sort_values(ascending=False)
guest_share = selected.loc[selected["CustomerID"].isna(), "Revenue"].sum() / current["revenue"] * 100

insight_bits = [
    f"<strong>{best_month['MonthLabel']}</strong> was the strongest month in view with "
    f"{money(best_month['revenue'])} of revenue.",
    f"<strong>{by_market.index[0]}</strong> is the largest market at "
    f"{by_market.iloc[0] / current['revenue'] * 100:.0f}% of revenue.",
    f"<strong>{by_category.index[0]}</strong> leads the product mix at "
    f"{by_category.iloc[0] / current['revenue'] * 100:.0f}%.",
]
# a month that is still in progress would make the month-on-month line misleading
month_end = (selected["InvoiceDate"].max() + pd.offsets.MonthEnd(0)).date()
complete_months = monthly if end_day >= month_end else monthly.iloc[:-1]
if len(complete_months) >= 2:
    latest = complete_months.iloc[-1]
    before = complete_months.iloc[-2]
    mom = change(latest["revenue"], before["revenue"])
    if mom is not None:
        direction = "up" if mom >= 0 else "down"
        insight_bits.append(
            f"Revenue in {latest['MonthLabel']} was {direction} {abs(mom):.1f}% "
            f"versus {before['MonthLabel']}."
        )
if current["customers"]:
    insight_bits.append(
        f"{guest_share:.0f}% of revenue still comes from guest checkouts and "
        f"{current['repeat_share']:.0f}% of registered customers bought more than once."
    )
else:
    insight_bits.append(
        f"All {current['orders']:,} orders in view are guest checkouts, "
        f"so there is no customer history to measure loyalty against."
    )

st.markdown(
    """
    <div style="border-left:4px solid #F59E0B;background:#151F32;padding:16px 20px;
                border-radius:8px;margin-bottom:8px">
      <div style="color:#F59E0B;font-size:12px;letter-spacing:.12em;font-weight:700;
                  text-transform:uppercase;margin-bottom:8px">Automated insight</div>
      <div style="color:#E6EDF7;font-size:15px;line-height:1.7">%s</div>
    </div>
    """
    % " ".join(insight_bits),
    unsafe_allow_html=True,
)

st.divider()

# ----------------------------------------------------------------------------
# Chart 1 + 2: trend and market comparison
# ----------------------------------------------------------------------------
left, right = st.columns([3, 2])

with left:
    st.subheader("Revenue trend")
    if end_day < month_end:
        st.caption("The last month in view is still in progress in the source data.")
    fig = go.Figure()
    fig.add_bar(
        x=monthly["MonthLabel"],
        y=monthly["revenue"],
        name="Revenue",
        marker_color=AMBER,
        marker_line_width=0,
        hovertemplate="%{x}<br>Revenue £%{y:,.0f}<extra></extra>",
    )
    fig.add_scatter(
        x=monthly["MonthLabel"],
        y=monthly["orders"],
        name="Orders",
        mode="lines+markers",
        yaxis="y2",
        line=dict(color=TEAL, width=3),
        marker=dict(size=7),
        hovertemplate="%{x}<br>Orders %{y:,.0f}<extra></extra>",
    )
    fig.update_layout(
        yaxis=dict(title="Revenue (£)", tickformat=",.0f"),
        yaxis2=dict(title="Orders", overlaying="y", side="right", showgrid=False),
        hovermode="x unified",
        height=380,
    )
    st.plotly_chart(fig, width="stretch")

with right:
    st.subheader("Market comparison")
    st.caption(
        f"{by_market.index[0]} alone is {by_market.iloc[0] / current['revenue'] * 100:.0f}% of revenue, "
        "so it is left out here and the other markets are shown on their own scale."
    )
    market_top = by_market.drop(by_market.index[0]).head(10).iloc[::-1]
    if market_top.empty:
        st.info("This selection only contains one market, so there is nothing to compare.")
    else:
        fig = px.bar(
            x=market_top.values,
            y=market_top.index,
            orientation="h",
            color=market_top.values,
            color_continuous_scale=[[0, "#334155"], [1, AMBER]],
            labels={"x": "Revenue (£)", "y": ""},
        )
        fig.update_layout(height=380, coloraxis_showscale=False, showlegend=False)
        fig.update_traces(hovertemplate="%{y}<br>Revenue £%{x:,.0f}<extra></extra>")
        st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------
# Chart 3: category to product drilldown
# ----------------------------------------------------------------------------
st.subheader("Where the money comes from")
st.caption("Click a block to drill from category into the products inside it.")

tree = (
    selected.groupby(["Category", "Description"], as_index=False)["Revenue"]
    .sum()
    .sort_values("Revenue", ascending=False)
)
fig = px.treemap(
    tree,
    path=[px.Constant("All categories"), "Category", "Description"],
    values="Revenue",
    color="Revenue",
    color_continuous_scale=[[0, "#1E293B"], [0.5, "#B45309"], [1, AMBER]],
)
fig.update_layout(height=430, margin=dict(l=6, r=6, t=30, b=6), coloraxis_showscale=False)
fig.update_traces(
    textinfo="label+percent parent",
    hovertemplate="%{label}<br>Revenue £%{value:,.0f}<extra></extra>",
)
st.plotly_chart(fig, width="stretch")

# ----------------------------------------------------------------------------
# Chart 4 + product table
# ----------------------------------------------------------------------------
left, right = st.columns([2, 3])

with left:
    st.subheader("When customers buy")
    st.caption("Revenue by day of week and hour of the order.")
    order_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    heat = (
        selected.pivot_table(index="Weekday", columns="Hour", values="Revenue", aggfunc="sum")
        .reindex(order_days)
        .fillna(0)
    )
    fig = px.imshow(
        heat,
        aspect="auto",
        color_continuous_scale=[[0, "#0B1220"], [0.5, "#B45309"], [1, AMBER]],
        labels=dict(x="Hour of day", y="", color="Revenue"),
    )
    fig.update_layout(height=330, coloraxis_showscale=False)
    fig.update_traces(hovertemplate="%{y} %{x}:00<br>Revenue £%{z:,.0f}<extra></extra>")
    st.plotly_chart(fig, width="stretch")

with right:
    st.subheader(f"Top {top_n} products")
    products = (
        selected.groupby(["Description", "Category"], as_index=False)
        .agg(revenue=("Revenue", "sum"), units=("Quantity", "sum"))
        .sort_values("revenue", ascending=False)
        .head(top_n)
    )
    products["share"] = products["revenue"] / current["revenue"] * 100
    st.dataframe(
        products.rename(
            columns={
                "Description": "Product",
                "Category": "Category",
                "revenue": "Revenue (£)",
                "units": "Units",
                "share": "Share of revenue (%)",
            }
        ),
        hide_index=True,
        width="stretch",
        height=330,
        column_config={
            "Revenue (£)": st.column_config.NumberColumn(format="%.2f"),
            "Share of revenue (%)": st.column_config.ProgressColumn(
                format="%.1f%%", min_value=0, max_value=float(max(products["share"].max(), 1))
            ),
        },
    )

# ----------------------------------------------------------------------------
# Download + data preview
# ----------------------------------------------------------------------------
st.divider()
st.subheader("Take the numbers with you")

export = selected.drop(columns=["Month", "MonthLabel", "Weekday", "Hour"]).copy()
export["InvoiceDate"] = export["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M")
export = export.sort_values("InvoiceDate")

d1, d2 = st.columns([1, 3])
with d1:
    st.download_button(
        "Download filtered data (CSV)",
        data=export.to_csv(index=False).encode("utf-8"),
        file_name=f"retail_sales_{start_day:%Y%m%d}_{end_day:%Y%m%d}.csv",
        mime="text/csv",
        width="stretch",
    )
with d2:
    st.caption(
        f"{len(export):,} order lines · {export['Invoice'].nunique():,} invoices · "
        f"ready for Excel or a pivot table."
    )

with st.expander("Preview the filtered rows"):
    st.dataframe(export.head(200), hide_index=True, width="stretch")

st.caption(
    "Built by Ahmed Mostafa · Data: Online Retail II (UCI Machine Learning Repository) · "
    "Amounts in GBP."
)
