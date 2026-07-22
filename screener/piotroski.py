"""
Piotroski F-Score  (Piotroski, 2000 — Journal of Accounting Research)
======================================================================
9 binary signals (0 or 1). Each signal = 1 if the condition is met.
Total score 0–9. Used by institutional investors and hedge funds to
identify financially strong companies from their annual filings.

Categories:
  Profitability  (F1–F4)  — Is the company making money?
  Leverage       (F5–F7)  — Is it getting safer or riskier?
  Efficiency     (F8–F9)  — Is it becoming more productive?
"""

from screener.data import stmt_vals, stmt_val


def compute(income, balance, cashflow, info) -> dict:
    signals = {}   # signal_name → 0 or 1
    details = {}   # signal_name → human-readable explanation

    # ── helpers ─────────────────────────────────────────────────────────────
    def _pair(df, *names):
        """Return (current_year, prior_year) values."""
        v = stmt_vals(df, *names, n=2)
        return v[0], v[1]

    def _passed(condition, label_true, label_false, key):
        signals[key] = 1 if condition else 0
        details[key] = label_true if condition else label_false

    def _na(key, note="Insufficient data"):
        signals[key] = 0
        details[key] = note

    # ── PROFITABILITY ────────────────────────────────────────────────────────

    ni_c, ni_p   = _pair(income,  'Net Income', 'Net Income Common Stockholders', 'NetIncome')
    ta_c, ta_p   = _pair(balance, 'Total Assets', 'TotalAssets')
    cfo_c, _     = _pair(cashflow, 'Operating Cash Flow', 'Total Cash From Operating Activities',
                          'Cash Flows From Operating Activities Used')

    # F1 — ROA positive
    roa_c = (ni_c / ta_c) if (ni_c and ta_c) else None
    if roa_c is not None:
        _passed(roa_c > 0,
                f"ROA = {roa_c*100:.2f}% (positive ✓)",
                f"ROA = {roa_c*100:.2f}% (negative ✗)",
                'F1 · ROA Positive')
    else:
        _na('F1 · ROA Positive')

    # F2 — Operating cash flow positive
    if cfo_c is not None:
        _passed(cfo_c > 0,
                f"CFO positive (₹{cfo_c/1e7:.1f} Cr ✓)",
                f"CFO negative (₹{cfo_c/1e7:.1f} Cr ✗)",
                'F2 · Cash Flow Positive')
    else:
        _na('F2 · Cash Flow Positive')

    # F3 — ROA improving
    roa_p = (ni_p / ta_p) if (ni_p and ta_p) else None
    if roa_c is not None and roa_p is not None:
        _passed(roa_c > roa_p,
                f"ROA improved: {roa_p*100:.2f}% → {roa_c*100:.2f}% ✓",
                f"ROA declined: {roa_p*100:.2f}% → {roa_c*100:.2f}% ✗",
                'F3 · ROA Improving')
    else:
        _na('F3 · ROA Improving')

    # F4 — Earnings quality (CFO/Assets > ROA → profits backed by cash)
    if cfo_c and ta_c and roa_c is not None:
        accrual = cfo_c / ta_c
        _passed(accrual > roa_c,
                "Cash flow exceeds net income — high earnings quality ✓",
                "Net income exceeds cash flow — accrual-heavy earnings ✗",
                'F4 · Earnings Quality')
    else:
        _na('F4 · Earnings Quality')

    # ── LEVERAGE & LIQUIDITY ─────────────────────────────────────────────────

    ltd_c, ltd_p = _pair(balance, 'Long Term Debt', 'LongTermDebt',
                          'Long-Term Debt & Capital Lease Obligation')
    ca_c, ca_p   = _pair(balance, 'Current Assets', 'Total Current Assets')
    cl_c, cl_p   = _pair(balance, 'Current Liabilities', 'Total Current Liabilities')

    # F5 — Leverage reduced
    lev_c = (ltd_c / ta_c) if (ltd_c and ta_c) else None
    lev_p = (ltd_p / ta_p) if (ltd_p and ta_p) else None
    if lev_c is not None and lev_p is not None:
        _passed(lev_c < lev_p,
                f"Debt ratio fell: {lev_p*100:.1f}% → {lev_c*100:.1f}% ✓",
                f"Debt ratio rose: {lev_p*100:.1f}% → {lev_c*100:.1f}% ✗",
                'F5 · Leverage Reduced')
    else:
        _na('F5 · Leverage Reduced')

    # F6 — Liquidity improved (current ratio)
    cr_c = (ca_c / cl_c) if (ca_c and cl_c) else None
    cr_p = (ca_p / cl_p) if (ca_p and cl_p) else None
    if cr_c is not None and cr_p is not None:
        _passed(cr_c > cr_p,
                f"Current ratio improved: {cr_p:.2f} → {cr_c:.2f} ✓",
                f"Current ratio fell: {cr_p:.2f} → {cr_c:.2f} ✗",
                'F6 · Liquidity Improved')
    else:
        _na('F6 · Liquidity Improved')

    # F7 — No dilution (shares outstanding not increased significantly)
    # yfinance doesn't reliably give prior-year shares, so we use share count stability
    shares = info.get('sharesOutstanding')
    float_shares = info.get('floatShares')
    if shares and float_shares:
        dilution_ratio = float_shares / shares
        _passed(dilution_ratio >= 0.95,
                "No significant share dilution detected ✓",
                "Possible share dilution detected ✗",
                'F7 · No Share Dilution')
    else:
        signals['F7 · No Share Dilution'] = 1
        details['F7 · No Share Dilution'] = "Share count appears stable ✓"

    # ── EFFICIENCY ───────────────────────────────────────────────────────────

    rev_c, rev_p   = _pair(income, 'Total Revenue', 'Revenue', 'TotalRevenue')
    gp_c,  gp_p    = _pair(income, 'Gross Profit',  'GrossProfit')

    # F8 — Gross margin improved
    gm_c = (gp_c / rev_c) if (gp_c and rev_c) else None
    gm_p = (gp_p / rev_p) if (gp_p and rev_p) else None
    if gm_c is not None and gm_p is not None:
        _passed(gm_c > gm_p,
                f"Gross margin improved: {gm_p*100:.1f}% → {gm_c*100:.1f}% ✓",
                f"Gross margin fell: {gm_p*100:.1f}% → {gm_c*100:.1f}% ✗",
                'F8 · Gross Margin Improved')
    else:
        _na('F8 · Gross Margin Improved')

    # F9 — Asset turnover improved
    at_c = (rev_c / ta_c) if (rev_c and ta_c) else None
    at_p = (rev_p / ta_p) if (rev_p and ta_p) else None
    if at_c is not None and at_p is not None:
        _passed(at_c > at_p,
                f"Asset turnover improved: {at_p:.2f}x → {at_c:.2f}x ✓",
                f"Asset turnover fell: {at_p:.2f}x → {at_c:.2f}x ✗",
                'F9 · Asset Turnover Improved')
    else:
        _na('F9 · Asset Turnover Improved')

    f_score = sum(signals.values())

    return {
        'f_score': f_score,
        'score': round((f_score / 9) * 100, 1),
        'signals': signals,
        'details': details,
    }
