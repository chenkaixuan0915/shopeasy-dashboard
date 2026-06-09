import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from functools import reduce

# Set the initial state of the browser tab title, page icon, layout width, and sidebar.
st.set_page_config(
    page_title="ShopEasy Dashboard",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# `@st.cache_data` caches the results of each loading function.
# Streamlit avoids repeatedly reading the same CSV file whenever the filter criteria change,
# thus ensuring smooth operation of the data dashboard.

@st.cache_data
def load_sales():
    # Convert the sales date from text format to date and time format.
    df = pd.read_csv("sales_data.csv", parse_dates=["date_of_sale"])
    # Derivative Key Performance Indicator Revenue: Sales Volume Multiplied by Unit Price
    df["revenue"] = df["quantity_sold"] * df["unit_price"]
    return df

@st.cache_data
def load_inventory():
    # The inventory records used by the inventory monitoring module
    return pd.read_csv("inventory_data.csv")

# The application loads two datasets at once upon startup,
# and the script is rerun after each interaction,
# but the caching function avoids repeated file read and write operations.

sales_df = load_sales()
inventory_df = load_inventory()

# SIDEBAR CONTROLS
st.sidebar.image(
    "https://img.icons8.com/color/96/shopping-cart--v1.png", width=60
)
st.sidebar.title("ShopEasy Filters")

# Dynamically generate sales category options from a CSV file, with an additional "All" option.
categories = ["All"] + sorted(sales_df["category"].unique().tolist())
selected_category = st.sidebar.selectbox("Product Category", categories)

# The range of dates selectors is limited by the earliest and latest dates in the dataset.
min_date = sales_df["date_of_sale"].min().date()
max_date = sales_df["date_of_sale"].max().date()
date_range = st.sidebar.date_input(
    "Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

# Distinguish between inventory control module and sales control module
st.sidebar.markdown("---")
st.sidebar.subheader("Inventory Settings")

# Drag the slider to change the inventory alarm threshold
stock_threshold = st.sidebar.slider(
    "Low-Stock Threshold (units)", min_value=1, max_value=100, value=20
)
inv_categories = ["All"] + sorted(inventory_df["category"].unique().tolist())
inv_category = st.sidebar.selectbox("Inventory Category", inv_categories)

# APPLY SALES FILTERS
filtered = sales_df.copy()

# Filter products based on the options.
if selected_category != "All":
    filtered = filtered[filtered["category"] == selected_category]

# Ensure that filtering is performed only when the user selects a complete start and end date range.
if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start_date, end_date = date_range
    filtered = filtered[
        (filtered["date_of_sale"].dt.date >= start_date)
        & (filtered["date_of_sale"].dt.date <= end_date)
    ]

# MAIN HEADER
st.title("🛒 ShopEasy Sales Analytics & Inventory Management Dashboard")
st.caption(
    "Real-time sales performance, trend analysis, and stock monitoring for ShopEasy Sdn Bhd."
)
st.markdown("---")

# KEY BUSINESS METRICS - SECTION B(a)
st.subheader("📊 Key Business Metrics")

# Convert filtered Pandas columns into NumPy arrays so the dashboard explicitly
# uses NumPy numerical operations in addition to Pandas DataFrame processing.
revenue_array = filtered["revenue"].to_numpy()
quantity_array = filtered["quantity_sold"].to_numpy()
price_array = filtered["unit_price"].to_numpy()

# Total Revenue: NumPy sums the filtered revenue array.
total_revenue = np.sum(revenue_array)
# Total Units Sold: NumPy sums the filtered quantity array.
total_units = np.sum(quantity_array)
# Average Selling Price: NumPy computes the mean, with empty-data protection.
avg_price = np.mean(price_array) if len(price_array) > 0 else 0
# Number of transactions
num_transactions = len(filtered)

col1, col2, col3, col4 = st.columns(4)
col1.metric("💰 Total Revenue", f"RM {total_revenue:,.2f}")
col2.metric("📦 Total Units Sold", f"{int(total_units):,}")
col3.metric("🏷️ Avg Selling Price", f"RM {avg_price:,.2f}")
col4.metric("🧾 Transactions", f"{num_transactions:,}")

st.markdown("---")

# FILTERED SALES DATA TABLE - SECTION B(a)
st.subheader("📋 Filtered Sales Records")
display_cols = [
    "date_of_sale",
    "product_name",
    "category",
    "quantity_sold",
    "unit_price",
    "revenue",
]
st.dataframe(
    filtered[display_cols].sort_values("date_of_sale", ascending=False).reset_index(drop=True),
    use_container_width=True,
    height=280,
)

st.markdown("---")

# SALES VISUALIZATIONS - SECTION B(b)
st.subheader("📈 Sales Visualizations")

# If all rows of data are removed from the filter criteria, the system will display a warning message.
if len(filtered) == 0:
    st.warning("No data available for the selected filters. Please adjust the sidebar filters.")
else:
    # Chart 1: Bar chart showing total revenue by product category - Section B(b)(I)
    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("**Revenue by Product Category**")
        # Transactions are sorted in descending order, grouped by category, and the total revenue of each group is calculated.
        rev_by_cat = (
            filtered.groupby("category")["revenue"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        fig1, ax1 = plt.subplots(figsize=(6, 4))

        # Generate one color for each product category. This variable is passed
        # into ax1.bar() below, so it must be defined before the bar chart is drawn.
        colors = sns.color_palette("Set2", len(rev_by_cat))

        bars = ax1.bar(
            rev_by_cat["category"],
            rev_by_cat["revenue"],
            color=colors,
            edgecolor="white",
        )

        ax1.set_xlabel("Category", fontsize=10)
        ax1.set_ylabel("Total Revenue (RM)", fontsize=10)
        ax1.set_title("Total Revenue by Category", fontsize=12, fontweight="bold")
        # Set the vertical axis format to Ringgit.
        ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"RM {x:,.0f}"))

        # Add numerical labels above each bar.
        for bar in bars:
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 100,
                f"RM {bar.get_height():,.0f}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

        # Avoid overlap
        plt.xticks(rotation=20, ha="right")
        plt.tight_layout()

        # Render the Matplotlib chart in Streamlit, then close the image to avoid consuming memory.
        st.pyplot(fig1)
        plt.close(fig1)

    # Chart 2: Pie chart showing category revenue share - Section B(b)(III)
    with col_right:
        st.markdown("**Category Revenue Share**")
        fig2, ax2 = plt.subplots(figsize=(6, 4))

        # Use the same data frame for categorizing income as the bar chart.
        wedges, texts, autotexts = ax2.pie(
            rev_by_cat["revenue"],
            labels=rev_by_cat["category"],
            autopct="%1.1f%%",
            colors=sns.color_palette("Set2", len(rev_by_cat)),
            startangle=140,
            wedgeprops=dict(edgecolor="white", linewidth=1.5),
        )

        for autotext in autotexts:
            autotext.set_fontsize(8)

        ax2.set_title("Revenue Share by Category", fontsize=12, fontweight="bold")
        plt.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

    # Chart 3: Monthly sales trend over time - Section B(b)(II)
    st.markdown("**Monthly Sales Trend**")
    trend = filtered.copy()
    trend["month"] = trend["date_of_sale"].dt.to_period("M").astype(str)

    # Revenue is presented as a line graph, while sales volume is presented as a background bar chart.
    monthly = trend.groupby("month").agg(
        total_revenue=("revenue", "sum"),
        total_units=("quantity_sold", "sum"),
    ).reset_index()

    fig3, ax3 = plt.subplots(figsize=(12, 4))

    # Main y-axis
    ax3.plot(
        monthly["month"],
        monthly["total_revenue"],
        marker="o",
        color="#2196F3",
        linewidth=2.5,
        markersize=6,
        label="Revenue (RM)",
    )

    # Secondary y-axis
    ax3b = ax3.twinx()
    ax3b.bar(
        monthly["month"],
        monthly["total_units"],
        alpha=0.25,
        color="#FF9800",
        label="Units Sold",
    )

    ax3.set_xlabel("Month", fontsize=10)
    ax3.set_ylabel("Total Revenue (RM)", color="#2196F3", fontsize=10)
    ax3b.set_ylabel("Units Sold", color="#FF9800", fontsize=10)
    ax3.set_title("Monthly Revenue Trend & Units Sold", fontsize=12, fontweight="bold")
    ax3.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"RM {x:,.0f}"))

    plt.xticks(rotation=30, ha="right")

    # Combine the legends of the two vertical axes so that the chart displays only one legend.
    lines1, labels1 = ax3.get_legend_handles_labels()
    lines2, labels2 = ax3b.get_legend_handles_labels()
    ax3.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9)

    plt.tight_layout()
    st.pyplot(fig3)
    plt.close(fig3)

    # Chart 4: Scatter plot for unit price vs quantity sold - another additional chart
    st.markdown("**Price vs Quantity Sold (Scatter)**")

    fig4, ax4 = plt.subplots(figsize=(10, 4))

    # Each category will be assigned a unique color.
    cat_list = filtered["category"].unique().tolist()
    palette = dict(zip(cat_list, sns.color_palette("Set1", len(cat_list))))

    for cat in cat_list:
        sub = filtered[filtered["category"] == cat]
        ax4.scatter(
            sub["unit_price"],
            sub["quantity_sold"],
            label=cat,
            color=palette[cat],
            alpha=0.7,
            edgecolors="white",
            s=80,
        )

    ax4.set_xlabel("Unit Price (RM)", fontsize=10)
    ax4.set_ylabel("Quantity Sold", fontsize=10)
    ax4.set_title("Unit Price vs Quantity Sold by Category", fontsize=12, fontweight="bold")
    ax4.legend(fontsize=9, title="Category")

    plt.tight_layout()
    st.pyplot(fig4)
    plt.close(fig4)

