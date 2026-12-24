import duckdb
import pandas as pd
import numpy as np
import json

from scipy import stats
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

DB_PATH = BASE_DIR / "data/processed/zippto.duckdb"
REPORTS_DIR = BASE_DIR / "reports"

con = duckdb.connect(str(DB_PATH), read_only=True)

report = {}

# 1. Customer-level experiment data

customer_data = con.execute("""
    WITH night_counts AS (
        SELECT
            customer_id,
            COUNT(*) AS night_order_count
        FROM night_orders
        GROUP BY customer_id
    )

    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(n.night_order_count, 0)
            AS night_order_count

    FROM experiment_assignment e

    LEFT JOIN night_counts n
        ON e.customer_id = n.customer_id
""").df()


# 2. Separate experiment groups

control = customer_data.loc[
    customer_data["experiment_group"] == "control",
    "night_order_count"
].to_numpy(dtype=float)

treatment = customer_data.loc[
    customer_data["experiment_group"] == "free_delivery",
    "night_order_count"
].to_numpy(dtype=float)

control_mean = np.mean(control)
treatment_mean = np.mean(treatment)

difference = treatment_mean - control_mean

lift = 100 * difference / control_mean


# 3. Welch's independent t-test

t_statistic, p_value = stats.ttest_ind(
    treatment,
    control,
    equal_var=False
)

report["control_orders_per_user"] = float(control_mean)

report["treatment_orders_per_user"] = float(treatment_mean)

report["experiment_lift_pct"] = float(lift)

report["t_statistic"] = float(t_statistic)

report["p_value"] = float(p_value)

report["statistically_significant"] = bool(
    p_value < 0.05
)


# 4. Welch 95% confidence interval

treatment_variance = (
    np.var(treatment, ddof=1) / len(treatment)
)

control_variance = (
    np.var(control, ddof=1) / len(control)
)

standard_error = np.sqrt(
    treatment_variance + control_variance
)

degrees_of_freedom = (
    (treatment_variance + control_variance) ** 2
    /
    (
        treatment_variance ** 2 / (len(treatment) - 1)
        +
        control_variance ** 2 / (len(control) - 1)
    )
)

critical_value = stats.t.ppf(
    0.975,
    degrees_of_freedom
)

ci_lower = difference - critical_value * standard_error

ci_upper = difference + critical_value * standard_error

report["difference_in_orders_per_user"] = float(
    difference
)

report["confidence_interval_lower"] = float(ci_lower)

report["confidence_interval_upper"] = float(ci_upper)


# 5. Estimated incremental orders

expected_treatment_orders = (
    control_mean * len(treatment)
)

incremental_orders = (
    np.sum(treatment) - expected_treatment_orders
)

report["estimated_incremental_orders"] = float(
    incremental_orders
)


# 6. Experiment financial performance

financials = con.execute("""
    WITH group_orders AS (

        SELECT
            e.experiment_group,

            COUNT(*) AS night_orders,

            SUM(o.delivery_fee) AS delivery_fee_revenue,

            SUM(
                c.gross_margin_on_goods *
                (o.gmv - o.discount)
                + o.delivery_fee
            ) AS net_revenue,

            SUM(
                c.gross_margin_on_goods *
                (o.gmv - o.discount)
                + o.delivery_fee
                - r.rider_cost_per_order
                - c.packaging_cost_per_order
            ) AS variable_contribution

        FROM night_orders o

        JOIN experiment_assignment e
            ON o.customer_id = e.customer_id

        JOIN rider_cost r
            ON o.hour = r.hour

        CROSS JOIN cost_config c

        GROUP BY e.experiment_group
    ),

    assigned_users AS (

        SELECT
            experiment_group,
            COUNT(*) AS total_users

        FROM experiment_assignment

        GROUP BY experiment_group
    )

    SELECT
        g.experiment_group,
        a.total_users,
        g.night_orders,

        ROUND(g.delivery_fee_revenue, 2)
            AS delivery_fee_revenue,

        ROUND(g.net_revenue, 2)
            AS net_revenue,

        ROUND(g.variable_contribution, 2)
            AS variable_contribution,

        ROUND(
            g.variable_contribution / a.total_users,
            4
        ) AS contribution_per_assigned_user

    FROM group_orders g

    JOIN assigned_users a
        ON g.experiment_group = a.experiment_group

    ORDER BY g.experiment_group
""").df()


# 7. Night break-even calculation

night_financials = con.execute("""
    SELECT
        COUNT(*) AS total_orders,

        SUM(
            c.gross_margin_on_goods *
            (o.gmv - o.discount)
            + o.delivery_fee
            - r.rider_cost_per_order
            - c.packaging_cost_per_order
        ) AS variable_contribution

    FROM night_orders o

    JOIN rider_cost r
        ON o.hour = r.hour

    CROSS JOIN cost_config c
""").df().iloc[0]

fixed_cost = con.execute("""
    SELECT
        COUNT(*) * 56 *
        c.night_store_cost_per_store_per_night_inr

    FROM stores s

    CROSS JOIN cost_config c

    WHERE s.night_enabled = TRUE

    GROUP BY
        c.night_store_cost_per_store_per_night_inr
""").fetchall()[0][0]

actual_orders = int(
    night_financials["total_orders"]
)

variable_margin = float(
    night_financials["variable_contribution"]
    / actual_orders
)

report["night_fixed_cost"] = float(fixed_cost)

report["night_variable_margin_per_order"] = variable_margin

report["actual_night_orders"] = actual_orders

if variable_margin > 0:

    break_even_orders = int(
        np.ceil(fixed_cost / variable_margin)
    )

    report["break_even_night_orders"] = break_even_orders

    report["additional_orders_required"] = max(
        0, break_even_orders - actual_orders
    )

    report["required_order_growth_pct"] = max(
        0,
        100 * (break_even_orders - actual_orders)
        / actual_orders
    )

else:

    report["break_even_night_orders"] = None

    report["additional_orders_required"] = None

    report["required_order_growth_pct"] = None


# 8. Save reports

with open(
    REPORTS_DIR / "advanced_analysis.json", "w"
) as file:

    json.dump(report, file, indent=4)

financials.to_csv(
    REPORTS_DIR / "experiment_financials.csv",
    index=False
)


# 9. Display results

print("\n" + "=" * 60)
print("ADVANCED STATISTICAL ANALYSIS")
print("=" * 60)

for key, value in report.items():

    if isinstance(value, float):
        print(f"{key}: {value:.6g}")
    else:
        print(f"{key}: {value}")


print("\n--- EXPERIMENT FINANCIAL PERFORMANCE ---")

print(financials.to_string(index=False))

con.close()

print("\nADVANCED ANALYSIS COMPLETED")