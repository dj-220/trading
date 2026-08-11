"""
Mitigation cost comparison for days that remain "still_at_risk" after
the reallocation pass.

Three options are costed per FC-day:

  A. Add extra labor shift(s)
       cost = ceil(remaining_overflow / SHIFT_CAPACITY_BOOST) × cost_per_shift
       Assumption: one shift adds 500 units of throughput.

  B. Forced reallocation (outside ideal SLA)
       cost = remaining_overflow × EXTRA_REALLOC_COST_PER_UNIT
       This covers the distance-penalty/express logistics surcharge for
       pulling orders to a farther FC that is NOT within the normal SLA band.

  C. Accept SLA miss
       cost = remaining_overflow × AVG_ORDER_VALUE × REFUND_RATE
       Proxy: 10% refund/discount on order value for late deliveries.

The recommended action is whichever option costs least on that specific day.
"""

import math

import pandas as pd

from .data_generator import (
    AVG_ORDER_VALUE,
    EXTRA_REALLOC_COST_PER_UNIT,
    REFUND_RATE,
    SHIFT_CAPACITY_BOOST,
)


def compute_mitigation_costs(realloc_df: pd.DataFrame) -> pd.DataFrame:
    """
    Works only on rows where status == 'still_at_risk'.
    Returns a new DataFrame with per-option costs and the cheapest action.
    """
    risk = realloc_df.loc[realloc_df["status"] == "still_at_risk"].copy()
    if risk.empty:
        return risk

    risk["shifts_needed"] = (
        risk["remaining_overflow"] / SHIFT_CAPACITY_BOOST
    ).apply(math.ceil)

    risk["cost_option_a"] = (
        risk["shifts_needed"] * risk["cost_per_extra_labor_shift"]
    ).astype(int)

    risk["cost_option_b"] = (
        risk["remaining_overflow"] * EXTRA_REALLOC_COST_PER_UNIT
    ).astype(int)

    risk["cost_option_c"] = (
        risk["remaining_overflow"] * AVG_ORDER_VALUE * REFUND_RATE
    ).astype(int)

    cost_cols = ["cost_option_a", "cost_option_b", "cost_option_c"]
    labels = ["labor_shift", "forced_realloc", "accept_sla_miss"]
    label_map = dict(zip(cost_cols, labels))

    risk["recommended_action"] = risk[cost_cols].idxmin(axis=1).map(label_map)
    risk["recommended_cost"] = risk[cost_cols].min(axis=1).astype(int)

    return risk.reset_index(drop=True)


def compute_strategy_totals(cost_df: pd.DataFrame) -> dict:
    """
    Compares two aggregate strategies across all still-at-risk days:
      always_labor : always add enough labor shifts (cost_option_a)
      cheapest     : pick the cheapest option per day (recommended_cost)
    """
    if cost_df.empty:
        return {
            "total_cost_always_labor": 0,
            "total_cost_cheapest_per_day": 0,
            "savings_from_optimization": 0,
        }
    always = int(cost_df["cost_option_a"].sum())
    cheapest = int(cost_df["recommended_cost"].sum())
    return {
        "total_cost_always_labor": always,
        "total_cost_cheapest_per_day": cheapest,
        "savings_from_optimization": always - cheapest,
    }
