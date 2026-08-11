"""
Multi-FC reallocation engine.

Algorithm (applied independently per risk FC-day):

  1. Identify pin codes whose primary FC is the overloaded one on that date.
  2. For each pin code, find alternate FCs that (a) are within SLA_CUTOFF_KM
     and (b) still have spare capacity (effective_cap - current demand).
  3. Greedily absorb overflow into alternates ordered by spare capacity
     (largest absorber first) until either the overflow is fully covered or
     no eligible capacity remains.
  4. Mark outcome:
       "ok"           → day was never at risk
       "resolved"     → overflow fully absorbed by alternates
       "still_at_risk"→ some or all overflow could not be placed

Spare capacity is tracked globally across the iteration so one alternate FC
being used by multiple risk FCs on the same date does not get double-counted.
"""

from __future__ import annotations

import pandas as pd


def run_reallocation(
    risk_df: pd.DataFrame,
    orders: pd.DataFrame,
    mapping: pd.DataFrame,
) -> pd.DataFrame:
    """
    Parameters
    ----------
    risk_df  : output of capacity_engine.flag_risk_days
    orders   : raw order rows (date, pin_code, order_volume)
    mapping  : FC–pin-code mapping with within_sla and is_primary flags

    Returns risk_df with additional columns:
      status             : "ok" | "resolved" | "still_at_risk"
      realloc_volume     : total volume moved away from this FC
      realloc_to         : "FC02(450),FC04(120)" style summary
      remaining_overflow : overflow still unresolved after reallocation
    """
    # Spare capacity ledger: (fc_id, date) → remaining spare units
    # Initialise from every row in risk_df (both risk and non-risk FCs)
    effective_cap = risk_df[["fc_id", "date", "order_volume",
                             "max_daily_dispatch",
                             "max_daily_labor_capacity"]].copy()
    effective_cap["eff_cap"] = effective_cap[
        ["max_daily_dispatch", "max_daily_labor_capacity"]
    ].min(axis=1)
    effective_cap["spare"] = (
        effective_cap["eff_cap"] - effective_cap["order_volume"]
    ).clip(lower=0).astype(int)

    spare_index: dict[tuple, int] = {
        (row.fc_id, row.date): row.spare
        for row in effective_cap.itertuples(index=False)
    }

    # Pre-join: orders → primary FC
    primary = mapping.loc[mapping["is_primary"], ["pin_code", "primary_fc"]]
    orders_pfc = orders.merge(primary, on="pin_code", how="left")

    # Alternate-FC lookup: pin_code → [fc_ids within SLA, excluding primary]
    sla_alts = (
        mapping.loc[mapping["within_sla"] & ~mapping["is_primary"],
                    ["pin_code", "fc_id"]]
        .rename(columns={"fc_id": "alt_fc"})
    )

    results = []
    for row in risk_df.itertuples(index=False):
        base = row._asdict()

        if not row.at_risk:
            base.update(
                status="ok",
                realloc_volume=0,
                realloc_to="",
                remaining_overflow=0,
            )
            results.append(base)
            continue

        overflow = int(row.overflow_volume)

        # Orders at this FC on this date with their alt-FC options
        fc_orders = orders_pfc.loc[
            (orders_pfc["date"] == row.date)
            & (orders_pfc["primary_fc"] == row.fc_id),
            ["pin_code", "order_volume"],
        ]
        relocatable = fc_orders.merge(sla_alts, on="pin_code", how="inner")

        if relocatable.empty:
            base.update(
                status="still_at_risk",
                realloc_volume=0,
                realloc_to="",
                remaining_overflow=overflow,
            )
            results.append(base)
            continue

        # Volume eligible to move to each alt FC (sum across its pin codes)
        eligible_by_alt = (
            relocatable.groupby("alt_fc")["order_volume"].sum().to_dict()
        )

        # Sort alts by current spare capacity descending (best absorber first)
        sorted_alts = sorted(
            eligible_by_alt.keys(),
            key=lambda a: spare_index.get((a, row.date), 0),
            reverse=True,
        )

        total_moved = 0
        absorbing: dict[str, int] = {}

        for alt in sorted_alts:
            if total_moved >= overflow:
                break
            spare = spare_index.get((alt, row.date), 0)
            if spare <= 0:
                continue
            eligible = int(eligible_by_alt[alt])
            can_move = min(eligible, overflow - total_moved, spare)
            if can_move <= 0:
                continue
            total_moved += can_move
            absorbing[alt] = absorbing.get(alt, 0) + can_move
            spare_index[(alt, row.date)] = spare - can_move

        remaining = overflow - total_moved
        status = "resolved" if remaining == 0 else "still_at_risk"

        base.update(
            status=status,
            realloc_volume=total_moved,
            realloc_to=",".join(f"{k}({v})" for k, v in absorbing.items()),
            remaining_overflow=remaining,
        )
        results.append(base)

    return pd.DataFrame(results).reset_index(drop=True)
