import duckdb
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

DB_PATH = BASE_DIR / "data/processed/zippto.duckdb"
REPORTS_DIR = BASE_DIR / "reports"

con = duckdb.connect(str(DB_PATH), read_only=True)

answers = []


def run_question(number, question, query):

    print("\n" + "=" * 60)
    print(f"Q{number}. {question}")
    print("=" * 60)

    result = con.execute(query).df()

    print(result.to_string(index=False))

    answers.append({
        "question_number": number,
        "question": question,
        "sql_query": query.strip(),
        "answer": result.to_string(index=False)
    })


# Q1: Total cleaned delivered orders

run_question(
    1,
    "How many delivered orders are there after cleaning?",
    """
    SELECT COUNT(*) AS delivered_orders
    FROM orders
    """
)


# Q2: Net GMV by city since launch

run_question(
    2,
    "What is the net GMV by city since launch?",
    """
    WITH city_gmv AS (
        SELECT
            city,
            SUM(gmv) AS gross_gmv
        FROM launch_orders
        GROUP BY city
    ),

    city_refunds AS (
        SELECT
            city,
            SUM(refund_amount) AS total_refunds
        FROM linked_refunds
        WHERE since_launch = TRUE
        GROUP BY city
    )

    SELECT
        RANK() OVER (
            ORDER BY
                g.gross_gmv -
                COALESCE(r.total_refunds, 0) DESC
        ) AS city_rank,

        g.city,

        ROUND(g.gross_gmv, 2) AS gross_gmv,

        ROUND(
            COALESCE(r.total_refunds, 0), 2
        ) AS refunds,

        ROUND(
            g.gross_gmv -
            COALESCE(r.total_refunds, 0), 2
        ) AS net_gmv

    FROM city_gmv g

    LEFT JOIN city_refunds r
        ON g.city = r.city

    ORDER BY city_rank
    """
)


# Q3: Night order share

run_question(
    3,
    "What percentage of orders are night orders?",
    """
    SELECT
        COUNT(*) AS total_orders,

        COUNT(*) FILTER (
            WHERE order_period = 'night'
        ) AS night_orders,

        ROUND(
            100.0 *
            COUNT(*) FILTER (
                WHERE order_period = 'night'
            ) / COUNT(*),
            2
        ) AS night_order_share_pct

    FROM launch_orders
    """
)


# Q4: Average order value

run_question(
    4,
    "What is the average order value of night and day orders?",
    """
    SELECT
        order_period,

        COUNT(*) AS total_orders,

        ROUND(AVG(gmv), 2) AS average_order_value

    FROM launch_orders

    GROUP BY order_period

    ORDER BY order_period
    """
)


# Q5: On-time delivery percentage

run_question(
    5,
    "What is the on-time delivery percentage?",
    """
    SELECT
        order_period,

        COUNT(*) AS total_orders,

        COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) AS on_time_orders,

        ROUND(
            100.0 *
            COUNT(*) FILTER (
                WHERE delivered_minutes <= promised_minutes
            ) / COUNT(*),
            2
        ) AS on_time_pct

    FROM launch_orders

    GROUP BY order_period

    ORDER BY order_period
    """
)


# Save answers with SQL queries

answer_df = pd.DataFrame(answers)

answer_df.to_csv(
    REPORTS_DIR / "business_answers.csv",
    index=False
)

con.close()

print("\nFIRST 5 BUSINESS QUESTIONS COMPLETED")
