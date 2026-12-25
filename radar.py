
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def create_radar(df):

    data = df.copy()

    # Clean data
    data["App"] = data["App"].fillna("").astype(str)
    data["Type"] = data["Type"].fillna("").astype(str).str.upper()

    for col in ["Installs", "Reviews", "Rating", "Size_MB"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data["Price"] = pd.to_numeric(
        data["Price"].astype(str).str.replace("$", "", regex=False),
        errors="coerce"
    )

    data = data.dropna(
        subset=["Installs", "Reviews", "Rating", "Size_MB", "Price"]
    ).copy()

    # Android version
    android_version = pd.to_numeric(
        data["Android Ver"].astype(str).str.extract(
            r"(\d+\.?\d*)"
        )[0],
        errors="coerce"
    )

    # Apply filters
    data = data[
        (data["Type"].isin(["FREE", "PAID"])) &
        (data["Installs"] >= 10000) &
        (data["Size_MB"] > 15) &
        (data["Content Rating"] == "Everyone") &
        (data["App"].str.len() <= 30) &
        (android_version > 4.0)
    ].copy()

    # Estimated revenue
    data["Revenue"] = data["Installs"] * data["Price"]

    data = data[
        (data["Type"] == "FREE") |
        ((data["Type"] == "PAID") & (data["Revenue"] > 10000))
    ].copy()

    if data.empty:
        st.warning("No apps match the Task 3 filters.")
        return

    # Top five categories
    top_categories = (
        data.groupby("Category")["Installs"]
        .sum().nlargest(5).index.tolist()
    )

    data = data[data["Category"].isin(top_categories)].copy()

    # Weighted rating
    data["Rating_Weight"] = data["Rating"] * data["Reviews"]

    summary = data.groupby(["Category", "Type"]).agg(
        Average_Installs=("Installs", "mean"),
        Total_Reviews=("Reviews", "sum"),
        Average_Size=("Size_MB", "mean"),
        Total_Revenue=("Revenue", "sum"),
        Total_Installs=("Installs", "sum"),
        Weighted_Rating=("Rating_Weight", "sum"),
        Review_Weight=("Reviews", "sum")
    ).reset_index()

    summary["Weighted_Rating"] /= (
        summary["Review_Weight"].replace(0, 1)
    )

    # Engagement rate
    summary["Engagement_Rate"] = (
        summary["Total_Reviews"] /
        summary["Total_Installs"].replace(0, 1) * 100
    )

    metrics = [
        "Average_Installs",
        "Weighted_Rating",
        "Total_Reviews",
        "Average_Size",
        "Total_Revenue",
        "Engagement_Rate"
    ]

    # Percentile normalization
    score_columns = []

    for metric in metrics:
        score = metric + "_Score"
        summary[score] = summary[metric].rank(pct=True) * 100
        score_columns.append(score)

    summary["Composite_Score"] = summary[score_columns].mean(axis=1)

    # Comparison selector
    choice = st.selectbox(
        "Choose comparison",
        ["Overall Comparison"] + top_categories
    )

    if choice == "Overall Comparison":
        chart_data = (
            summary.groupby("Type")[score_columns]
            .mean().reset_index()
        )

        chart_data["Composite_Score"] = (
            summary.groupby("Type")["Composite_Score"].mean().values
        )
    else:
        chart_data = summary[
            summary["Category"] == choice
        ].copy()

    if chart_data.empty:
        st.warning("No matching app data available.")
        return

    # Radar chart
    fig = go.Figure()

    for _, row in chart_data.iterrows():

        values = [row[col] for col in score_columns]

        fig.add_trace(go.Scatterpolar(
            r=values + [values[0]],
            theta=metrics + [metrics[0]],
            fill="toself",
            name=row["Type"]
        ))

    # Better performing type
    winner = chart_data.loc[
        chart_data["Composite_Score"].idxmax(), "Type"
    ]

    st.success(f"Better performing app type: {winner}")

    fig.update_layout(
        title="Free vs Paid Apps – Performance Radar",
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100]
            )
        ),
        annotations=[
            dict(
                text=f"Better Performance: {winner}",
                x=0.5,
                y=1.12,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(size=15, color="green")
            )
        ],
        showlegend=True,
        height=650
    )

    st.plotly_chart(fig, use_container_width=True)


