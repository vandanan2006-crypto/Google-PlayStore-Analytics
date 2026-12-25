
import pandas as pd

# Load original dataset
df = pd.read_csv("dataset/googleplaystore.csv")

# Remove duplicate app records
df = df.drop_duplicates(subset="App")

# Convert rating and reviews
df["Rating"] = pd.to_numeric(df["Rating"], errors="coerce")
df["Reviews"] = pd.to_numeric(df["Reviews"], errors="coerce")

# Convert installs into numbers
df["Installs"] = (
    df["Installs"].str.replace(",", "", regex=False)
    .str.replace("+", "", regex=False)
)
df["Installs"] = pd.to_numeric(df["Installs"], errors="coerce")

# Convert app size into MB
def convert_size(size):
    size = str(size)
    if size.endswith("M"):
        return float(size[:-1])
    elif size.endswith("k"):
        return float(size[:-1]) / 1024
    return None

df["Size_MB"] = df["Size"].apply(convert_size)

# Convert last updated into date format
df["Last Updated"] = pd.to_datetime(
    df["Last Updated"], errors="coerce"
)

# Save cleaned dataset
df.to_csv("dataset/cleaned_googleplaystore.csv", index=False)

print("Dataset cleaning completed!")
print("Cleaned dataset shape:", df.shape)
print("\nMissing values:")
print(df.isnull().sum())