st.markdown("---")

# INVENTORY MANAGEMENT - SECTION B(c)
st.subheader("📦 Inventory Management")

# Ensure that the original dataset remains unchanged during Streamlit reruns.
inv_filtered = inventory_df.copy()
if inv_category != "All":
    inv_filtered = inv_filtered[inv_filtered["category"] == inv_category]

# FUNCTIONAL PROGRAMMING PIPELINE: filter(), map(), and reduce()
products_list = inv_filtered.to_dict("records")

# filter(): Only keep items whose inventory quantity is below the selected threshold.
low_stock_products = list(filter(lambda p: p["stock_quantity"] < stock_threshold, products_list))

# map(): Converts the dictionary of products with insufficient stock into the corresponding stock quantity.
low_stock_quantities = list(map(lambda p: p["stock_quantity"], low_stock_products))

# reduce(): sums up all the quantities that are out of stock.
total_at_risk = reduce(lambda acc, qty: acc + qty, low_stock_quantities, 0)

# INVENTORY METRICS
c1, c2, c3 = st.columns(3)
c1.metric("🏭 Total Products", len(inv_filtered))
c2.metric("⚠️ Low-Stock Items", len(low_stock_products))
c3.metric("📉 Units at Risk", total_at_risk)

# The warning message will only appear if there are items that are out of stock.
if low_stock_products:
    st.warning(
        f"⚠️ **{len(low_stock_products)} product(s)** have stock below the threshold of **{stock_threshold} units**. "
        f"Total units at risk: **{total_at_risk}**."
    )
    # Sort in ascending order, placing the most urgent inventory issues at the top.
    low_df = pd.DataFrame(low_stock_products).sort_values("stock_quantity")
    st.dataframe(low_df, use_container_width=True)
