"""
FC Capacity & Risk Modeler — entry point.

Usage
-----
    pip install -r requirements.txt
    python main.py

Outputs (written to outputs/)
------------------------------
    summary_report.md
    chart_risk_days_by_fc.png
    chart_cost_comparison.png
    chart_demand_vs_capacity_bau_90_days.png
    chart_demand_vs_capacity_event_window_days_60-63.png
"""

import pandas as pd

from src.capacity_engine import build_fc_daily_demand, flag_risk_days
from src.cost_comparison import compute_mitigation_costs, compute_strategy_totals
from src.data_generator import EVENT_END_DAY, EVENT_START_DAY, build_all_datasets
from src.reallocation import run_reallocation
from src.reporting import (
    compute_summary_stats,
    plot_cost_comparison,
    plot_demand_vs_capacity,
    plot_risk_days_by_fc,
    write_markdown_report,
)


def run_scenario(label: str, orders: pd.DataFrame, fcs, mapping):
    print(f"\n  [{label}]")
    daily = build_fc_daily_demand(orders, mapping)
    risk = flag_risk_days(daily, fcs)
    realloc = run_reallocation(risk, orders, mapping)
    cost = compute_mitigation_costs(realloc)
    totals = compute_strategy_totals(cost)
    stats = compute_summary_stats(risk, realloc, cost, totals, label)

    print(f"    Risk days        : {stats['risk_days']} / {stats['total_fc_days']} "
          f"({stats['risk_pct']}%)")
    print(f"    Resolved (realloc): {stats['resolved_via_realloc']} "
          f"({stats['realloc_resolution_rate_pct']}% of risk days)")
    print(f"    Still at risk    : {stats['still_at_risk']}")

    return risk, realloc, cost, stats


def main():
    print("=" * 60)
    print("  FC Capacity & Risk Modeler")
    print("=" * 60)

    print("\nGenerating datasets …")
    fcs, pincodes, mapping, orders = build_all_datasets()
    print(f"  {len(fcs)} FCs  |  {len(pincodes)} pin codes  |  "
          f"{len(orders):,} order-day rows")

    # SLA-eligible alt FC count
    alt_count = mapping[mapping["within_sla"] & ~mapping["is_primary"]]
    print(f"  {len(alt_count)} (pin-code, alt-FC) pairs within SLA cutoff")

    # ── BAU scenario: full 90-day window ────────────────────────────────────
    print("\nRunning scenarios …")
    bau_risk, bau_realloc, bau_cost, bau_stats = run_scenario(
        "BAU (90 days)", orders, fcs, mapping
    )

    # ── Event scenario: 4-day BBD spike window only ──────────────────────────
    all_dates = orders["date"].drop_duplicates().sort_values().reset_index(drop=True)
    event_dates = all_dates.iloc[EVENT_START_DAY: EVENT_END_DAY + 1]
    event_orders = orders[orders["date"].isin(event_dates)]

    evt_risk, evt_realloc, evt_cost, evt_stats = run_scenario(
        "Event Window (Days 60-63)", event_orders, fcs, mapping
    )

    # ── Outputs ──────────────────────────────────────────────────────────────
    print("\nWriting outputs …")
    write_markdown_report(bau_stats, evt_stats, bau_cost, evt_cost)
    plot_risk_days_by_fc(bau_realloc, evt_realloc)
    plot_cost_comparison(bau_cost, evt_cost)
    plot_demand_vs_capacity(bau_risk, fcs, "BAU (90 days)")
    plot_demand_vs_capacity(evt_risk, fcs, "Event Window (Days 60-63)")

    # ── Headline numbers ─────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  HEADLINE NUMBERS")
    print("=" * 60)

    for s in [bau_stats, evt_stats]:
        print(f"\n  {s['scenario']}")
        print(f"    Risk days              : {s['risk_days']} / {s['total_fc_days']} "
              f"({s['risk_pct']}%)")
        print(f"    Resolved via realloc   : {s['resolved_via_realloc']} "
              f"({s['realloc_resolution_rate_pct']}% of risk days)")
        print(f"    Still at risk          : {s['still_at_risk']}")
        print(f"    Cost - always labor    : Rs{s['total_cost_always_labor']:,.0f}")
        print(f"    Cost - cheapest option : Rs{s['total_cost_cheapest']:,.0f}")
        print(f"    Savings                : Rs{s['savings']:,.0f}")

    print("\nDone. All outputs written to outputs/\n")


if __name__ == "__main__":
    main()
