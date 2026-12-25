
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def create_calendar_heatmap(df):

    data = df.copy()

    # Convert numeric columns
    for col in ["Rating", "Reviews", "Installs", "Size_MB"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data["Last Updated"] = pd.to_datetime(
        data["Last Updated"], errors="coerce"
    )

    data["App"] = data["App"].fillna("").astype(str)
    data["Category"] = data["Category"].fillna("").astype(str)

    # Task 4 filters
    data = data[
        (data["Rating"] >= 4.0) &
        (data["Installs"] > 10000) &
        (data["Reviews"] > 500) &
        (data["Size_MB"].between(15, 80)) &
        (~data["App"].str.upper().str.startswith(("X", "Y", "Z"))) &
        (~data["App"].str.contains("S", case=False, na=False)) &
        (data["Last Updated"].notna()) &
        (data["Category"].str.startswith(("E", "C", "B")))
    ].copy()

    if data.empty:
        st.warning("No apps match the Task 4 filters.")
        return

    # Top five eligible categories
    top_categories = (
        data.groupby("Category")["Installs"]
        .sum()
        .nlargest(5)
        .index.tolist()
    )

    data = data[data["Category"].isin(top_categories)].copy()

    # Required category translations
    translations = {
        "BEAUTY": "सुंदरता",
        "BUSINESS": "வணிகம்",
        "DATING": "Dating (German translation: Partnersuche)"
    }

    category_options = {
        category: translations.get(
            category, category.replace("_", " ").title()
        )
        for category in top_categories
    }

    selected_category = st.selectbox(
        "Select a category",
        top_categories,
        format_func=lambda x: category_options[x]
    )

    category_data = data[
        data["Category"] == selected_category
    ].copy()

    # Group by update month
    category_data["Month"] = (
        category_data["Last Updated"].dt.to_period("M")
    )

    monthly = category_data.groupby("Month").agg(
        Installs=("Installs", "sum"),
        Reviews=("Reviews", "sum")
    )

    # Include missing months
    all_months = pd.period_range(
        monthly.index.min(),
        monthly.index.max(),
        freq="M"
    )

    monthly = monthly.reindex(all_months, fill_value=0)
    monthly.index.name = "Month"

    # Monthly growth
    monthly["Growth"] = (
        monthly["Installs"].pct_change() * 100
    )

    # Three-month trailing moving average
    monthly["Moving_Average"] = (
        monthly["Installs"].rolling(
            window=3, min_periods=1
        ).mean()
    )

    monthly["Forecast_Status"] = "Historical estimate"

    # Calendar heatmap
    calendar = monthly.reset_index()

    calendar["Year"] = calendar["Month"].dt.year
    calendar["Month_Name"] = calendar["Month"].dt.strftime("%b")

    month_order = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ]

    def make_pivot(column):
        return calendar.pivot(
            index="Year",
            columns="Month_Name",
            values=column
        ).reindex(columns=month_order)

    installs_pivot = make_pivot("Installs")
    reviews_pivot = make_pivot("Reviews")
    growth_pivot = make_pivot("Growth")
    average_pivot = make_pivot("Moving_Average")
    status_pivot = make_pivot("Forecast_Status")

    customdata = [
        [
            [
                reviews_pivot.loc[year, month],
                growth_pivot.loc[year, month],
                average_pivot.loc[year, month],
                status_pivot.loc[year, month]
            ]
            for month in month_order
        ]
        for year in installs_pivot.index
    ]

    fig = go.Figure(go.Heatmap(
        z=installs_pivot.values,
        x=month_order,
        y=installs_pivot.index,
        customdata=customdata,
        colorscale="YlGnBu",
        colorbar=dict(title="Installs"),
        hovertemplate=(
            "<b>Year:</b> %{y}<br>"
            "<b>Month:</b> %{x}<br>"
            "<b>Update-linked installs:</b> %{z:,.0f}<br>"
            "<b>Reviews:</b> %{customdata[0]:,.0f}<br>"
            "<b>Monthly growth:</b> %{customdata[1]:.2f}%<br>"
            "<b>3-month moving average:</b> %{customdata[2]:,.2f}<br>"
            "<b>Status:</b> %{customdata[3]}"
            "<extra></extra>"
        )
    ))

    fig.update_layout(
        title=f"Calendar Heatmap – {category_options[selected_category]}",
        xaxis_title="Month",
        yaxis_title="Year",
        height=500
    )

    st.plotly_chart(fig, use_container_width=True)

    # Monthly trend
    trend = go.Figure()

    trend.add_trace(go.Scatter(
        x=monthly.index.astype(str),
        y=monthly["Installs"],
        mode="lines+markers",
        name="Update-linked installs",
        customdata=monthly[["Reviews", "Growth"]].values,
        hovertemplate=(
            "Month: %{x}<br>"
            "Installs: %{y:,.0f}<br>"
            "Reviews: %{customdata[0]:,.0f}<br>"
            "Growth: %{customdata[1]:.2f}%"
            "<extra></extra>"
        )
    ))

    trend.add_trace(go.Scatter(
        x=monthly.index.astype(str),
        y=monthly["Moving_Average"],
        mode="lines+markers",
        name="3-month moving average",
        line=dict(dash="dash")
    ))

    # Highlight monthly growth above 20%
    high_growth = monthly[
        monthly["Growth"] > 20
    ]

    trend.add_trace(go.Scatter(
        x=high_growth.index.astype(str),
        y=high_growth["Installs"],
        mode="markers",
        marker=dict(color="red", size=12),
        name="Growth above 20%",
        hovertemplate=(
            "Month: %{x}<br>"
            "Installs: %{y:,.0f}<br>"
            "Growth exceeds 20%<extra></extra>"
        )
    ))

    trend.update_layout(
        title="Monthly Trend and 3-Month Moving Average",
        xaxis_title="Update Month",
        yaxis_title="Update-linked installs",
        height=500,
        hovermode="x unified"
    )

    st.plotly_chart(trend, use_container_width=True)

    # Monthly analysis table
    st.subheader("Monthly Analysis")

    display_data = monthly.reset_index()
    display_data["Month"] = display_data["Month"].astype(str)

    display_data["Growth"] = (
        display_data["Growth"].round(2)
    )

    display_data["Moving_Average"] = (
        display_data["Moving_Average"].round(2)
    )

    st.dataframe(
        display_data,
        use_container_width=True
    )

    st.caption(
        "Data limitation: The dataset does not contain sentiment "
        "subjectivity or actual historical monthly downloads. "
        "Installs are grouped by app update month and are therefore "
        "update-linked estimates. The three-month moving average is "
        "descriptive and is not a validated future forecast."
    )
