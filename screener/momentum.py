import pandas as pd


def _ret(close, days):
    if len(close) < days:
        return None
    price_now  = float(close.iloc[-1])
    price_then = float(close.iloc[-days])
    return (price_now - price_then) / price_then if price_then > 0 else None


def _s_return(r):
    if r is None: return 50
    r *= 100
    if r >= 30:    return 100
    if r >= 20:    return 85
    if r >= 10:    return 70
    if r >= 0:     return 52
    if r >= -10:   return 32
    if r >= -20:   return 18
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

    r1m = _ret(close, 21)
    r3m = _ret(close, 63)
    r6m = _ret(close, 126)

    high52 = float(close.rolling(min(252, len(close))).max().iloc[-1])
    low52  = float(close.rolling(min(252, len(close))).min().iloc[-1])
    pos52  = ((cur - low52) / (high52 - low52) * 100) if high52 > low52 else 50.0

    s1m = _s_return(r1m)
    s3m = _s_return(r3m)
    s6m = _s_return(r6m)
    s52 = _s_52w(pos52)

    score = s6m*0.35 + s3m*0.30 + s52*0.20 + s1m*0.15

    return {
        'score': round(score, 1),
        'metrics': {
            '1-Month Return':  _pct(r1m),
            '3-Month Return':  _pct(r3m),
            '6-Month Return':  _pct(r6m),
            '52W High':        f"₹{high52:,.2f}",
            '52W Low':         f"₹{low52:,.2f}",
            '52W Position':    f"{pos52:.1f}%",
        },
        'sub_scores': {
            '1M Return': round(s1m, 1),
            '3M Return': round(s3m, 1),
            '6M Return': round(s6m, 1),
            '52W Position': round(s52, 1),
        },
        'raw': {'r1m': r1m, 'r3m': r3m, 'r6m': r6m, 'pos52': pos52},
    }
