
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# Load saved results
raw = pd.read_csv("dataset/category_metrics.csv", index_col=0)
normalized = pd.read_csv("dataset/normalized_metrics.csv", index_col=0)
clustered = pd.read_csv("dataset/clustered_metrics.csv", index_col=0)
ranking = pd.read_csv("dataset/category_ranking.csv", index_col=0)

# Six heatmap metrics
columns = [
    "Weighted_Rating",
    "Total_Reviews",
    "Total_Installs",
    "Average_Size",
    "Engagement_Rate",
    "Update_Recency"
]

# Use hierarchical clustering order
categories = clustered.index.tolist()

# Add rank annotations to category names
def category_label(category):
    rank = int(ranking.loc[category, "Rank"])
    if rank <= 3:
        return f"{category} ⭐ Top {rank}"
    elif rank >= 8:
        return f"{category} ↓ Bottom {11-rank}"
    return category

labels = [category_label(c) for c in categories]

def create_heatmap(mode="Normalized"):

    if mode == "Raw":
        values = raw.loc[categories, columns]

        # Scale each metric separately for heatmap colours
        color_values = (
            (values - values.min()) /
            (values.max() - values.min()).replace(0, 1)
        )

        display_values = values.round(2).astype(str)

    else:
        values = normalized.loc[categories, columns]
        color_values = values
        display_values = values.round(2).astype(str)

    fig = go.Figure(data=go.Heatmap(
        z=color_values.values,
        x=[
            "Rating", "Total Reviews", "Total Installs",
            "Average Size", "Engagement Rate", "Update Recency"
        ],
        y=labels,
        text=display_values.values,
        texttemplate="%{text}",
        colorscale="RdYlGn",
        zmid=0 if mode == "Normalized" else None,
        colorbar=dict(title="Z-score" if mode == "Normalized"
                      else "Scaled value"),
        hovertemplate=(
            "Category: %{y}<br>"
            "Metric: %{x}<br>"
            "Value: %{text}<extra></extra>"
        )
    ))

    fig.update_layout(
        title=f"Google Play Store Category Performance ({mode})",
        xaxis_title="Performance Metrics",
        yaxis_title="App Categories",
        height=650,
        template="plotly_white"
    )

    return fig
