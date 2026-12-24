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

# 1. Raw order status distribution
print("\n--- RAW ORDER STATUS ---")
print(raw["status"].value_counts())

# 2. Unique IDs by status
print("\n--- UNIQUE IDS BY STATUS ---")
print(raw.groupby("status")["order_id"].nunique())

# 3. Sample refund records
print("\n--- REFUND SAMPLES ---")

columns = [
    "order_id",
    "customer_id",
    "city",
    "created_at",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "source_system"
]

print(refunds[columns].head(10).to_string(index=False))

# 4. Check all raw records matching refund IDs
refund_ids = refunds["order_id"].unique()

matched = raw[
    raw["order_id"].isin(refund_ids)
]

print("\n--- MATCHING REFUND ID STATUSES ---")
print(matched["status"].value_counts())

# 5. Check repeated refund IDs
duplicate_refunds = refunds[
    refunds.duplicated("order_id", keep=False)
].sort_values("order_id")

print("\n--- REPEATED REFUND IDS ---")
print("Extra rows:", refunds["order_id"].duplicated().sum())

print(duplicate_refunds.head(10).to_string(index=False))

# 6. Check conflicting refund values
print("\n--- REFUND CONFLICTS ---")

for column in refunds.columns:

    if column == "order_id":
        continue

    conflicts = (
        duplicate_refunds.groupby("order_id")[column]
        .nunique(dropna=False)
        .gt(1)
        .sum()
    )

    if conflicts > 0:
        print(f"{column}: {conflicts}")

# 7. Calculate total refund GMV
print("\n--- REFUND AMOUNT ---")
print("Total negative GMV:", refunds["gmv"].sum())

# 8. Check README
print("\n--- DATASET README ---")

print(
    (BASE_DIR / "data/raw/README.md").read_text()
)

print("\nADVANCED AUDIT COMPLETED")