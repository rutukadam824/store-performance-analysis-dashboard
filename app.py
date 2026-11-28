import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="STOREPULSE | Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================
# CUSTOM DESIGN
# =====================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#0b1120,#111c36,#172554);
    color: #f8fafc;
}
header[data-testid="stHeader"] {
    background: transparent;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#101a30,#172554);
    border-right: 1px solid #334155;
}
[data-testid="stSidebar"] * {
    color: #e2e8f0;
}
h1 {
    color: #60a5fa !important;
    font-weight: 800 !important;
}
h2, h3 {
    color: #93c5fd !important;
}
p, label, .stCaption {
    color: #cbd5e1;
}
[data-testid="stMetric"] {
    background: linear-gradient(145deg,rgba(59,130,246,.20),
                rgba(30,41,59,.75));
    border: 1px solid rgba(96,165,250,.35);
    padding: 20px;
    border-radius: 16px;
    box-shadow: 0 8px 24px rgba(0,0,0,.18);
}
[data-testid="stMetricLabel"] {
    color: #cbd5e1 !important;
}
[data-testid="stMetricValue"] {
    color: #34d399 !important;
    font-weight: 800 !important;
}
[data-testid="stPlotlyChart"] {
    background: rgba(255,255,255,.035);
    border: 1px solid rgba(148,163,184,.18);
    border-radius: 16px;
    padding: 8px;
}
[data-testid="stDataFrame"] {
    border: 1px solid #334155;
    border-radius: 12px;
}
.stDownloadButton button {
    background: linear-gradient(90deg,#2563eb,#7c3aed);
    color: purple;
    border: none;
    border-radius: 10px;
    font-weight: 700;
    padding: 10px 20px;
}
.stDownloadButton button:hover {
    color: purple;
    border: 1px solid #60a5fa;
}
hr {
    border-color: rgba(148,163,184,.22);
}
</style>
""", unsafe_allow_html=True)

# =====================================
# LOAD DATA
# =====================================

DATA_FILE = Path(__file__).parent / "store_data.csv"


@st.cache_data
def load_data(file_path):
    df = pd.read_csv(file_path)

    required = [
        "Date", "Store", "Region", "Category",
        "Product", "Units", "Sales", "Cost"
    ]

    missing = set(required) - set(df.columns)
    if missing:
        raise ValueError(
            f"Missing columns: {', '.join(sorted(missing))}"
        )

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    for col in ["Units", "Sales", "Cost"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=required).copy()
    df = df[
        (df["Units"] >= 0) &
        (df["Sales"] >= 0) &
        (df["Cost"] >= 0)
    ].copy()

    df["Profit"] = df["Sales"] - df["Cost"]

    df["Profit Margin (%)"] = np.where(
        df["Sales"] > 0,
        df["Profit"] / df["Sales"] * 100,
        np.nan
    )

    df["Month"] = df["Date"].dt.to_period("M").astype(str)
    return df


try:
    df = load_data(str(DATA_FILE))
except FileNotFoundError:
    st.error("store_data.csv not found. Keep it beside app.py.")
    st.stop()
except Exception as error:
    st.error(f"Unable to load dataset: {error}")
    st.stop()

if df.empty:
    st.error("The dataset contains no valid records.")
    st.stop()

# =====================================
# SIDEBAR FILTERS
# =====================================

st.sidebar.title("📊 STOREPULSE")
st.sidebar.caption("Store Performance Analytics")
st.sidebar.markdown("---")
st.sidebar.subheader("🔎 Filter Dashboard")

min_date = df["Date"].min().date()
max_date = df["Date"].max().date()

date_range = st.sidebar.date_input(
    "Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

stores = sorted(df["Store"].unique())
regions = sorted(df["Region"].unique())
categories = sorted(df["Category"].unique())

selected_stores = st.sidebar.multiselect(
    "Select Stores", stores, default=stores
)
selected_regions = st.sidebar.multiselect(
    "Select Regions", regions, default=regions
)
selected_categories = st.sidebar.multiselect(
    "Select Categories", categories, default=categories
)

# =====================================
# APPLY FILTERS
# =====================================

filtered_df = df.copy()

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
    filtered_df = filtered_df[
        (filtered_df["Date"].dt.date >= start_date) &
        (filtered_df["Date"].dt.date <= end_date)
    ]

filtered_df = filtered_df[
    filtered_df["Store"].isin(selected_stores) &
    filtered_df["Region"].isin(selected_regions) &
    filtered_df["Category"].isin(selected_categories)
]

# =====================================
# HEADER
# =====================================

st.title("🏬 STOREPULSE")
st.subheader("Store Performance Analytics Dashboard")
st.caption("Monitor sales, profit, products and store performance.")
st.markdown("---")

if filtered_df.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# =====================================
# KEY PERFORMANCE INDICATORS
# =====================================

total_sales = filtered_df["Sales"].sum()
total_cost = filtered_df["Cost"].sum()
total_profit = filtered_df["Profit"].sum()
total_units = filtered_df["Units"].sum()

profit_margin = (
    total_profit / total_sales * 100 if total_sales else 0
)

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("💰 Total Sales", f"₹{total_sales:,.0f}")
c2.metric("💸 Total Cost", f"₹{total_cost:,.0f}")
c3.metric("📈 Total Profit", f"₹{total_profit:,.0f}")
c4.metric("📦 Units Sold", f"{total_units:,.0f}")
c5.metric("🎯 Profit Margin", f"{profit_margin:.2f}%")

st.markdown("---")

# =====================================
# STORE SALES AND PROFIT
# =====================================

st.subheader("📈 Sales & Profit Overview")
left, right = st.columns(2)

with left:
    store_sales = (
        filtered_df.groupby("Store", as_index=False)["Sales"]
        .sum().sort_values("Sales", ascending=False)
    )

    fig = px.bar(
        store_sales, x="Store", y="Sales", color="Store",
        text_auto=".2s", title="Store-wise Sales",
        template="plotly_dark"
    )
    fig.update_layout(showlegend=False, margin=dict(t=55, b=20))
    st.plotly_chart(fig, use_container_width=True)

with right:
    store_profit = (
        filtered_df.groupby("Store", as_index=False)["Profit"]
        .sum().sort_values("Profit", ascending=False)
    )

    fig = px.bar(
        store_profit, x="Store", y="Profit", color="Store",
        text_auto=".2s", title="Store-wise Profit",
        template="plotly_dark"
    )
    fig.update_layout(showlegend=False, margin=dict(t=55, b=20))
    st.plotly_chart(fig, use_container_width=True)

# =====================================
# MONTHLY TREND
# =====================================

st.subheader("📅 Monthly Sales Trend")

monthly = (
    filtered_df.groupby("Month", as_index=False)
    .agg(
        Sales=("Sales", "sum"),
        Profit=("Profit", "sum"),
        Cost=("Cost", "sum")
    ).sort_values("Month")
)

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=monthly["Month"], y=monthly["Sales"],
    mode="lines+markers", name="Sales",
    line=dict(width=3, color="#60a5fa")
))
fig.add_trace(go.Scatter(
    x=monthly["Month"], y=monthly["Profit"],
    mode="lines+markers", name="Profit",
    line=dict(width=3, color="#34d399")
))
fig.update_layout(
    title="Monthly Sales vs Profit",
    xaxis_title="Month", yaxis_title="Amount (₹)",
    template="plotly_dark", hovermode="x unified"
)
st.plotly_chart(fig, use_container_width=True)

# =====================================
# CATEGORY ANALYSIS
# =====================================

st.subheader("🛍️ Category Performance")
left, right = st.columns(2)

category_data = (
    filtered_df.groupby("Category", as_index=False)
    .agg(
        Sales=("Sales", "sum"),
        Profit=("Profit", "sum"),
        Units=("Units", "sum")
    )
)

with left:
    fig = px.pie(
        category_data, names="Category", values="Sales",
        title="Sales Distribution by Category",
        hole=0.45, template="plotly_dark"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        category_data.sort_values("Profit", ascending=False),
        x="Category", y="Profit", color="Category",
        text_auto=".2s", title="Category-wise Profit",
        template="plotly_dark"
    )
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

# =====================================
# REGION ANALYSIS
# =====================================

st.subheader("🌍 Regional Performance")

region_data = (
    filtered_df.groupby("Region", as_index=False)
    .agg(
        Sales=("Sales", "sum"),
        Cost=("Cost", "sum"),
        Profit=("Profit", "sum"),
        Units=("Units", "sum")
    ).sort_values("Sales", ascending=False)
)

fig = px.bar(
    region_data, x="Region", y="Sales",
    color="Profit", text_auto=".2s",
    title="Regional Sales Performance",
    color_continuous_scale="Viridis",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# =====================================
# TOP PRODUCTS
# =====================================

st.subheader("🏆 Top 10 Products")

products = (
    filtered_df.groupby("Product", as_index=False)
    .agg(
        Units=("Units", "sum"),
        Sales=("Sales", "sum"),
        Profit=("Profit", "sum")
    ).sort_values("Sales", ascending=False)
    .head(10)
)

fig = px.bar(
    products.sort_values("Sales"),
    x="Sales", y="Product", orientation="h",
    color="Profit", text_auto=".2s",
    title="Top Products by Sales",
    color_continuous_scale="Teal",
    template="plotly_dark"
)
st.plotly_chart(fig, use_container_width=True)

# =====================================
# DETAILED DATA
# =====================================

st.subheader("📋 Detailed Store Records")

columns = [
    "Date", "Store", "Region", "Category", "Product",
    "Units", "Sales", "Cost", "Profit", "Profit Margin (%)"
]

display_df = filtered_df[columns].copy()
display_df["Date"] = display_df["Date"].dt.strftime("%Y-%m-%d")

st.dataframe(
    display_df, use_container_width=True, hide_index=True
)

# =====================================
# CSV DOWNLOAD
# =====================================

st.download_button(
    "⬇️ Download Filtered Data (CSV)",
    data=filtered_df.to_csv(index=False).encode("utf-8"),
    file_name="store_performance_report.csv",
    mime="text/csv"
)

# =====================================
# BUSINESS INSIGHTS
# =====================================

st.markdown("---")
st.subheader("💡 Business Insights")

sales_by_store = filtered_df.groupby("Store")["Sales"].sum()
sales_by_product = filtered_df.groupby("Product")["Sales"].sum()
profit_by_category = filtered_df.groupby("Category")["Profit"].sum()

best_store = sales_by_store.idxmax()
best_product = sales_by_product.idxmax()
best_category = profit_by_category.idxmax()

a, b, c = st.columns(3)

a.info(
    f"🏬 **Top Store**\n\n{best_store}\n\n"
    f"Sales: ₹{sales_by_store.max():,.0f}"
)
b.success(f"📦 **Top Product by Sales**\n\n{best_product}")
c.warning(f"🛍️ **Most Profitable Category**\n\n{best_category}")

# =====================================
# FOOTER
# =====================================

st.markdown("---")
st.caption(
    "STOREPULSE | Store Performance Analytics Dashboard | "
    "Python • Streamlit • Pandas • NumPy • Plotly"
)