else:
    st.success(f"✅ All products are above the stock threshold of {stock_threshold} units.")

# FULL INVENTORY TABLE WITH STOCK STATUS
st.markdown("**Full Inventory Table**")

inv_display = inv_filtered.copy()
# Add easy-to-understand status labels based on the selected threshold.
inv_display["status"] = inv_display["stock_quantity"].apply(
    lambda q: "🔴 Low Stock" if q < stock_threshold else "🟢 OK"
)
# When product inventory is below the threshold, the entire row is highlighted.
def highlight_status(row):
    if row["status"] == "🔴 Low Stock":
        return ["background-color: #ffe0e0"] * len(row)
    return [""] * len(row)

st.dataframe(
    inv_display.style.apply(highlight_status, axis=1),
    use_container_width=True,
    height=350,
)

# INVENTORY BAR CHART
st.markdown("**20 Lowest Stock Levels by Product**")

# Show the items with the lowest inventory.
inv_chart = inv_filtered.sort_values("stock_quantity").head(20)
fig5, ax5 = plt.subplots(figsize=(12, 5))

# Bars below the threshold are displayed in red, while normal bars are displayed in green.
bar_colors = [
    "#e74c3c" if q < stock_threshold else "#2ecc71"
    for q in inv_chart["stock_quantity"]
]

# Horizontal bars
ax5.barh(
    inv_chart["product_name"],
    inv_chart["stock_quantity"],
    color=bar_colors,
    edgecolor="white",
)

ax5.axvline(
    x=stock_threshold,
    color="orange",
    linestyle="--",
    linewidth=2,
    label=f"Threshold: {stock_threshold}",
)

ax5.set_xlabel("Stock Quantity", fontsize=10)
ax5.set_title("Lowest Current Stock Levels (Red = Low Stock)", fontsize=12, fontweight="bold")
ax5.legend(fontsize=9)

plt.tight_layout()
st.pyplot(fig5)
plt.close(fig5)

# FOOTER
st.markdown("---")
st.caption("ShopEasy Sdn Bhd © 2024 | Built with Streamlit, Pandas, NumPy, Matplotlib & Seaborn")
