
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st


def create_hexbin(df):

    data = df.copy()

    # Clean numeric columns
    for col in ["Rating", "Reviews", "Installs", "Size_MB"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data["App"] = data["App"].fillna("").astype(str)
    data["Category"] = data["Category"].fillna("").astype(str)

    # Required categories
    categories = [
        "GAME", "BEAUTY", "BUSINESS", "COMICS",
        "COMMUNICATION", "DATING", "ENTERTAINMENT",
        "SOCIAL", "EVENTS"
    ]

    # Apply Task 5 filters
    data = data[
        (data["Rating"] > 3.5) &
        (data["Installs"] > 50000) &
        (data["Reviews"] > 500) &
        (data["Size_MB"].between(10, 100)) &
        (data["Category"].isin(categories)) &
        (~data["App"].str.contains("S", case=False, na=False))
    ].dropna(
        subset=["Rating", "Reviews", "Installs", "Size_MB"]
    ).copy()

    if data.empty:
        st.warning("No apps match the Task 5 filters.")
        return

    # Category translations
    translations = {
        "BEAUTY": "सुंदरता",
        "BUSINESS": "வணிகம்",
        "DATING": "Partnersuche"
    }

    available_categories = sorted(data["Category"].unique())

    selected_category = st.selectbox(
        "Select App Category",
        ["All Categories"] + available_categories,
        format_func=lambda x: (
            "All Categories" if x == "All Categories"
            else translations.get(
                x, x.replace("_", " ").title()
            )
        )
    )

    # Preserve all eligible categories for category-level IQR
    # detection, even when the chart is filtered to one category.
    outlier_records = []

    for category, group in data.groupby("Category"):

        q1_size = group["Size_MB"].quantile(0.25)
        q3_size = group["Size_MB"].quantile(0.75)
        iqr_size = q3_size - q1_size

        q1_rating = group["Rating"].quantile(0.25)
        q3_rating = group["Rating"].quantile(0.75)
        iqr_rating = q3_rating - q1_rating

        size_lower = q1_size - 1.5 * iqr_size
        size_upper = q3_size + 1.5 * iqr_size

        rating_lower = q1_rating - 1.5 * iqr_rating
        rating_upper = q3_rating + 1.5 * iqr_rating

        category_outliers = group[
            (group["Size_MB"] < size_lower) |
            (group["Size_MB"] > size_upper) |
            (group["Rating"] < rating_lower) |
            (group["Rating"] > rating_upper)
        ].copy()

        outlier_records.append(category_outliers)

    if outlier_records:
        all_outliers = pd.concat(
            outlier_records,
            ignore_index=True
        )
    else:
        all_outliers = pd.DataFrame(columns=data.columns)

    # Apply chart category selection
    if selected_category == "All Categories":
        chart_data = data.copy()
        outliers = all_outliers.copy()
    else:
        chart_data = data[
            data["Category"] == selected_category
        ].copy()

        outliers = all_outliers[
            all_outliers["Category"] == selected_category
        ].copy()

    if chart_data.empty:
        st.warning("No matching apps found.")
        return

    # Hexagonal bin calculation
    bin_size = 0.08

    x = (chart_data["Size_MB"] - 10) / 90
    y = (chart_data["Rating"] - 3.5) / 1.5

    chart_data["Hex_Row"] = np.floor(
        y / bin_size
    ).astype(int)

    chart_data["Hex_Col"] = np.floor(
        (
            x -
            (chart_data["Hex_Row"] % 2) * bin_size / 2
        ) / bin_size
    ).astype(int)

    hex_data = chart_data.groupby(
        ["Hex_Row", "Hex_Col"]
    ).agg(
        Average_Installs=("Installs", "mean"),
        App_Count=("App", "count"),
        Average_Size=("Size_MB", "mean"),
        Average_Rating=("Rating", "mean"),
        Categories=("Category", lambda x: ", ".join(sorted(set(x))))
    ).reset_index()

    hex_data["Size"] = (
        hex_data["Hex_Col"] * bin_size
        + (hex_data["Hex_Row"] % 2) * bin_size / 2
        + bin_size / 2
    ) * 90 + 10

    hex_data["Rating"] = (
        hex_data["Hex_Row"] * bin_size
        + bin_size / 2
    ) * 1.5 + 3.5

    # Subplot layout
    fig = make_subplots(
        rows=2,
        cols=2,
        specs=[
            [{"type": "xy"}, {"type": "xy", "rowspan": 2}],
            [{"type": "xy"}, None]
        ],
        column_widths=[0.82, 0.18],
        row_heights=[0.22, 0.78],
        horizontal_spacing=0.15,
        vertical_spacing=0.07
    )

    # Top histogram: app size
    fig.add_trace(
        go.Histogram(
            x=chart_data["Size_MB"],
            marker=dict(
                color="#ADD8E6",
                line=dict(color="#222222", width=1)
            ),
            name="Size Distribution",
            showlegend=False,
            hovertemplate=(
                "Size: %{x:.1f} MB<br>"
                "Apps: %{y}<extra></extra>"
            )
        ),
        row=1, col=1
    )

    # Hexbin density chart
    fig.add_trace(
        go.Scatter(
            x=hex_data["Size"],
            y=hex_data["Rating"],
            mode="markers",
            marker=dict(
                symbol="hexagon",
                size=19,
                opacity=0.9,
                color=hex_data["Average_Installs"],
                colorscale=(
                    "Pinkyl"
                    if selected_category == "GAME"
                    else "Viridis"
                ),
                showscale=True,
                colorbar=dict(
                    title=dict(
                        text="Average Installs",
                        side="top"
                    ),
                    x=1.04,
                    xanchor="left",
                    y=0.43,
                    len=0.72,
                    thickness=15,
                    tickformat=".2s",
                    outlinewidth=0,
                    tickfont=dict(size=10)
                ),
                line=dict(color="white", width=1)
            ),
            customdata=hex_data[
                [
                    "App_Count",
                    "Average_Installs",
                    "Categories"
                ]
            ].values,
            hovertemplate=(
                "App Size: %{x:.2f} MB<br>"
                "Rating: %{y:.2f}<br>"
                "Number of Apps: %{customdata[0]}<br>"
                "Average Installs: %{customdata[1]:,.0f}<br>"
                "Categories: %{customdata[2]}"
                "<extra></extra>"
            ),
            name="Hexbin Density"
        ),
        row=2, col=1
    )

    # Highlight GAME category in pink when showing all categories
    if selected_category == "All Categories":
        game_data = chart_data[
            chart_data["Category"] == "GAME"
        ]

        if not game_data.empty:
            fig.add_trace(
                go.Scatter(
                    x=game_data["Size_MB"],
                    y=game_data["Rating"],
                    mode="markers",
                    marker=dict(
                        color="#FF69B4",
                        size=8,
                        opacity=0.8,
                        line=dict(color="white", width=1)
                    ),
                    customdata=game_data["App"],
                    name="GAME Apps",
                    hovertemplate=(
                        "GAME App: %{customdata}<br>"
                        "Size: %{x:.2f} MB<br>"
                        "Rating: %{y:.2f}"
                        "<extra></extra>"
                    )
                ),
                row=2, col=1
            )

    # Outlier markers
    if not outliers.empty:
        fig.add_trace(
            go.Scatter(
                x=outliers["Size_MB"],
                y=outliers["Rating"],
                mode="markers",
                marker=dict(
                    color="red",
                    size=11,
                    symbol="circle-open",
                    line=dict(width=2)
                ),
                customdata=outliers[
                    ["App", "Category"]
                ].values,
                hovertemplate=(
                    "Outlier App: %{customdata[0]}<br>"
                    "Category: %{customdata[1]}<br>"
                    "Size: %{x:.2f} MB<br>"
                    "Rating: %{y:.2f}"
                    "<extra></extra>"
                ),
                name="IQR Outliers"
            ),
            row=2, col=1
        )

    # Right histogram: rating distribution
    fig.add_trace(
        go.Histogram(
            y=chart_data["Rating"],
            orientation="h",
            marker=dict(
                color="#90EE90",
                line=dict(color="#222222", width=1)
            ),
            name="Rating Distribution",
            showlegend=False,
            hovertemplate=(
                "Rating: %{y:.2f}<br>"
                "Apps: %{x}<extra></extra>"
            )
        ),
        row=1, col=2
    )

    # Layout
    fig.update_layout(
        title=dict(
            text="App Size vs Rating – Hexbin Density Analysis",
            x=0.02,
            xanchor="left"
        ),
        template="plotly_dark",
        height=700,
        autosize=True,
        showlegend=True,
        legend=dict(
            x=0.77,
            y=1.02,
            xanchor="left",
            yanchor="top",
            font=dict(size=10)
        ),
        bargap=0.08,
        margin=dict(
            l=60,
            r=100,
            t=75,
            b=60
        ),
        font=dict(size=10)
    )

    # Top histogram axes
    fig.update_xaxes(
        range=[10, 105],
        title_text="",
        row=1, col=1
    )

    fig.update_yaxes(
        title_text="",
        row=1, col=1
    )

    # Main hexbin axes
    fig.update_xaxes(
        range=[10, 105],
        title_text="App Size (MB)",
        showgrid=True,
        gridcolor="rgba(150,150,150,0.2)",
        row=2, col=1
    )

    fig.update_yaxes(
        range=[3.5, 5.0],
        title_text="App Rating",
        showgrid=True,
        gridcolor="rgba(150,150,150,0.2)",
        row=2, col=1
    )

    # Right histogram axes
    fig.update_xaxes(
        title_text="",
        showgrid=False,
        row=1, col=2
    )

    fig.update_yaxes(
        range=[3.5, 5.0],
        title_text="",
        showgrid=True,
        gridcolor="rgba(150,150,150,0.2)",
        row=1, col=2
    )

    # Display chart
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "responsive": True,
            "displaylogo": False
        }
    )

    # Outlier analysis
    st.subheader("Category-Level IQR Outlier Analysis")

    st.metric(
        "Detected Outlier Apps",
        len(outliers)
    )

    if outliers.empty:
        st.info(
            "No IQR outliers were detected for this selection."
        )
    else:
        st.dataframe(
            outliers[
                [
                    "App",
                    "Category",
                    "Size_MB",
                    "Rating",
                    "Installs"
                ]
            ].reset_index(drop=True),
            use_container_width=True
        )

    st.caption(
        "Hexagon colour represents average installs per bin. "
        "GAME apps are highlighted in pink in the all-category view. "
        "Outliers are detected separately within each category using "
        "the IQR method. Sentiment subjectivity is unavailable in "
        "the supplied dataset and has not been fabricated."
    )
