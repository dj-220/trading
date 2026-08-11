# FC Capacity & Risk Modeler

A Python simulation of multi-fulfillment-center (FC) capacity planning, SLA-risk
flagging, demand reallocation, and mitigation-cost optimization — built as a
portfolio project targeting operations-planning roles.

> **All data is simulated.** No real Flipkart operational data was used.
> Every assumption is documented in the [Assumptions](#assumptions) section.

---

## What It Does

| Stage | What happens |
|---|---|
| **Data generation** | Simulates 44 pin codes, 4 FCs, and 90 days of daily order volumes with weekday seasonality, a quarterly ramp, and a 4-day Big Billion Days-style spike |
| **Capacity engine** | Flags FC-days where demand exceeds either the physical dispatch cap or the labor-driven throughput ceiling |
| **Reallocation** | On each risk day, tries to shift overflow orders to a neighboring FC with spare capacity that is within the SLA distance cutoff |
| **Cost comparison** | For unresolved risk days, prices three mitigation options (add labor shift / force realloc at penalty / accept SLA miss) and recommends the cheapest |
| **Reporting** | Produces a markdown summary report and three saved charts |

---

## Results (Simulated)

| Metric | BAU (90 days) | Event Window (4 days) |
|---|---|---|
| Risk days | 74 / 360 (20.6%) | 16 / 16 (100%) |
| Resolved via reallocation | 43 (58.1%) | 0 (0%) |
| Still at risk | 31 | 16 |
| Cost: always add labor | Rs 17,542,000 | Rs 16,894,000 |
| Cost: cheapest option per day | Rs 6,455,960 | Rs 6,385,435 |
| **Savings from optimization** | **Rs 11,086,040** | **Rs 10,508,565** |

Key insight: during BAU, constrained reallocation resolves 58% of risk days at
zero extra cost. During a sale event, all 16 FC-days breach capacity and
neighboring FCs are also saturated, so reallocation fails — mitigation must
come from pre-planned labor and logistics investments.

---

## Project Structure

```
fc_capacity_modeler/
├── main.py                    # Entry point — run this
├── requirements.txt
├── src/
│   ├── data_generator.py      # Simulated FC, pin-code, and order data
│   ├── capacity_engine.py     # Risk flagging (dispatch + labor caps)
│   ├── reallocation.py        # Multi-FC overflow reallocation logic
│   ├── cost_comparison.py     # Three-option mitigation cost model
│   └── reporting.py           # Charts and markdown report
└── outputs/                   # Auto-created: charts + summary_report.md
```

---

## How to Run

```bash
pip install -r requirements.txt
python main.py
```

Outputs are written to `outputs/`.

---

## Assumptions

### FC Setup

| FC | Dispatch Cap | Labor Cap | Cost / Extra Shift |
|---|---|---|---|
| BLR South Hub (FC01) | 5,000 orders/day | 4,500 | Rs 45,000 |
| BLR North Hub (FC02) | 6,000 orders/day | 5,400 | Rs 52,000 |
| BLR West Hub  (FC03) | 4,000 orders/day | 3,600 | Rs 40,000 |
| BLR East Hub  (FC04) | 3,500 orders/day | 3,150 | Rs 38,000 |

FC locations are illustrative coordinates in the Bengaluru metro.

### Pin Codes

44 pin codes: 8–12 clustered within ±0.10° (~11 km) of each FC centre, plus
4 border pin codes placed midway between adjacent FC pairs to guarantee
reallocation-eligible demand in every scenario.

Base daily volumes calibrated so typical-day totals are ~70% of each FC's
labor capacity, giving headroom that weekend peaks and the quarterly ramp
can breach.

### Demand Model

| Parameter | Value | Rationale |
|---|---|---|
| Weekend multiplier (Fri–Sun) | 1.15× | Consumer shopping pattern |
| Daily ramp | +0.1%/day (+9% over 90 days) | Organic GMV growth proxy |
| Event spike (days 60–63) | 3–5× (random per FC-day) | BBD-style sale |
| Day-level noise | ±15% (uniform) | Demand variability |
| Random seed | 42 | Reproducibility |

### SLA & Reallocation

| Parameter | Value | Rationale |
|---|---|---|
| SLA distance cutoff | 25 km | ~1 h transit at 25 km/h urban speed |
| Urban delivery speed | 25 km/h | Conservative last-mile assumption |
| Reallocation scope | Only if alt FC is within 25 km of the pin code | Hard SLA constraint |

### Cost Proxies

| Parameter | Value |
|---|---|
| Extra realloc cost per unit (Option B) | Rs 35 / order |
| Average order value | Rs 1,200 |
| SLA-miss refund rate (Option C) | 10% of order value = Rs 120/order |
| Labor shift capacity boost | 500 orders/shift |

---

## Charts

| File | Description |
|---|---|
| `chart_risk_days_by_fc.png` | Stacked bar — resolved vs. still-at-risk days per FC |
| `chart_cost_comparison.png` | Horizontal bar — always-labor vs. cheapest-option totals |
| `chart_demand_vs_capacity_*.png` | Line charts of daily demand against dispatch/labor caps |
