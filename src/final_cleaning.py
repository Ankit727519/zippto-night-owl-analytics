import pandas as pd
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data/raw"
PROCESSED_DIR = BASE_DIR / "data/processed"
REPORTS_DIR = BASE_DIR / "reports"

# 1. Load raw data
raw = pd.read_csv(RAW_DIR / "orders.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")

report = {}

report["raw_rows"] = len(raw)

# 2. Count raw UTC records
report["raw_utc_rows"] = int(
    raw["created_at"].str.endswith("Z").sum()
)

# 3. Remove exact duplicates
report["exact_duplicates"] = int(
    raw.duplicated().sum()
)

orders = raw.drop_duplicates().copy()

# 4. Standardize city names
city_mapping = stores.set_index("store_id")["city"]

orders["city"] = orders["store_id"].map(city_mapping)

assert orders["city"].notna().all(), "Unknown store ID"

# 5. Convert timestamps to IST
utc_mask = orders["created_at"].str.endswith("Z")

utc_times = pd.to_datetime(
    orders.loc[utc_mask, "created_at"],
    format="mixed",
    utc=True
).dt.tz_convert("Asia/Kolkata")

ist_times = pd.to_datetime(
    orders.loc[~utc_mask, "created_at"],
    format="mixed"
).dt.tz_localize("Asia/Kolkata")

orders["created_at_ist"] = pd.concat(
    [utc_times, ist_times]
).reindex(orders.index)

# 6. Verify normalized duplicate records
business_columns = [
    column for column in orders.columns
    if column not in [
        "created_at",
        "source_system"
    ]
]

# Prefer app records when both systems contain
# the same normalized business record
orders["source_priority"] = (
    orders["source_system"] != "app"
).astype(int)

orders = orders.sort_values("source_priority")

before = len(orders)

orders = orders.drop_duplicates(
    subset=business_columns,
    keep="first"
).copy()

report["normalized_duplicates"] = before - len(orders)

report["total_duplicates_removed"] = (
    report["exact_duplicates"]
    + report["normalized_duplicates"]
)

orders = orders.drop(columns=["source_priority"])

# 7. Remove test orders
report["test_orders_removed"] = int(
    orders["is_test"].sum()
)

orders = orders.loc[~orders["is_test"]].copy()

# 8. Check remaining duplicate IDs
remaining = orders.duplicated(
    subset=["order_id", "status"]
).sum()

assert remaining == 0, (
    f"Unresolved duplicate IDs: {remaining}"
)

# 9. Extract date and hour
orders["order_date"] = orders["created_at_ist"].dt.date

orders["hour"] = orders["created_at_ist"].dt.hour

# 10. Night and day classification
orders["order_period"] = "day"

orders.loc[
    orders["hour"].between(0, 3),
    "order_period"
] = "night"

# 11. Launch classification
launch_date = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)

orders["since_launch"] = (
    orders["created_at_ist"] >= launch_date
)

# 12. Separate delivered and refunded orders
delivered = orders.loc[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders.loc[
    orders["status"] == "REFUNDED"
].copy()

# 13. Recover original refund order IDs
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(
        r"-R$", "", regex=True
    )
)

# 14. Validate refund linkage
refunds["matched_order"] = (
    refunds["original_order_id"]
    .isin(delivered["order_id"])
)

report["matched_refunds"] = int(
    refunds["matched_order"].sum()
)

report["unmatched_refunds"] = int(
    (~refunds["matched_order"]).sum()
)

# 15. Calculate on-time delivery
delivered["is_on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
).astype("boolean")

delivered.loc[
    delivered["delivered_minutes"].isna(),
    "is_on_time"
] = pd.NA

# 16. Final validation
assert delivered["order_id"].is_unique

assert refunds["order_id"].is_unique

assert (refunds["gmv"] < 0).all()

assert delivered["created_at_ist"].notna().all()

# 17. Final statistics
report["cleaned_delivered_orders"] = len(delivered)

report["cleaned_refund_rows"] = len(refunds)

report["cancelled_orders"] = int(
    (orders["status"] == "CANCELLED").sum()
)

report["night_orders_since_launch"] = int(
    (
        delivered["since_launch"]
        & (delivered["order_period"] == "night")
    ).sum()
)

report["delivered_orders_since_launch"] = int(
    delivered["since_launch"].sum()
)

report["total_refund_amount"] = round(
    float(-refunds["gmv"].sum()), 2
)

# 18. Save final datasets
delivered.to_csv(
    PROCESSED_DIR / "cleaned_orders.csv",
    index=False
)

refunds.to_csv(
    PROCESSED_DIR / "cleaned_refunds.csv",
    index=False
)

# 19. Save final cleaning report
with open(
    REPORTS_DIR / "final_cleaning_report.json", "w"
) as file:
    json.dump(report, file, indent=4)

# 20. Display results
print("\n" + "=" * 55)
print("FINAL DATA CLEANING REPORT")
print("=" * 55)

for key, value in report.items():
    print(f"{key}: {value}")

print("\nFINAL DATA CLEANING COMPLETED")