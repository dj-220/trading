import pandas as pd


def _rsi(close: pd.Series, period=14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(span=period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(span=period, adjust=False).mean()
    rs = gain / loss
    return float((100 - 100 / (1 + rs)).iloc[-1])


def _ema(close: pd.Series, span: int) -> float:
    return float(close.ewm(span=span, adjust=False).mean().iloc[-1])


def _macd(close: pd.Series):
    macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    signal = macd.ewm(span=9, adjust=False).mean()
    return float(macd.iloc[-1]), float(signal.iloc[-1])


def _score_rsi(v):
    if 40 <= v <= 60:  return 100
    if 30 <= v < 40:   return 75
    if 60 < v <= 70:   return 60
    if 20 <= v < 30:   return 40
    if v > 70:         return 30
    return 10


def _score_trend(price, e50, e200):
    if price > e50 > e200:    return 100
    if price > e50:            return 65
    if e50 > e200:             return 40
    return 10


def _score_macd(macd, sig):
    if macd > 0 and macd > sig:  return 100
    if macd > 0:                  return 65
    if macd > sig:                return 40
    return 10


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
    rsi   = _rsi(close)
    e50   = _ema(close, 50)
    e200  = _ema(close, 200)
    macd, sig = _macd(close)

    s_rsi    = _score_rsi(rsi)
    s_trend  = _score_trend(price, e50, e200)
    s_macd   = _score_macd(macd, sig)
    s_vol    = _score_volume(hist)

    score = s_rsi*0.35 + s_trend*0.30 + s_macd*0.22 + s_vol*0.13

    return {
        'score': round(score, 1),
        'metrics': {
            'RSI (14d)': round(rsi, 1),
            'EMA 50': round(e50, 2),
            'EMA 200': round(e200, 2),
            'MACD': round(macd, 4),
            'MACD Signal': round(sig, 4),
            'Price': round(price, 2),
        },
        'sub_scores': {
            'RSI': round(s_rsi, 1),
            'EMA Trend': round(s_trend, 1),
            'MACD': round(s_macd, 1),
            'Volume': round(s_vol, 1),
        },
        'raw': {'rsi': rsi, 'ema50': e50, 'ema200': e200, 'macd': macd, 'signal': sig},
    }
