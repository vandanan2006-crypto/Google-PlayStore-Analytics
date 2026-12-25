
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st


def create_streamgraph(df):

    data = df.copy()

    # Clean required columns
    for col in ["Rating", "Reviews", "Installs", "Size_MB"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data["Last Updated"] = pd.to_datetime(
        data["Last Updated"], errors="coerce"
    )

    data["App"] = data["App"].fillna("").astype(str)
    data["Category"] = data["Category"].fillna("").astype(str)

    # Task 6 filters
    data = data[
        data["Category"].str.startswith(("T", "P", "B")) &
        (data["Rating"] >= 4.2) &
        (data["Reviews"] > 1000) &
        (data["Size_MB"].between(20, 80)) &
        (data["Installs"] >= 10000) &
        (~data["App"].str.contains(r"\d", na=False))
    ].dropna(
        subset=[
            "Rating", "Reviews", "Installs",
            "Size_MB", "Last Updated"
        ]
    ).copy()

    if data.empty:
        st.warning("No apps match the Task 6 filters.")
        return

    # Category translations
    translations = {
        "TRAVEL_AND_LOCAL": "Voyage et local",
        "PRODUCTIVITY": "Productividad",
        "PHOTOGRAPHY": "写真",
        "BOOKS_AND_REFERENCE": "Books & Reference"
    }

    data["Category_Display"] = data["Category"].map(
        lambda x: translations.get(
            x, x.replace("_", " ").title()
        )
    )

    # Monthly update periods
    data["Month"] = (
        data["Last Updated"].dt.to_period("M").dt.to_timestamp()
    )

    monthly = data.pivot_table(
        index="Month",
        columns="Category_Display",
        values="Installs",
        aggfunc="sum",
        fill_value=0
    )

    # Complete monthly timeline
    timeline = pd.date_range(
        start=monthly.index.min(),
        end=monthly.index.max(),
        freq="MS"
    )

    monthly = monthly.reindex(
        timeline,
        fill_value=0
    )

    monthly.index.name = "Month"

    # Cumulative values
    cumulative = monthly.cumsum()

    # Month-over-month growth
    previous = monthly.shift(1)

    growth = (
        (monthly - previous) /
        previous.replace(0, np.nan)
    ) * 100

    growth = growth.replace(
        [np.inf, -np.inf], np.nan
    )

    # Rolling Z-score using previous three months
    rolling_mean = growth.rolling(
        window=3, min_periods=3
    ).mean().shift(1)

    rolling_std = growth.rolling(
        window=3, min_periods=3
    ).std(ddof=0).shift(1)

    z_score = (
        (growth - rolling_mean) /
        rolling_std.replace(0, np.nan)
    )

    # Anomaly conditions
    anomalies = (
        (growth > 25) &
        (z_score > 2)
    ).fillna(False)

    # View selector
    mode = st.selectbox(
        "Select Streamgraph View",
        [
            "Monthly Installs",
            "Cumulative Installs",
            "Growth Percentage"
        ],
        key="task6_streamgraph_mode"
    )

    if mode == "Monthly Installs":
        plot_data = monthly
        title = "Monthly Update-Linked Installs by Category"
        y_title = "Estimated Installs"

    elif mode == "Cumulative Installs":
        plot_data = cumulative
        title = "Cumulative Update-Linked Installs by Category"
        y_title = "Cumulative Estimated Installs"

    else:
        plot_data = growth
        title = "Month-over-Month Growth by Category"
        y_title = "Growth (%)"

    fig = go.Figure()

    # Add category traces
    for category in plot_data.columns:

        values = plot_data[category]

        if mode == "Growth Percentage":

            fig.add_trace(
                go.Scatter(
                    x=plot_data.index,
                    y=values,
                    mode="lines",
                    name=category,
                    connectgaps=False,
                    line=dict(width=2),
                    hovertemplate=(
                        "<b>%{fullData.name}</b><br>"
                        "Month: %{x|%b %Y}<br>"
                        "Growth: %{y:.2f}%"
                        "<extra></extra>"
                    )
                )
            )

        else:

            fig.add_trace(
                go.Scatter(
                    x=plot_data.index,
                    y=values,
                    mode="lines",
                    name=category,
                    stackgroup="one",
                    connectgaps=False,
                    line=dict(width=0.5),
                    hovertemplate=(
                        "<b>%{fullData.name}</b><br>"
                        "Month: %{x|%b %Y}<br>"
                        "Installs: %{y:,.0f}"
                        "<extra></extra>"
                    )
                )
            )

    # Anomaly positions
    if mode == "Growth Percentage":
        marker_positions = growth
    else:
        marker_positions = plot_data.cumsum(axis=1)

    anomaly_x = []
    anomaly_y = []
    anomaly_labels = []

    for category in anomalies.columns:

        for month in anomalies.index[
            anomalies[category]
        ]:

            value = marker_positions.loc[month, category]

            if pd.notna(value):

                anomaly_x.append(month)
                anomaly_y.append(value)
                anomaly_labels.append(category)

                if len(anomaly_x) <= 15:
                    fig.add_annotation(
                        x=month,
                        y=value,
                        text=f"{category} anomaly",
                        showarrow=True,
                        arrowhead=2,
                        ax=0,
                        ay=-35,
                        font=dict(
                            color="#FF5252",
                            size=10
                        ),
                        bgcolor="rgba(30,30,30,0.85)"
                    )

    # Highlight detected anomalies
    if anomaly_x:

        fig.add_trace(
            go.Scatter(
                x=anomaly_x,
                y=anomaly_y,
                mode="markers",
                name="Detected Anomalies",
                text=anomaly_labels,
                marker=dict(
                    color="#FF3030",
                    size=14,
                    symbol="diamond",
                    line=dict(
                        color="white",
                        width=1.5
                    )
                ),
                hovertemplate=(
                    "<b>Anomaly: %{text}</b><br>"
                    "Month: %{x|%b %Y}<br>"
                    "Value: %{y:,.2f}"
                    "<extra></extra>"
                )
            )
        )

    # Layout
    fig.update_layout(
        title=title,
        template="plotly_dark",
        height=650,
        hovermode="x unified",
        xaxis_title="Month",
        yaxis_title=y_title,
        margin=dict(
            t=80,
            l=60,
            r=40,
            b=60
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        )
    )

    if mode == "Growth Percentage":
        fig.add_hline(
            y=0,
            line_dash="dash",
            line_color="gray"
        )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "responsive": True,
            "displaylogo": False
        }
    )

    # Summary metrics
    anomaly_count = int(anomalies.sum().sum())

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Filtered Apps",
            len(data)
        )

    with col2:
        st.metric(
            "Detected Anomalies",
            anomaly_count
        )

    st.caption(
        "Monthly values are update-linked install estimates, "
        "not actual monthly downloads. Missing category-month "
        "values are filled with zero. Anomalies require monthly "
        "growth above 25% and a rolling Z-score above 2. "
        "The rolling calculation uses historical growth values."
    )
