"""
Revenue Analytics Dashboard
----------------------------
Streamlit + Plotly dashboard for e-commerce revenue analytics.

Reads from cleaned CSV data (offline mode) or PostgreSQL warehouse (live mode).

Usage:
    streamlit run dashboard/app.py
"""

import os
import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Revenue Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
CLEANED_DATA_PATH = os.path.join(BASE_DIR, "data", "processed", "cleaned_data.csv")


# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="st-"] {
        font-family: 'Inter', sans-serif;
    }
    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 1rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.2rem;
        border-radius: 12px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
    }
    .metric-card h3 {
        font-size: 0.85rem;
        font-weight: 400;
        opacity: 0.9;
        margin-bottom: 0.3rem;
    }
    .metric-card h1 {
        font-size: 1.8rem;
        font-weight: 700;
        margin: 0;
    }
    .metric-green {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        box-shadow: 0 4px 15px rgba(17, 153, 142, 0.3);
    }
    .metric-orange {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        box-shadow: 0 4px 15px rgba(245, 87, 108, 0.3);
    }
    .metric-blue {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        box-shadow: 0 4px 15px rgba(79, 172, 254, 0.3);
    }
    .section-header {
        font-size: 1.3rem;
        font-weight: 600;
        color: #1a1a2e;
        margin-top: 1.5rem;
        margin-bottom: 0.5rem;
        border-left: 4px solid #667eea;
        padding-left: 12px;
    }
    div[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
    }
    div[data-testid="stSidebar"] .stMarkdown p,
    div[data-testid="stSidebar"] .stMarkdown h1,
    div[data-testid="stSidebar"] .stMarkdown h2,
    div[data-testid="stSidebar"] .stMarkdown h3 {
        color: white;
    }
