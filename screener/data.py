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


def stmt_val(df: pd.DataFrame, *names):
    """Get most recent annual value from a financial statement DataFrame."""
    if df is None or df.empty:
        return None
    for name in names:
        if name in df.index:
            row = df.loc[name].dropna()
            if not row.empty:
                return float(row.iloc[0])
    return None


def stmt_vals(df: pd.DataFrame, *names, n=2):
    """Get last n annual values (newest first)."""
    if df is None or df.empty:
        return [None] * n
    for name in names:
        if name in df.index:
            row = df.loc[name].dropna()
            vals = [float(v) for v in row.iloc[:n]]
            while len(vals) < n:
                vals.append(None)
            return vals
    return [None] * n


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

    income, balance, cashflow = pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    try:
        income = t.financials
    except Exception:
        pass
    try:
        balance = t.balance_sheet
    except Exception:
        pass
    try:
        cashflow = t.cashflow
    except Exception:
        pass

    return {
        'symbol': symbol,
        'hist': hist,
        'info': info,
        'income': income,
        'balance': balance,
        'cashflow': cashflow,
    }
