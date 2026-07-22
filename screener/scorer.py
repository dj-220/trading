from screener import technical, fundamental, piotroski, momentum

WEIGHTS = {'technical': 0.25, 'fundamental': 0.35, 'piotroski': 0.20, 'momentum': 0.20}


def rating(score: float) -> tuple:
    if score >= 75: return "⭐⭐⭐⭐⭐ Strong Buy",  "#34d399"
    if score >= 60: return "⭐⭐⭐⭐ Buy",            "#86efac"
    if score >= 45: return "⭐⭐⭐ Hold",             "#fbbf24"
    if score >= 30: return "⭐⭐ Sell",               "#fb923c"
    return "⭐ Strong Sell",                          "#fb7185"


def run(data: dict) -> dict:
    t = technical.compute(data['hist'])
    f = fundamental.compute(data['info'])
    p = piotroski.compute(data['income'], data['balance'], data['cashflow'], data['info'])
    m = momentum.compute(data['hist'])

    score = (
        t['score'] * WEIGHTS['technical'] +
        f['score'] * WEIGHTS['fundamental'] +
        p['score'] * WEIGHTS['piotroski'] +
        m['score'] * WEIGHTS['momentum']
    )
    score = round(score, 1)
    label, color = rating(score)

    info = data['info']
    return {
        'symbol':        data['symbol'],
        'company':       info.get('longName', data['symbol']),
        'sector':        info.get('sector', 'N/A'),
        'industry':      info.get('industry', 'N/A'),
        'market_cap':    info.get('marketCap'),
        'price':         float(data['hist']['Close'].iloc[-1]),
        'final_score':   score,
        'rating':        label,
        'rating_color':  color,
        'technical':     t,
        'fundamental':   f,
        'piotroski':     p,
        'momentum':      m,
        'hist':          data['hist'],
    }
