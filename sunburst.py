
import pandas as pd
import plotly.graph_objects as go


def create_sunburst():

    df = pd.read_csv("dataset/cleaned_googleplaystore.csv")

    # Convert columns safely
    for col in ["Rating", "Installs", "Reviews", "Size_MB"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Task 2 filters
    filtered = df[
        (df["Rating"] >= 4.0) &
        (df["Installs"] > 10000) &
        (df["Reviews"] > 1000) &
        (df["Size_MB"].between(15, 80)) &
        (~df["App"].fillna("").str.contains(r"\d")) &
        (~df["Category"].fillna("").str.startswith(
            ("A", "C", "G", "S")
        ))
    ].copy()

    if filtered.empty:
        raise ValueError("No apps match Task 2 filters.")

    # Top five categories by installs
    top_categories = (
        filtered.groupby("Category")["Installs"]
        .sum().nlargest(5).index
    )

    filtered = filtered[
        filtered["Category"].isin(top_categories)
    ].copy()

    filtered["Type"] = filtered["Type"].fillna("Unknown")

    # Rating bands
    filtered["Rating_Band"] = pd.cut(
        filtered["Rating"],
        bins=[4.0, 4.2, 4.5, 4.7, 5.0],
        labels=["4.0–4.2", "4.2–4.5", "4.5–4.7", "4.7–5.0"],
        include_lowest=True
    )

    filtered = filtered.dropna(subset=["Rating_Band"])

    # Required translations
    translations = {
        "BUSINESS": "வணிகம்",
        "TRAVEL_AND_LOCAL": "Voyage et local",
        "PRODUCTIVITY": "Productividad"
    }

    records = []

    def add_node(node_id, label, parent, group):

        installs = group["Installs"].sum()
        reviews = group["Reviews"].sum()

        rating = (
            (group["Rating"] * group["Reviews"]).sum() / reviews
            if reviews else 0
        )

        parent_installs = (
            next(r["value"] for r in records if r["id"] == parent)
            if parent else installs
        )

        contribution = (
            installs / parent_installs * 100
            if parent_installs else 0
        )

        records.append({
            "id": node_id,
            "label": label,
            "parent": parent,
            "value": installs,
            "rating": rating,
            "reviews": reviews,
            "contribution": contribution
        })

    # Root level (country unavailable in dataset)
    root = "global"

    add_node(
        root,
        "Global (country unavailable)",
        "",
        filtered
    )

    # Category → App Type → Rating Band
    for category, category_data in filtered.groupby("Category"):

        category_id = f"category_{category}"

        label = translations.get(
            category, category.replace("_", " ").title()
        )

        add_node(category_id, label, root, category_data)

        for app_type, type_data in category_data.groupby("Type"):

            type_id = f"{category_id}_{app_type}"

            add_node(
                type_id,
                app_type.title(),
                category_id,
                type_data
            )

            for band, band_data in type_data.groupby(
                "Rating_Band", observed=True
            ):

                band_id = f"{type_id}_{band}"

                add_node(
                    band_id,
                    str(band),
                    type_id,
                    band_data
                )

    chart = pd.DataFrame(records)

    # Highlight segments exceeding one million installs
    highlighted = chart["value"] > 1000000

    chart["display_label"] = chart.apply(
        lambda r: r["label"] + " ★"
        if r["value"] > 1000000 else r["label"],
        axis=1
    )

    # Gold borders for highlighted segments
    line_colors = [
        "#FFD700" if flag else "#555555"
        for flag in highlighted
    ]

    line_widths = [
        4 if flag else 1
        for flag in highlighted
    ]

    custom_data = chart[
        ["value", "rating", "reviews", "contribution"]
    ].round(2).values

    fig = go.Figure(go.Sunburst(
        ids=chart["id"],
        labels=chart["display_label"],
        parents=chart["parent"],
        values=chart["value"],
        branchvalues="total",
        customdata=custom_data,

        marker=dict(
            colors=chart["rating"],
            colorscale="RdYlGn",
            cmin=4,
            cmax=5,
            line=dict(
                color=line_colors,
                width=line_widths
            ),
            colorbar=dict(title="Weighted Rating")
        ),

        hovertemplate=(
            "<b>%{label}</b><br>"
            "Installs: %{customdata[0]:,.0f}<br>"
            "Weighted Rating: %{customdata[1]:.2f}<br>"
            "Reviews: %{customdata[2]:,.0f}<br>"
            "Parent Contribution: %{customdata[3]:.2f}%"
            "<extra></extra>"
        ),

        insidetextorientation="radial"
    ))

    fig.update_layout(
        title="Google Play Store – Hierarchical App Analysis",
        height=750,
        margin=dict(t=60, l=10, r=10, b=10)
    )

    return fig


if __name__ == "__main__":
    fig = create_sunburst()
    fig.show()
