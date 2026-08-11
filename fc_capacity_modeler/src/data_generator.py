"""
Simulated fulfillment-center and order data.

Assumptions (all documented in README):
- 4 FCs in the Bengaluru metro; coordinates are illustrative, not real addresses.
- AVG_URBAN_SPEED_KMH = 25: conservative last-mile urban delivery speed.
- SLA_CUTOFF_KM = 25: same-day (D0) delivery is achievable only if an FC is
  within 25 km of the pin code (~1 hour transit at urban speed).
- Pin-code base volumes are calibrated so BAU utilisation is ~82–86% of
  dispatch capacity and ~94–97% of the (tighter) labor capacity.
- Weekends (Fri–Sun) carry a 1.15x multiplier; a daily ramp of +0.3%/day
  models organic growth over the 90-day window.
- Event window = days 60–63 (inclusive), representing a 4-day Big Billion
  Days-style spike at 3–5x normal volumes (random per FC-day).
- Day-level noise = ±15% (uniform) around expected volume.
"""

import numpy as np
import pandas as pd

SEED = 42
_rng = np.random.default_rng(SEED)

# ── Simulation constants ─────────────────────────────────────────────────────
AVG_URBAN_SPEED_KMH: float = 25.0
SLA_CUTOFF_KM: float = 25.0
EVENT_START_DAY: int = 60        # 0-indexed day number
EVENT_END_DAY: int = 63
EVENT_MULT_RANGE: tuple = (3.0, 5.0)
EXTRA_REALLOC_COST_PER_UNIT: int = 35   # Rs penalty per order forced outside ideal SLA
AVG_ORDER_VALUE: int = 1_200            # Rs proxy for refund cost calculation
REFUND_RATE: float = 0.10               # 10% refund on SLA-missed orders
SHIFT_CAPACITY_BOOST: int = 500         # extra units one labor shift unlocks

START_DATE: str = "2024-01-01"
N_DAYS: int = 90

# ── FC master table ──────────────────────────────────────────────────────────
FCS = pd.DataFrame([
    {
        "fc_id": "FC01", "fc_name": "BLR South Hub",
        "lat": 12.900, "lon": 77.500,
        "max_daily_dispatch": 5_000,
        "max_daily_labor_capacity": 4_500,
        "cost_per_extra_labor_shift": 45_000,
    },
    {
        "fc_id": "FC02", "fc_name": "BLR North Hub",
        "lat": 13.080, "lon": 77.580,
        "max_daily_dispatch": 6_000,
        "max_daily_labor_capacity": 5_400,
        "cost_per_extra_labor_shift": 52_000,
    },
    {
        "fc_id": "FC03", "fc_name": "BLR West Hub",
        "lat": 12.970, "lon": 77.360,
        "max_daily_dispatch": 4_000,
        "max_daily_labor_capacity": 3_600,
        "cost_per_extra_labor_shift": 40_000,
    },
    {
        "fc_id": "FC04", "fc_name": "BLR East Hub",
        "lat": 12.970, "lon": 77.680,
        "max_daily_dispatch": 3_500,
        "max_daily_labor_capacity": 3_150,
        "cost_per_extra_labor_shift": 38_000,
    },
])


# ── Haversine distance ───────────────────────────────────────────────────────
def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6_371.0
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlam = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlam / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))


