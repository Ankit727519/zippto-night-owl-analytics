import pandas as pd
import json
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# 1. Load dataset
orders = pd.read_csv(RAW_DIR / "orders.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")

report = {}

report["raw_rows"] = len(orders)

print("Raw rows:", len(orders))

# 2. Identify UTC timestamps before cleaning
utc_mask = orders["created_at"].str.strip().str.endswith("Z")

report["raw_utc_rows"] = int(utc_mask.sum())

print("Raw UTC rows:", report["raw_utc_rows"])

# 3. Remove exact duplicate rows
duplicate_count = int(orders.duplicated().sum())

orders = orders.drop_duplicates().copy()

report["duplicates_removed"] = duplicate_count

print("Duplicates removed:", duplicate_count)

# 4. Remove test orders
test_count = int(orders["is_test"].sum())

orders = orders.loc[~orders["is_test"]].copy()

report["test_orders_removed"] = test_count

print("Test orders removed:", test_count)

# 5. Standardize city names using store master
city_mapping = stores.set_index("store_id")["city"]

orders["original_city"] = orders["city"]

orders["city"] = orders["store_id"].map(city_mapping)

if orders["city"].isna().any():
    raise ValueError("Unknown store IDs found")

report["city_names_corrected"] = int(
    (orders["original_city"] != orders["city"]).sum()
)

# 6. Convert timestamps to IST
utc_mask = orders["created_at"].str.strip().str.endswith("Z")

utc_times = pd.to_datetime(
    orders.loc[utc_mask, "created_at"],
    format="mixed",
    utc=True,
    errors="coerce"
).dt.tz_convert("Asia/Kolkata")

ist_times = pd.to_datetime(
    orders.loc[~utc_mask, "created_at"],
    format="mixed",
    errors="coerce"
).dt.tz_localize("Asia/Kolkata")

orders["created_at_ist"] = pd.concat(
    [utc_times, ist_times]
).reindex(orders.index)

if orders["created_at_ist"].isna().any():
    raise ValueError("Invalid timestamps found")

# 7. Extract date and hour
orders["order_date"] = orders["created_at_ist"].dt.date
orders["hour"] = orders["created_at_ist"].dt.hour

# 8. Classify night and day
orders["order_period"] = "day"

orders.loc[
    orders["hour"].between(0, 3),
    "order_period"
] = "night"

# 9. Identify orders since launch
launch_date = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)

orders["since_launch"] = (
    orders["created_at_ist"] >= launch_date
)

# 10. Separate delivered orders and refunds
delivered = orders.loc[
    orders["status"] == "DELIVERED"
].copy()

refunds = orders.loc[
    orders["status"] == "REFUNDED"
].copy()

# 11. Check order IDs
report["repeated_delivered_order_ids"] = int(
    delivered["order_id"].duplicated().sum()
)

report["delivered_missing_minutes"] = int(
    delivered["delivered_minutes"].isna().sum()
)

# 12. Calculate on-time delivery
delivered["is_on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
).astype("boolean")

delivered.loc[
    delivered["delivered_minutes"].isna(),
    "is_on_time"
] = pd.NA

# 13. Save cleaning statistics
report["cleaned_delivered_orders"] = len(delivered)
report["refund_rows"] = len(refunds)

report["other_status_rows"] = (
    len(orders) - len(delivered) - len(refunds)
)

report["night_orders_since_launch"] = int(
    (
        delivered["since_launch"]
        & (delivered["order_period"] == "night")
    ).sum()
)

# 14. Export processed datasets
delivered.to_csv(
    PROCESSED_DIR / "cleaned_orders.csv",
    index=False
)

refunds.to_csv(
    PROCESSED_DIR / "cleaned_refunds.csv",
    index=False
)

# 15. Export cleaning report
with open(REPORTS_DIR / "cleaning_report.json", "w") as file:
    json.dump(report, file, indent=4)

print("\n" + "=" * 50)
print("DATA CLEANING REPORT")
print("=" * 50)

for key, value in report.items():
    print(f"{key}: {value}")

print("\nDATA CLEANING COMPLETED")