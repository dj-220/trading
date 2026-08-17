import pandas as pd


def _ema(close: pd.Series, span: int) -> float:
    return float(close.ewm(span=span, adjust=False).mean().iloc[-1])


def _score_ema200(price, e50, e200):
    if price > e50 > e200: return 100   # golden cross, above both
    if price > e200:        return 70   # above 200 but below 50
    if e50 > e200:          return 35   # above 200 on 50, price lagging
    return 10                           # death cross, below both


def _score_ema50(price, e50):
    return 100 if price > e50 else 20


def _score_volume(hist):
    avg = float(hist['Volume'].iloc[-20:].mean())
    rec = float(hist['Volume'].iloc[-5:].mean())
    r = rec / avg if avg > 0 else 1
    if r >= 1.5: return 100
    if r >= 1.0: return 70
    if r >= 0.5: return 40
    return 15


def compute(hist: pd.DataFrame) -> dict:
    close = hist['Close']
    price = float(close.iloc[-1])
    e50   = _ema(close, 50)
    e200  = _ema(close, 200)

    s_ema200 = _score_ema200(price, e50, e200)
    s_ema50  = _score_ema50(price, e50)
    s_vol    = _score_volume(hist)

    score = s_ema200*0.55 + s_ema50*0.25 + s_vol*0.20

    avg_vol   = float(hist['Volume'].iloc[-20:].mean())
    rec_vol   = float(hist['Volume'].iloc[-5:].mean())
    vol_ratio = rec_vol / avg_vol if avg_vol > 0 else 1.0

    return {
        'score': round(score, 1),
        'metrics': {
            'EMA 50':       f"₹{e50:,.2f}",
            'EMA 200':      f"₹{e200:,.2f}",
            'Price':        f"₹{price:,.2f}",
            'Trend':        'Above EMA 200' if price > e200 else 'Below EMA 200',
            'Volume Ratio': f"{vol_ratio:.2f}x  (5d vs 20d avg)",
        },
        'sub_scores': {
            'EMA 200 Trend': round(s_ema200, 1),
            'EMA 50 Trend':  round(s_ema50, 1),
            'Volume':        round(s_vol, 1),
        },
        'raw': {'ema50': e50, 'ema200': e200, 'price': price, 'vol_ratio': vol_ratio},
    }
