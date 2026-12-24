import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

raw = pd.read_csv(
    BASE_DIR / "data/raw/orders.csv"
)

orders = pd.read_csv(
    BASE_DIR / "data/processed/cleaned_orders.csv"
)

refunds = pd.read_csv(
    BASE_DIR / "data/processed/cleaned_refunds.csv"
)

# 1. Investigate repeated order IDs
duplicates = orders[
    orders.duplicated("order_id", keep=False)
].sort_values("order_id")

print("\n--- DUPLICATE ORDER INVESTIGATION ---")

print("Total delivered rows:", len(orders))

print("Unique order IDs:", orders["order_id"].nunique())

print("Rows involved in duplicates:", len(duplicates))

print("\nDuplicate samples:")
print(duplicates.head(10).to_string(index=False))

# 2. Find columns with conflicting values
print("\n--- CONFLICTING COLUMNS ---")

for column in orders.columns:

    if column == "order_id":
        continue

    conflicts = (
        duplicates.groupby("order_id")[column]
        .nunique(dropna=False)
        .gt(1)
        .sum()
    )

    if conflicts > 0:
        print(f"{column}: {conflicts} conflicting IDs")

# 3. Validate UTC timestamps
print("\n--- TIMESTAMP VALIDATION ---")

raw["is_utc"] = raw["created_at"].str.strip().str.endswith("Z")

print(pd.crosstab(raw["source_system"], raw["is_utc"]))

# 4. Validate refund records
print("\n--- REFUND VALIDATION ---")

print("Total refund rows:", len(refunds))

print("Negative GMV refund rows:", (refunds["gmv"] < 0).sum())

print("Unique refunded orders:", refunds["order_id"].nunique())

print(
    "Refunds without matching delivered order:",
    (~refunds["order_id"].isin(orders["order_id"])).sum()
)

# 5. Validate city names
print("\n--- CITY VALIDATION ---")

print(orders["city"].value_counts())

# 6. Validate date range
print("\n--- DATE RANGE ---")

print("First date:", orders["order_date"].min())
print("Last date:", orders["order_date"].max())

# 7. Export duplicate records
duplicates.to_csv(
    BASE_DIR / "reports/duplicate_investigation.csv",
    index=False
)

print("\nDATA VALIDATION COMPLETED")