import yfinance as yf
import pandas as pd
import numpy as np


def resolve_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not symbol.endswith(('.NS', '.BO')):
        symbol += '.NS'
    return symbol


def safe_get(info: dict, *keys, default=None):
    for key in keys:
        val = info.get(key)
        if val is not None:
            try:
                if not np.isnan(float(val)):
                    return val
            except (TypeError, ValueError):
                if val:
                    return val
    return default


def fetch(symbol: str) -> dict:
    symbol = resolve_symbol(symbol)
    t = yf.Ticker(symbol)

    hist = t.history(period='2y', interval='1d')
    if hist.empty:
        raise ValueError(f"No price data found for {symbol}. Check the symbol.")
    hist.index = pd.to_datetime(hist.index).tz_localize(None)
    hist = hist[['Open', 'High', 'Low', 'Close', 'Volume']].dropna()

    info = {}
    try:
        info = t.info or {}
    except Exception:
        pass

    return {
        'symbol': symbol,
        'hist':   hist,
        'info':   info,
    }
