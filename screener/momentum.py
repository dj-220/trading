import pandas as pd

SKIP = 21   # trading days in 1 month — skipped to avoid short-term reversal


def _ret(close, days):
    total = days + SKIP
    if len(close) < total + 1:
        return None
    p_end   = float(close.iloc[-SKIP])
    p_start = float(close.iloc[-total])
    return (p_end - p_start) / p_start if p_start > 0 else None


def _s_return(r):
    if r is None: return 50
    r *= 100
    if r >= 30:   return 100
    if r >= 20:   return 85
    if r >= 10:   return 70
    if r >= 0:    return 52
    if r >= -10:  return 32
    if r >= -20:  return 18
    return 5


def _s_52w(pos):
    if pos >= 80: return 100
    if pos >= 60: return 78
    if pos >= 40: return 55
    if pos >= 20: return 32
    return 12


def _pct(r):
    return f"{r*100:+.1f}%" if r is not None else 'N/A'


def compute(hist: pd.DataFrame) -> dict:
    close = hist['Close']
    cur   = float(close.iloc[-1])

    r6m = _ret(close, 126)   # T-147 to T-21
    r3m = _ret(close, 63)    # T-84  to T-21

    high52 = float(close.rolling(min(252, len(close))).max().iloc[-1])
    low52  = float(close.rolling(min(252, len(close))).min().iloc[-1])
    pos52  = ((cur - low52) / (high52 - low52) * 100) if high52 > low52 else 50.0

    s6m = _s_return(r6m)
    s3m = _s_return(r3m)
    s52 = _s_52w(pos52)

    score = s6m*0.50 + s3m*0.35 + s52*0.15

    return {
        'score': round(score, 1),
        'metrics': {
            '6M Return (skip 1M)': _pct(r6m),
            '3M Return (skip 1M)': _pct(r3m),
            '52W High':            f"₹{high52:,.2f}",
            '52W Low':             f"₹{low52:,.2f}",
            '52W Position':        f"{pos52:.1f}%",
        },
        'sub_scores': {
            '6M Return':    round(s6m, 1),
            '3M Return':    round(s3m, 1),
            '52W Position': round(s52, 1),
        },
        'raw': {'r6m': r6m, 'r3m': r3m, 'pos52': pos52},
    }
