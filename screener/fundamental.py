import numpy as np
from screener.data import safe_get


def _s_pe(v):
    if v is None: return 50
    if v < 0:     return 5
    if v <= 15:   return 100
    if v <= 25:   return 80
    if v <= 35:   return 60
    if v <= 50:   return 35
    return 15


def _s_roe(v):
    if v is None: return 50
    v *= 100
    if v >= 20: return 100
    if v >= 15: return 82
    if v >= 10: return 62
    if v >= 5:  return 38
    if v >= 0:  return 18
    return 0


def _s_growth(v):
    if v is None: return 50
    v *= 100
    if v >= 20: return 100
    if v >= 15: return 82
    if v >= 10: return 68
    if v >= 5:  return 50
    if v >= 0:  return 28
    return 8


def _s_de(v):
    if v is None: return 50
    if v > 10: v /= 100   # sometimes given as percentage
    if v < 0.25: return 100
    if v < 0.5:  return 82
    if v < 1.0:  return 62
    if v < 2.0:  return 35
    return 8


def _s_margin(v):
    if v is None: return 50
    v *= 100
    if v >= 20: return 100
    if v >= 15: return 82
    if v >= 10: return 62
    if v >= 5:  return 42
    if v >= 0:  return 22
    return 5


def _fmt(v, pct=False, mult=1, prefix=''):
    if v is None: return 'N/A'
    v = float(v) * mult
    return f"{prefix}{v:.1f}{'%' if pct else ''}"


def compute(info: dict) -> dict:
    pe     = safe_get(info, 'trailingPE', 'forwardPE')
    roe    = safe_get(info, 'returnOnEquity')
    growth = safe_get(info, 'revenueGrowth', 'earningsGrowth')
    de     = safe_get(info, 'debtToEquity')
    margin = safe_get(info, 'profitMargins', 'operatingMargins')

    s_pe     = _s_pe(pe)
    s_roe    = _s_roe(roe)
    s_growth = _s_growth(growth)
    s_de     = _s_de(de)
    s_margin = _s_margin(margin)

    score = s_pe*0.30 + s_roe*0.25 + s_growth*0.20 + s_de*0.15 + s_margin*0.10

    return {
        'score': round(score, 1),
        'metrics': {
            'P/E Ratio':        _fmt(pe),
            'ROE':              _fmt(roe,    pct=True, mult=100),
            'Revenue Growth':   _fmt(growth, pct=True, mult=100),
            'Debt / Equity':    _fmt(de),
            'Profit Margin':    _fmt(margin, pct=True, mult=100),
        },
        'sub_scores': {
            'P/E Ratio':      round(s_pe, 1),
            'ROE':            round(s_roe, 1),
            'Revenue Growth': round(s_growth, 1),
            'Debt/Equity':    round(s_de, 1),
            'Profit Margin':  round(s_margin, 1),
        },
        'raw': {'pe': pe, 'roe': roe, 'growth': growth, 'de': de, 'margin': margin},
    }
