
import pandas as pd
import numpy as np

# Load cleaned dataset
df = pd.read_csv("dataset/cleaned_googleplaystore.csv")

# Clean required columns
df["Last Updated"] = pd.to_datetime(
    df["Last Updated"], errors="coerce"
)
for col in ["Rating", "Size_MB", "Installs", "Reviews"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df["App"] = df["App"].fillna("").astype(str)

# Task 1 filters
filtered = df[
    (df["Rating"] >= 4.0) &
    (df["Size_MB"] > 10) &
    (df["Installs"] >= 10000) &
    (df["Reviews"] > 1000) &
    (df["Last Updated"].dt.month == 1) &
    (~df["App"].str.contains(r"\d", na=False))
].dropna(
    subset=["Rating", "Size_MB", "Installs", "Reviews", "Last Updated"]
).copy()

if filtered.empty:
    raise ValueError("No apps satisfy all Task 1 filters.")

# Select top 10 categories by total installs
top_categories = (
    filtered.groupby("Category")["Installs"]
    .sum()
    .nlargest(10)
    .index
)

top_apps = filtered[
    filtered["Category"].isin(top_categories)
].copy()

# Calculate weighted rating using review counts
top_apps["Rating_Weighted"] = (
    top_apps["Rating"] * top_apps["Reviews"]
)

latest_date = top_apps["Last Updated"].max()

top_apps["Update_Recency_Days"] = (
    latest_date - top_apps["Last Updated"]
).dt.days

# Calculate category-level metrics
metrics = top_apps.groupby("Category").agg(
    Rating_Weighted_Sum=("Rating_Weighted", "sum"),
    Total_Reviews=("Reviews", "sum"),
    Total_Installs=("Installs", "sum"),
    Average_Size=("Size_MB", "mean"),
    Update_Recency=("Update_Recency_Days", "mean")
)

metrics["Weighted_Rating"] = (
    metrics["Rating_Weighted_Sum"] /
    metrics["Total_Reviews"]
)

metrics = metrics.drop(columns=["Rating_Weighted_Sum"])

# Engagement rate
metrics["Engagement_Rate"] = (
    metrics["Total_Reviews"] /
    metrics["Total_Installs"]
) * 100

# Keep six required metrics
columns = [
    "Weighted_Rating",
    "Total_Reviews",
    "Total_Installs",
    "Average_Size",
    "Engagement_Rate",
    "Update_Recency"
]

metrics = metrics[columns]

# Save raw metrics
metrics.to_csv("dataset/category_metrics.csv")

# Z-score normalization
std = metrics.std(ddof=0).replace(0, 1)
normalized = (metrics - metrics.mean()) / std

# Lower update recency means more recent updates.
# Reverse its normalized direction.
normalized["Update_Recency"] *= -1

# Explicit equal weights because the assignment
# does not specify individual metric weights.
weights = {
    "Weighted_Rating": 1/6,
    "Total_Reviews": 1/6,
    "Total_Installs": 1/6,
    "Average_Size": 1/6,
    "Engagement_Rate": 1/6,
    "Update_Recency": 1/6
}

normalized["Composite_Score"] = sum(
    normalized[col] * weight
    for col, weight in weights.items()
)

# Dynamic ranking
normalized["Rank"] = (
    normalized["Composite_Score"]
    .rank(ascending=False, method="min")
    .astype(int)
)

# Hierarchical clustering using Ward distance
data = normalized[columns].to_numpy()
clusters = [[i] for i in range(len(data))]

def ward_distance(a, b):
    x = data[a].mean(axis=0)
    y = data[b].mean(axis=0)

    return (
        len(a) * len(b) / (len(a) + len(b))
    ) * np.sum((x - y) ** 2)

while len(clusters) > 1:
    distances = [
        (ward_distance(a, b), i, j)
        for i, a in enumerate(clusters)
        for j, b in enumerate(clusters)
        if i < j
    ]

    _, i, j = min(distances)

    clusters[i] = clusters[i] + clusters[j]
    clusters.pop(j)

cluster_order = clusters[0]

# Arrange categories by clustering order
clustered = normalized.iloc[cluster_order]

# Identify top and bottom three
ranked = normalized.sort_values(
    "Composite_Score", ascending=False
)

top_three = ranked.head(3)
bottom_three = ranked.tail(3)

# Save all results
normalized.to_csv("dataset/normalized_metrics.csv")
clustered.to_csv("dataset/clustered_metrics.csv")
ranked.to_csv("dataset/category_ranking.csv")

# Display results
print("TASK 1 ANALYSIS COMPLETED SUCCESSFULLY!")

print("\nEligible apps:", len(filtered))
print("Selected categories:", len(metrics))

print("\nCategory metrics:")
print(metrics.round(2))

print("\nCategory ranking:")
print(ranked[["Composite_Score", "Rank"]].round(3))

print("\nTop 3 categories:")
print(top_three.index.tolist())

print("\nBottom 3 categories:")
print(bottom_three.index.tolist())

print("\nHierarchical clustering order:")
print(clustered.index.tolist())

print("\nNote: Update recency is used as a proxy,")
print("because actual update frequency history is unavailable.")
