from screener import technical, fundamental, momentum

WEIGHTS = {'fundamental': 0.40, 'momentum': 0.35, 'technical': 0.25}


def rating(score: float) -> tuple:
    if score >= 75: return "⭐⭐⭐⭐⭐ Strong Buy",  "#34d399"
    if score >= 60: return "⭐⭐⭐⭐ Buy",            "#86efac"
    if score >= 45: return "⭐⭐⭐ Hold",             "#fbbf24"
    if score >= 30: return "⭐⭐ Sell",               "#fb923c"
    return "⭐ Strong Sell",                          "#fb7185"


def run(data: dict) -> dict:
    f = fundamental.compute(data['info'])
    m = momentum.compute(data['hist'])
    t = technical.compute(data['hist'])

    score = (
        f['score'] * WEIGHTS['fundamental'] +
        m['score'] * WEIGHTS['momentum'] +
        t['score'] * WEIGHTS['technical']
    )
    score = round(score, 1)
    label, color = rating(score)

    info = data['info']
    return {
        'symbol':       data['symbol'],
        'company':      info.get('longName', data['symbol']),
        'sector':       info.get('sector', 'N/A'),
        'industry':     info.get('industry', 'N/A'),
        'market_cap':   info.get('marketCap'),
        'price':        float(data['hist']['Close'].iloc[-1]),
        'final_score':  score,
        'rating':       label,
        'rating_color': color,
        'fundamental':  f,
        'momentum':     m,
        'technical':    t,
        'hist':         data['hist'],
    }
