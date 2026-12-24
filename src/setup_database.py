import duckdb
import pandas as pd
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data/raw"
PROCESSED_DIR = BASE_DIR / "data/processed"
REPORTS_DIR = BASE_DIR / "reports"

DB_PATH = PROCESSED_DIR / "zippto.duckdb"

# 1. Connect to database
con = duckdb.connect(str(DB_PATH))

con.execute("SET TimeZone = 'Asia/Kolkata'")

print("Database connected successfully")

# 2. Define tables and CSV files
tables = {
    "orders": PROCESSED_DIR / "cleaned_orders.csv",
    "refunds": PROCESSED_DIR / "cleaned_refunds.csv",
    "customers": RAW_DIR / "customers.csv",
    "stores": RAW_DIR / "stores.csv",
    "riders": RAW_DIR / "riders.csv",
    "experiment_assignment":
        RAW_DIR / "experiment_assignment.csv",
    "rider_cost": RAW_DIR / "cost_rider_by_hour.csv"
}

# 3. Create tables
for table_name, file_path in tables.items():

    con.execute(
        f"""
        CREATE OR REPLACE TABLE {table_name} AS
        SELECT * FROM read_csv_auto(?)
        """,
        [str(file_path)]
    )

    count = con.execute(
    f"SELECT COUNT(*) FROM {table_name}"
    ).fetchall()[0][0]


    print(f"{table_name}: {count} rows")

# 4. Load cost configuration
with open(RAW_DIR / "cost_sheet.json") as file:
    costs = json.load(file)

cost_df = pd.DataFrame([costs])

con.fetchall()
con.register("cost_data", cost_df)
con.execute("""
    CREATE OR REPLACE TABLE cost_config AS
    SELECT * FROM cost_data
""")

# 5. Load cleaning statistics
with open(
    REPORTS_DIR / "final_cleaning_report.json"
) as file:
    cleaning_report = json.load(file)

report_df = pd.DataFrame([cleaning_report])

con.fetchall()
con.register("report_data", report_df)

con.execute("""
    CREATE OR REPLACE TABLE cleaning_stats AS
    SELECT * FROM report_data
""")

# 6. Create view for orders since launch
con.execute("""
    CREATE OR REPLACE VIEW launch_orders AS
    SELECT *
    FROM orders
    WHERE since_launch = TRUE
""")

# 7. Create night orders view
con.execute("""
    CREATE OR REPLACE VIEW night_orders AS
    SELECT *
    FROM launch_orders
    WHERE order_period = 'night'
""")

# 8. Create day orders view
con.execute("""
    CREATE OR REPLACE VIEW day_orders AS
    SELECT *
    FROM launch_orders
    WHERE order_period = 'day'
""")

# 9. Create linked refunds view
con.execute("""
    CREATE OR REPLACE VIEW linked_refunds AS
    SELECT
        r.order_id AS refund_id,
        r.original_order_id,
        o.customer_id,
        o.store_id,
        o.city,
        o.order_period,
        o.since_launch,
        -r.gmv AS refund_amount
    FROM refunds r
    JOIN orders o
        ON r.original_order_id = o.order_id
""")

# 10. Verify database
print("\n--- DATABASE TABLES AND VIEWS ---")

print(con.execute("SHOW TABLES").df())

print("\n--- VALIDATION ---")

print(con.execute("""
    SELECT
        COUNT(*) AS total_orders,
        COUNT(DISTINCT order_id) AS unique_orders
    FROM orders
""").df())

print("\n--- NIGHT AND DAY ORDERS ---")

print(con.execute("""
    SELECT
        order_period,
        COUNT(*) AS total_orders
    FROM launch_orders
    GROUP BY order_period
    ORDER BY order_period
""").df())

print("\n--- LINKED REFUNDS ---")

print(con.execute("""
    SELECT COUNT(*) AS matched_refunds
    FROM linked_refunds
""").df())

con.close()

print("\nDATABASE SETUP COMPLETED")