# ── Pin-code table ───────────────────────────────────────────────────────────
def _build_pincodes() -> pd.DataFrame:
    """
    44 pin codes: 8–12 clustered within ±0.10° of each FC centre, plus
    4 border pin codes placed midway between adjacent FC pairs to guarantee
    at least some reallocation-eligible demand in every scenario.

    Base daily volume is set so each FC's primary-zone total is ~82–86 % of
    its dispatch capacity in BAU (leaving headroom that weekends and the event
    can breach).
    """
    zone_specs = [
        # (fc_id, centre_lat, centre_lon, n_pins, vol_lo, vol_hi)
        # Volumes calibrated so typical-day totals reach ~70% of labor capacity,
        # leaving room for weekend lifts and late-quarter ramp to create risk days.
        # FC01 labor cap 4500 → target 3150/day → 8 pins @ avg 394
        ("FC01", 12.900, 77.500,  8, 340, 450),
        # FC02 labor cap 5400 → target 3780/day → 10 pins @ avg 378
        ("FC02", 13.080, 77.580, 10, 320, 438),
        # FC03 labor cap 3600 → target 2520/day → 10 pins @ avg 252
        ("FC03", 12.970, 77.360, 10, 212, 294),
        # FC04 labor cap 3150 → target 2205/day → 12 pins @ avg 184
        ("FC04", 12.970, 77.680, 12, 155, 215),
    ]

    entries = []
    pin_counter = 1
    for fc_id, clat, clon, n, vlo, vhi in zone_specs:
        for _ in range(n):
            lat = clat + _rng.uniform(-0.10, 0.10)
            lon = clon + _rng.uniform(-0.10, 0.10)
            vol = int(_rng.integers(vlo, vhi + 1))
            entries.append({
                "pin_code": f"5600{pin_counter:02d}",
                "primary_zone": fc_id,
                "lat": round(lat, 5),
                "lon": round(lon, 5),
                "base_daily_volume": vol,
            })
            pin_counter += 1

    # Border pin codes placed midway between adjacent FC pairs
    border_pairs = [
        ((12.900, 77.500), (13.080, 77.580), "FC01"),  # FC01 ↔ FC02
        ((12.900, 77.500), (12.970, 77.360), "FC01"),  # FC01 ↔ FC03
        ((13.080, 77.580), (12.970, 77.680), "FC02"),  # FC02 ↔ FC04
        ((12.970, 77.360), (12.970, 77.680), "FC03"),  # FC03 ↔ FC04
    ]
    for (lat1, lon1), (lat2, lon2), primary in border_pairs:
        lat = (lat1 + lat2) / 2 + _rng.uniform(-0.015, 0.015)
        lon = (lon1 + lon2) / 2 + _rng.uniform(-0.015, 0.015)
        vol = int(_rng.integers(300, 470))
        entries.append({
            "pin_code": f"5600{pin_counter:02d}",
            "primary_zone": primary,
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "base_daily_volume": vol,
        })
        pin_counter += 1

    return pd.DataFrame(entries)


# ── FC–pin-code mapping ──────────────────────────────────────────────────────
def build_fc_pincode_mapping(
    pincodes: pd.DataFrame, fcs: pd.DataFrame = FCS
) -> pd.DataFrame:
    """
    Long-format table: one row per (pin_code, fc_id) pair.
    Includes distance_km, transit_hours, within_sla, and is_primary flags.
    Primary FC = the nearest FC to each pin code.
    """
    rows = []
    for _, pc in pincodes.iterrows():
        for _, fc in fcs.iterrows():
            dist = _haversine_km(pc["lat"], pc["lon"], fc["lat"], fc["lon"])
            rows.append({
                "pin_code": pc["pin_code"],
                "fc_id": fc["fc_id"],
                "distance_km": round(dist, 2),
                "transit_hours": round(dist / AVG_URBAN_SPEED_KMH, 3),
                "within_sla": dist <= SLA_CUTOFF_KM,
            })

    mapping = pd.DataFrame(rows)
    nearest = (
        mapping.sort_values("distance_km")
        .groupby("pin_code")["fc_id"]
        .first()
        .rename("primary_fc")
    )
    mapping = mapping.merge(nearest, on="pin_code")
    mapping["is_primary"] = mapping["fc_id"] == mapping["primary_fc"]
    return mapping


# ── Order table ──────────────────────────────────────────────────────────────
def generate_orders(
    pincodes: pd.DataFrame,
    start_date: str = START_DATE,
    n_days: int = N_DAYS,
) -> pd.DataFrame:
    """
    Daily order volumes per pin code over `n_days`.

    Volume multipliers applied in sequence:
      1. Weekday multiplier: Fri/Sat/Sun → 1.15x (consumer shopping patterns)
      2. Linear ramp: +0.3%/day (organic growth over the quarter)
      3. Event spike: days 60–63 → 3–5x (BBD-style sale)
      4. Day-level noise: ±15% uniform
    """
    dates = pd.date_range(start_date, periods=n_days, freq="D")
    rows = []

    for day_idx, date in enumerate(dates):
        wday_mult = 1.15 if date.dayofweek >= 4 else 1.0
        ramp_mult = 1.0 + 0.001 * day_idx  # +0.1%/day = ~9% quarterly ramp
        event_mult = (
            _rng.uniform(*EVENT_MULT_RANGE)
            if EVENT_START_DAY <= day_idx <= EVENT_END_DAY
            else 1.0
        )
        for _, pc in pincodes.iterrows():
            noise = _rng.uniform(0.85, 1.15)
            vol = max(
                1,
                int(pc["base_daily_volume"] * wday_mult * ramp_mult * event_mult * noise),
            )
            rows.append({"date": date, "pin_code": pc["pin_code"], "order_volume": vol})

    return pd.DataFrame(rows)


# ── Public entry point ───────────────────────────────────────────────────────
def build_all_datasets() -> tuple:
    """Returns (fcs, pincodes, mapping, orders). Call once; share downstream."""
    pincodes = _build_pincodes()
    mapping = build_fc_pincode_mapping(pincodes)
    orders = generate_orders(pincodes)
    return FCS.copy(), pincodes, mapping, orders
