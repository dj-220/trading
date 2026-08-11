"""
Capacity and risk engine.

Aggregates order demand per (FC, date) from each pin code's primary FC
assignment, then checks two ceilings:

  - max_daily_dispatch       : physical throughput limit (sorter, dock, fleet)
  - max_daily_labor_capacity : labor-driven ceiling, always <= dispatch cap

A day is flagged "at_risk" when EITHER ceiling is breached.  The binding
overflow (whichever is larger) is stored in `overflow_volume` and drives
the reallocation and cost-comparison stages.
"""

import pandas as pd


def build_fc_daily_demand(
    orders: pd.DataFrame,
    mapping: pd.DataFrame,
) -> pd.DataFrame:
    """
    Aggregate order volume per (fc_id, date) using primary FC assignments.

    Returns columns: fc_id, date, order_volume.
    """
    primary = mapping.loc[mapping["is_primary"], ["pin_code", "primary_fc"]].copy()
    enriched = orders.merge(primary, on="pin_code", how="left")
    daily = (
        enriched.groupby(["primary_fc", "date"], as_index=False)["order_volume"]
        .sum()
        .rename(columns={"primary_fc": "fc_id"})
    )
    return daily


def flag_risk_days(
    daily_demand: pd.DataFrame,
    fcs: pd.DataFrame,
) -> pd.DataFrame:
    """
    Join demand with FC capacity specs and compute risk flags.

    Added columns:
      overflow_dispatch  : units above dispatch cap (0 if none)
      overflow_labor     : units above labor cap (0 if none)
      dispatch_risk      : bool
      labor_risk         : bool
      at_risk            : bool (True if either ceiling breached)
      overflow_volume    : max(overflow_dispatch, overflow_labor)
      utilisation_pct    : order_volume / max_daily_labor_capacity * 100
    """
    cap_cols = [
        "fc_id", "fc_name",
        "max_daily_dispatch", "max_daily_labor_capacity",
        "cost_per_extra_labor_shift",
    ]
    df = daily_demand.merge(fcs[cap_cols], on="fc_id")

    df["overflow_dispatch"] = (df["order_volume"] - df["max_daily_dispatch"]).clip(lower=0)
    df["overflow_labor"] = (df["order_volume"] - df["max_daily_labor_capacity"]).clip(lower=0)
    df["dispatch_risk"] = df["overflow_dispatch"] > 0
    df["labor_risk"] = df["overflow_labor"] > 0
    df["at_risk"] = df["dispatch_risk"] | df["labor_risk"]
    df["overflow_volume"] = (
        df[["overflow_dispatch", "overflow_labor"]].max(axis=1).astype(int)
    )
    df["utilisation_pct"] = (
        df["order_volume"] / df["max_daily_labor_capacity"] * 100
    ).round(1)

    return df.sort_values(["date", "fc_id"]).reset_index(drop=True)