</style>
""", unsafe_allow_html=True)


# ── Data Loading ──────────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def load_data():
    """Load cleaned data from CSV."""
    if not os.path.exists(CLEANED_DATA_PATH):
        st.error(f"Cleaned data not found at `{CLEANED_DATA_PATH}`.")
        st.info("Run the ETL pipeline first:\n```\npython scripts/etl_ingest.py\npython scripts/etl_clean.py\n```")
        st.stop()

    df = pd.read_csv(CLEANED_DATA_PATH, parse_dates=["InvoiceDate"])
    return df


def metric_card(title, value, css_class=""):
    """Render a styled metric card."""
    st.markdown(f"""
    <div class="metric-card {css_class}">
        <h3>{title}</h3>
        <h1>{value}</h1>
    </div>
    """, unsafe_allow_html=True)


# ── Main App ──────────────────────────────────────────────────────────────────
def main():
    df = load_data()

    # ── Sidebar ───────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("# 📊 Revenue Analytics")
        st.markdown("---")

        # Date filter
        min_date = df["InvoiceDate"].min().date()
        max_date = df["InvoiceDate"].max().date()
        date_range = st.date_input(
            "📅 Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )

        # Country filter
        countries = ["All"] + sorted(df["Country"].unique().tolist())
        selected_country = st.selectbox("🌍 Country", countries)

        # Page selector
        st.markdown("---")
        page = st.radio(
            "📄 Pages",
            ["🏠 Revenue Overview", "📦 Product Analytics",
             "🌍 Geographic Analysis", "👥 Customer Insights"],
        )

        st.markdown("---")
        st.markdown(
            "<p style='color: #888; font-size: 0.75rem; text-align: center;'>"
            "Revenue Analytics Pipeline v1.0</p>",
            unsafe_allow_html=True,
        )

    # ── Apply filters ─────────────────────────────────────────────────────
    mask = pd.Series(True, index=df.index)
    if len(date_range) == 2:
        mask &= (df["InvoiceDate"].dt.date >= date_range[0]) & (
            df["InvoiceDate"].dt.date <= date_range[1]
        )
    if selected_country != "All":
        mask &= df["Country"] == selected_country

    filtered = df[mask].copy()

    # ── Route to page ─────────────────────────────────────────────────────
    if "Revenue Overview" in page:
        page_revenue_overview(filtered)
    elif "Product Analytics" in page:
        page_product_analytics(filtered)
    elif "Geographic Analysis" in page:
        page_geographic_analysis(filtered)
    elif "Customer Insights" in page:
        page_customer_insights(filtered)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1: Revenue Overview
# ══════════════════════════════════════════════════════════════════════════════
def page_revenue_overview(df):
    st.markdown("## 🏠 Revenue Overview")

    # ── KPI Cards ─────────────────────────────────────────────────────────
    total_revenue = df["TotalAmount"].sum()
    total_orders = df["InvoiceNo"].nunique()
    total_items = df["Quantity"].sum()
    avg_order = total_revenue / total_orders if total_orders > 0 else 0

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_card("Total Revenue", f"£{total_revenue:,.0f}")
    with col2:
        metric_card("Total Orders", f"{total_orders:,}", "metric-green")
    with col3:
        metric_card("Items Sold", f"{total_items:,}", "metric-orange")
    with col4:
        metric_card("Avg Order Value", f"£{avg_order:,.2f}", "metric-blue")

    st.markdown("")

    # ── Monthly Revenue Trend ─────────────────────────────────────────────
    st.markdown('<p class="section-header">Monthly Revenue Trend</p>', unsafe_allow_html=True)
    monthly = (
        df.groupby(df["InvoiceDate"].dt.to_period("M"))
        .agg(Revenue=("TotalAmount", "sum"), Orders=("InvoiceNo", "nunique"))
        .reset_index()
    )
    monthly["InvoiceDate"] = monthly["InvoiceDate"].astype(str)

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(x=monthly["InvoiceDate"], y=monthly["Revenue"],
               name="Revenue (£)", marker_color="#667eea", opacity=0.8),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=monthly["InvoiceDate"], y=monthly["Orders"],
                   name="Orders", line=dict(color="#f5576c", width=3),
                   mode="lines+markers"),
        secondary_y=True,
    )
    fig.update_layout(
        template="plotly_white", height=400,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=40, b=20),
    )
    fig.update_yaxes(title_text="Revenue (£)", secondary_y=False)
    fig.update_yaxes(title_text="Orders", secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)

    # ── Daily Revenue ─────────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<p class="section-header">Revenue by Day of Week</p>', unsafe_allow_html=True)
        dow = df.groupby("DayOfWeek")["TotalAmount"].sum().reset_index()
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        dow["DayOfWeek"] = pd.Categorical(dow["DayOfWeek"], categories=day_order, ordered=True)
        dow = dow.sort_values("DayOfWeek")
        fig_dow = px.bar(dow, x="DayOfWeek", y="TotalAmount",
                         color="TotalAmount", color_continuous_scale="Viridis",
                         labels={"TotalAmount": "Revenue (£)", "DayOfWeek": ""})
        fig_dow.update_layout(template="plotly_white", height=350, showlegend=False,
                              margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_dow, use_container_width=True)

    with col2:
        st.markdown('<p class="section-header">Revenue by Hour</p>', unsafe_allow_html=True)
        hourly = df.groupby("Hour")["TotalAmount"].sum().reset_index()
        fig_hour = px.area(hourly, x="Hour", y="TotalAmount",
                           color_discrete_sequence=["#667eea"],
                           labels={"TotalAmount": "Revenue (£)", "Hour": "Hour of Day"})
        fig_hour.update_layout(template="plotly_white", height=350,
                               margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_hour, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2: Product Analytics
# ══════════════════════════════════════════════════════════════════════════════
def page_product_analytics(df):
    st.markdown("## 📦 Product Analytics")

    # ── Top 15 Products by Revenue ────────────────────────────────────────
    st.markdown('<p class="section-header">Top 15 Products by Revenue</p>', unsafe_allow_html=True)
    top_products = (
        df.groupby("Description")
        .agg(Revenue=("TotalAmount", "sum"), Quantity=("Quantity", "sum"),
             Orders=("InvoiceNo", "nunique"))
        .sort_values("Revenue", ascending=False)
        .head(15)
        .reset_index()
    )
    fig = px.bar(top_products, x="Revenue", y="Description", orientation="h",
                 color="Revenue", color_continuous_scale="Plasma",
                 hover_data=["Quantity", "Orders"],
                 labels={"Revenue": "Revenue (£)", "Description": ""})
    fig.update_layout(template="plotly_white", height=500, yaxis=dict(autorange="reversed"),
                      margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # ── Product quantity distribution ─────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<p class="section-header">Quantity Distribution</p>', unsafe_allow_html=True)
        fig_qty = px.histogram(df, x="Quantity", nbins=50,
                               color_discrete_sequence=["#764ba2"],
                               labels={"Quantity": "Quantity per Line Item"})
        fig_qty.update_layout(template="plotly_white", height=350,
                              margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_qty, use_container_width=True)

    with col2:
        st.markdown('<p class="section-header">Price Distribution</p>', unsafe_allow_html=True)
        fig_price = px.histogram(df[df["UnitPrice"] < 20], x="UnitPrice", nbins=50,
                                 color_discrete_sequence=["#11998e"],
                                 labels={"UnitPrice": "Unit Price (£)"})
        fig_price.update_layout(template="plotly_white", height=350,
                                margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_price, use_container_width=True)

    # ── Top products table ────────────────────────────────────────────────
    st.markdown('<p class="section-header">Product Performance Table</p>', unsafe_allow_html=True)
    top_table = (
        df.groupby(["StockCode", "Description"])
        .agg(Revenue=("TotalAmount", "sum"), Qty=("Quantity", "sum"),
             AvgPrice=("UnitPrice", "mean"), Orders=("InvoiceNo", "nunique"))
        .sort_values("Revenue", ascending=False)
        .head(25)
        .reset_index()
    )
    top_table["AvgPrice"] = top_table["AvgPrice"].round(2)
    top_table["Revenue"] = top_table["Revenue"].round(2)
    st.dataframe(top_table, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3: Geographic Analysis
# ══════════════════════════════════════════════════════════════════════════════
def page_geographic_analysis(df):
    st.markdown("## 🌍 Geographic Analysis")

    # Revenue by country
    country_rev = (
        df.groupby("Country")
        .agg(Revenue=("TotalAmount", "sum"), Orders=("InvoiceNo", "nunique"),
             Customers=("CustomerID", "nunique"))
        .sort_values("Revenue", ascending=False)
        .reset_index()
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<p class="section-header">Revenue by Country (Top 10)</p>', unsafe_allow_html=True)
        top10 = country_rev.head(10)
        fig = px.bar(top10, x="Country", y="Revenue",
                     color="Revenue", color_continuous_scale="Turbo",
                     hover_data=["Orders", "Customers"],
                     labels={"Revenue": "Revenue (£)"})
        fig.update_layout(template="plotly_white", height=400,
                          margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown('<p class="section-header">Revenue Share by Country</p>', unsafe_allow_html=True)
        # Show top 5 + Others
        top5 = country_rev.head(5).copy()
        others = pd.DataFrame({
            "Country": ["Others"],
            "Revenue": [country_rev.iloc[5:]["Revenue"].sum()],
        })
        pie_data = pd.concat([top5[["Country", "Revenue"]], others], ignore_index=True)
        fig_pie = px.pie(pie_data, values="Revenue", names="Country",
                         color_discrete_sequence=px.colors.qualitative.Set2,
                         hole=0.4)
        fig_pie.update_layout(template="plotly_white", height=400,
                              margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_pie, use_container_width=True)

    # ── Full country table ────────────────────────────────────────────────
    st.markdown('<p class="section-header">Country Performance Summary</p>', unsafe_allow_html=True)
    country_rev["Revenue"] = country_rev["Revenue"].round(2)
    country_rev["AvgOrderValue"] = (country_rev["Revenue"] / country_rev["Orders"]).round(2)
    st.dataframe(country_rev, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4: Customer Insights
# ══════════════════════════════════════════════════════════════════════════════
def page_customer_insights(df):
    st.markdown("## 👥 Customer Insights")

    # Filter out unknown customers
    cust_df = df[df["CustomerID"] != -1].copy()

    # ── RFM Analysis ──────────────────────────────────────────────────────
    st.markdown('<p class="section-header">RFM Analysis (Recency, Frequency, Monetary)</p>',
                unsafe_allow_html=True)

    max_date = cust_df["InvoiceDate"].max()
    rfm = (
        cust_df.groupby("CustomerID")
        .agg(
            Recency=("InvoiceDate", lambda x: (max_date - x.max()).days),
            Frequency=("InvoiceNo", "nunique"),
            Monetary=("TotalAmount", "sum"),
        )
        .reset_index()
    )
    rfm["Monetary"] = rfm["Monetary"].round(2)

    col1, col2, col3 = st.columns(3)
    with col1:
        fig_r = px.histogram(rfm, x="Recency", nbins=30,
                             color_discrete_sequence=["#667eea"],
                             title="Recency Distribution (days)")
        fig_r.update_layout(template="plotly_white", height=300,
                            margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_r, use_container_width=True)
    with col2:
        fig_f = px.histogram(rfm, x="Frequency", nbins=30,
                             color_discrete_sequence=["#11998e"],
                             title="Frequency Distribution")
        fig_f.update_layout(template="plotly_white", height=300,
                            margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_f, use_container_width=True)
    with col3:
        fig_m = px.histogram(rfm[rfm["Monetary"] < rfm["Monetary"].quantile(0.95)],
                             x="Monetary", nbins=30,
                             color_discrete_sequence=["#f5576c"],
                             title="Monetary Distribution (£)")
        fig_m.update_layout(template="plotly_white", height=300,
                            margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_m, use_container_width=True)

    # ── Customer segments ─────────────────────────────────────────────────
    st.markdown('<p class="section-header">Top 20 Customers by Lifetime Value</p>',
                unsafe_allow_html=True)
    top_cust = rfm.sort_values("Monetary", ascending=False).head(20)
    fig_top = px.bar(top_cust, x="CustomerID", y="Monetary",
                     color="Frequency", color_continuous_scale="Viridis",
                     hover_data=["Recency", "Frequency"],
                     labels={"Monetary": "Lifetime Value (£)", "CustomerID": "Customer ID"})
    fig_top.update_layout(template="plotly_white", height=400,
                          margin=dict(l=20, r=20, t=20, b=20),
                          xaxis=dict(type="category"))
    st.plotly_chart(fig_top, use_container_width=True)

    # ── Frequency vs Monetary scatter ─────────────────────────────────────
    st.markdown('<p class="section-header">Frequency vs Monetary Value</p>',
                unsafe_allow_html=True)
    sample = rfm.sample(min(1000, len(rfm)), random_state=42)
    fig_scatter = px.scatter(sample, x="Frequency", y="Monetary",
                             color="Recency", size="Monetary",
                             color_continuous_scale="RdYlGn_r",
                             labels={"Monetary": "Total Spend (£)",
                                     "Frequency": "Number of Orders",
                                     "Recency": "Days Since Last Order"})
    fig_scatter.update_layout(template="plotly_white", height=450,
                              margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig_scatter, use_container_width=True)


# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main()
