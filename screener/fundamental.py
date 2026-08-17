from screener.data import safe_get


def _s_roe(v):
    if v is None: return 50
    v *= 100
    if v >= 20: return 100
    if v >= 15: return 82
    if v >= 10: return 62
    if v >= 5:  return 38
    if v >= 0:  return 18
    return 0


def _s_pb(v):
    if v is None: return 50
    if v < 0:    return 5
    if v < 1.0:  return 100
    if v < 2.0:  return 80
    if v < 3.5:  return 60
    if v < 6.0:  return 35
    return 15


def _s_ey(pe):
    if pe is None: return 50
    if pe <= 0:    return 5
    ey = (1 / pe) * 100
    if ey >= 8:  return 100
    if ey >= 5:  return 80
    if ey >= 3:  return 60
    if ey >= 2:  return 38
    if ey >= 0:  return 20
    return 5


def _s_de(v):
    if v is None: return 50
    if v > 10: v /= 100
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


def _fmt(v, pct=False, mult=1):
    if v is None: return 'N/A'
    v = float(v) * mult
    return f"{v:.1f}{'%' if pct else ''}"


def compute(info: dict) -> dict:
    pe     = safe_get(info, 'trailingPE', 'forwardPE')
    roe    = safe_get(info, 'returnOnEquity')
    pb     = safe_get(info, 'priceToBook')
    de     = safe_get(info, 'debtToEquity')
    margin = safe_get(info, 'profitMargins', 'operatingMargins')

    s_roe    = _s_roe(roe)
    s_pb     = _s_pb(pb)
    s_ey     = _s_ey(pe)
    s_de     = _s_de(de)
    s_margin = _s_margin(margin)

    score = s_roe*0.30 + s_pb*0.25 + s_ey*0.20 + s_de*0.15 + s_margin*0.10

    ey_str = f"{(1/pe*100):.1f}%" if (pe and pe > 0) else 'N/A'

    return {
        'score': round(score, 1),
        'metrics': {
            'ROE':            _fmt(roe,    pct=True, mult=100),
            'Price / Book':   _fmt(pb),
            'Earnings Yield': ey_str,
            'Debt / Equity':  _fmt(de),
            'Profit Margin':  _fmt(margin, pct=True, mult=100),
        },
        'sub_scores': {
            'ROE':            round(s_roe, 1),
            'Price/Book':     round(s_pb, 1),
            'Earnings Yield': round(s_ey, 1),
            'Debt/Equity':    round(s_de, 1),
            'Profit Margin':  round(s_margin, 1),
        },
        'raw': {'pe': pe, 'roe': roe, 'pb': pb, 'de': de, 'margin': margin},
    }
