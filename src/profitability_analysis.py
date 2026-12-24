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


# Common profitability calculation

profitability_cte = """
WITH order_financials AS (

    SELECT
        o.order_id,
        o.city,
        o.order_period,

        c.gross_margin_on_goods *
        (o.gmv - o.discount)
        + o.delivery_fee AS net_revenue,

        r.rider_cost_per_order AS rider_cost,

        c.packaging_cost_per_order AS packaging_cost

    FROM launch_orders o

    JOIN rider_cost r
        ON o.hour = r.hour

    CROSS JOIN cost_config c
),

period_financials AS (

    SELECT
        city,
        order_period,

        COUNT(*) AS total_orders,

        SUM(net_revenue) AS total_revenue,

        SUM(rider_cost) AS total_rider_cost,

        SUM(packaging_cost) AS total_packaging_cost

    FROM order_financials

    GROUP BY city, order_period
),

night_store_costs AS (

    SELECT
        s.city,

        COUNT(*) * 56 *
        c.night_store_cost_per_store_per_night_inr
        AS total_store_cost

    FROM stores s

    CROSS JOIN cost_config c

    WHERE s.night_enabled = TRUE

    GROUP BY
        s.city,
        c.night_store_cost_per_store_per_night_inr
),

city_profitability AS (

    SELECT
        f.*,

        CASE
            WHEN f.order_period = 'night'
            THEN COALESCE(n.total_store_cost, 0)
            ELSE 0
        END AS store_cost

    FROM period_financials f

    LEFT JOIN night_store_costs n
        ON f.city = n.city
),

final_profitability AS (

    SELECT
        *,

        total_revenue
        - total_rider_cost
        - total_packaging_cost
        - store_cost AS contribution_margin

    FROM city_profitability
)
"""


# Q6: Contribution margin per order

run_question(
    6,
    "What is the contribution margin per night and day order?",

    profitability_cte + """

    SELECT
        order_period,

        SUM(total_orders) AS total_orders,

        ROUND(SUM(total_revenue), 2)
            AS total_revenue,

        ROUND(SUM(total_rider_cost), 2)
            AS rider_cost,

        ROUND(SUM(total_packaging_cost), 2)
            AS packaging_cost,

        ROUND(SUM(store_cost), 2)
            AS store_cost,

        ROUND(SUM(contribution_margin), 2)
            AS total_contribution_margin,

        ROUND(
            SUM(contribution_margin)
            / SUM(total_orders),
            2
        ) AS margin_per_order

    FROM final_profitability

    GROUP BY order_period

    ORDER BY order_period
    """
)


# Q7: Worst-performing night city

run_question(
    7,
    "Which city has the lowest contribution margin per night order?",

    profitability_cte + """

    SELECT
        city,

        total_orders AS night_orders,

        ROUND(total_revenue, 2)
            AS total_revenue,

        ROUND(store_cost, 2)
            AS store_cost,

        ROUND(contribution_margin, 2)
            AS total_contribution_margin,

        ROUND(
            contribution_margin / total_orders,
            2
        ) AS margin_per_night_order

    FROM final_profitability

    WHERE order_period = 'night'

    ORDER BY margin_per_night_order ASC
    """
)


# Q8: Night repeat rate

run_question(
    8,
    "What is the night customer repeat rate?",

    """
    WITH customer_night_orders AS (

        SELECT
            customer_id,

            COUNT(*) AS total_night_orders

        FROM night_orders

        GROUP BY customer_id
    )

    SELECT
        COUNT(*) AS unique_night_customers,

        COUNT(*) FILTER (
            WHERE total_night_orders >= 2
        ) AS repeat_customers,

        ROUND(
            100.0 *
            COUNT(*) FILTER (
                WHERE total_night_orders >= 2
            ) / COUNT(*),
            2
        ) AS night_repeat_rate_pct

    FROM customer_night_orders
    """
)


# Q9: Refund rate

run_question(
    9,
    "What is the refund rate for night and day orders?",

    """
    WITH period_gmv AS (

        SELECT
            order_period,

            SUM(gmv) AS total_gmv

        FROM launch_orders

        GROUP BY order_period
    ),

    period_refunds AS (

        SELECT
            order_period,

            SUM(refund_amount) AS total_refunds

        FROM linked_refunds

        WHERE since_launch = TRUE

        GROUP BY order_period
    )

    SELECT
        g.order_period,

        ROUND(g.total_gmv, 2)
            AS total_gmv,

        ROUND(
            COALESCE(r.total_refunds, 0),
            2
        ) AS refunded_gmv,

        ROUND(
            100.0 *
            COALESCE(r.total_refunds, 0)
            / g.total_gmv,
            2
        ) AS refund_rate_pct

    FROM period_gmv g

    LEFT JOIN period_refunds r
        ON g.order_period = r.order_period

    ORDER BY g.order_period
    """
)


# Validate fixed night store costs

print("\n--- NIGHT STORE COST VALIDATION ---")

print(con.execute("""
    SELECT
        city,
        COUNT(*) AS night_enabled_stores,
        COUNT(*) * 56 AS total_store_nights,
        COUNT(*) * 56 * 2300 AS total_fixed_cost
    FROM stores
    WHERE night_enabled = TRUE
    GROUP BY city
    ORDER BY city
""").df().to_string(index=False))


# Validate rider cost coverage

print("\n--- RIDER COST VALIDATION ---")

print(con.execute("""
    SELECT COUNT(*) AS missing_rider_cost_orders
    FROM launch_orders o
    LEFT JOIN rider_cost r
        ON o.hour = r.hour
    WHERE r.rider_cost_per_order IS NULL
""").df().to_string(index=False))


# Save answers without duplicating previous results

answer_file = REPORTS_DIR / "business_answers.csv"

previous_answers = pd.read_csv(answer_file)

previous_answers = previous_answers[
    ~previous_answers["question_number"].isin(
        [6, 7, 8, 9]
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

con.close()

print("\nPROFITABILITY ANALYSIS COMPLETED")