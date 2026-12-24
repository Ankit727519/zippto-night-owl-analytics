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


# Q10: Duplicate records removed

run_question(
    10,
    "How many duplicate order rows were removed?",

    """
    SELECT
        exact_duplicates,
        normalized_duplicates,
        total_duplicates_removed

    FROM cleaning_stats
    """
)


# Q11: Raw UTC timestamps

run_question(
    11,
    "How many raw rows have UTC timestamps?",

    """
    SELECT
        raw_rows,

        raw_utc_rows,

        ROUND(
            100.0 * raw_utc_rows / raw_rows,
            2
        ) AS utc_rows_pct

    FROM cleaning_stats
    """
)


# Q12: Free delivery experiment

run_question(
    12,
    "What is the impact of free delivery on night orders?",

    """
    WITH customer_orders AS (

        SELECT
            customer_id,

            COUNT(*) AS night_order_count

        FROM night_orders

        GROUP BY customer_id
    ),

    assigned_customers AS (

        SELECT
            e.customer_id,

            e.experiment_group,

            COALESCE(
                n.night_order_count, 0
            ) AS night_order_count

        FROM experiment_assignment e

        LEFT JOIN customer_orders n
            ON e.customer_id = n.customer_id
    ),

    group_metrics AS (

        SELECT
            experiment_group,

            COUNT(*) AS assigned_users,

            SUM(night_order_count)
                AS total_night_orders,

            COUNT(*) FILTER (
                WHERE night_order_count > 0
            ) AS active_night_users,

            AVG(night_order_count)
                AS orders_per_user

        FROM assigned_customers

        GROUP BY experiment_group
    ),

    control_metrics AS (

        SELECT
            orders_per_user AS control_orders_per_user

        FROM group_metrics

        WHERE experiment_group = 'control'
    )

    SELECT
        g.experiment_group,

        g.assigned_users,

        g.total_night_orders,

        g.active_night_users,

        ROUND(g.orders_per_user, 4)
            AS night_orders_per_assigned_user,

        ROUND(
            100.0 * g.active_night_users
            / g.assigned_users,
            2
        ) AS active_user_pct,

        ROUND(
            100.0 *
            (
                g.orders_per_user
                - c.control_orders_per_user
            )
            / NULLIF(c.control_orders_per_user, 0),
            2
        ) AS lift_vs_control_pct

    FROM group_metrics g

    CROSS JOIN control_metrics c

    ORDER BY g.experiment_group
    """
)


# Experiment validation

print("\n--- EXPERIMENT GROUP VALIDATION ---")

print(con.execute("""
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        COUNT(DISTINCT customer_id) AS unique_users

    FROM experiment_assignment

    GROUP BY experiment_group
""").df().to_string(index=False))


print("\n--- UNASSIGNED NIGHT CUSTOMERS ---")

print(con.execute("""
    SELECT
        COUNT(DISTINCT n.customer_id)
            AS unassigned_customers

    FROM night_orders n

    LEFT JOIN experiment_assignment e
        ON n.customer_id = e.customer_id

    WHERE e.customer_id IS NULL
""").df().to_string(index=False))


print("\n--- DUPLICATE EXPERIMENT ASSIGNMENTS ---")

print(con.execute("""
    SELECT
        COUNT(*) - COUNT(DISTINCT customer_id)
            AS duplicate_assignments

    FROM experiment_assignment
""").df().to_string(index=False))


# Save answers

answer_file = REPORTS_DIR / "business_answers.csv"

previous_answers = pd.read_csv(answer_file)

previous_answers = previous_answers[
    ~previous_answers["question_number"].isin(
        [10, 11, 12]
    )
]

new_answers = pd.DataFrame(answers)

all_answers = pd.concat(
    [previous_answers, new_answers],
    ignore_index=True
)

all_answers = all_answers.sort_values(
    "question_number"
)

all_answers.to_csv(answer_file, index=False)

print("\n--- FINAL ANSWER TABLE VALIDATION ---")

print("Total questions:", len(all_answers))

print(
    "Unique questions:",
    all_answers["question_number"].nunique()
)

assert len(all_answers) == 12

assert all_answers["question_number"].nunique() == 12

con.close()

print("\nALL 12 BUSINESS QUESTIONS COMPLETED")