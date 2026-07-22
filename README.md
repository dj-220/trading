# 📊 NSE Stock Screener & Rater

A live multi-factor stock screening system for Indian NSE-listed stocks. Type any stock name and get an instant rating backed by Technical, Fundamental, Piotroski F-Score, and Momentum analysis. Exports to CSV for Power BI reporting.

---

## 🧠 Scoring Model

```
Final Score (0–100) = Technical (25%) + Fundamental (35%) + Piotroski (20%) + Momentum (20%)
```

### ⭐ Rating Scale
| Score | Rating |
|-------|--------|
| 75–100 | ⭐⭐⭐⭐⭐ Strong Buy |
| 60–75  | ⭐⭐⭐⭐ Buy |
| 45–60  | ⭐⭐⭐ Hold |
| 30–45  | ⭐⭐ Sell |
| 0–30   | ⭐ Strong Sell |

---

## 🔬 Piotroski F-Score (Unique Metric)

Developed by **Prof. Joseph Piotroski (Stanford GSB)**, published in the *Journal of Accounting Research (2000)*. A 9-point binary scoring system used by institutional investors and hedge funds.

| # | Signal | Category |
|---|--------|----------|
| F1 | ROA > 0 (profitable) | Profitability |
| F2 | Operating Cash Flow > 0 | Profitability |
| F3 | ROA improved year-on-year | Profitability |
| F4 | Cash flow > Net Income (earnings quality) | Profitability |
| F5 | Long-term debt ratio decreased | Leverage |
| F6 | Current ratio improved | Liquidity |
| F7 | No new shares issued (no dilution) | Leverage |
| F8 | Gross margin improved | Efficiency |
| F9 | Asset turnover improved | Efficiency |

> Piotroski, J.D. (2000). Value Investing: The Use of Historical Financial Statement Information to Separate Winners from Losers. *Journal of Accounting Research*, 38, 1–41.

---

## 🚀 Run

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

Then open `http://localhost:8501` and type any NSE stock: `RELIANCE`, `TCS`, `HDFCBANK`, `INFY`...

---

## 📊 Power BI Integration

Every stock you analyse is auto-saved to `exports/stock_ratings.csv`.

1. Open Power BI Desktop
2. **Get Data → Text/CSV** → select `exports/stock_ratings.csv`
3. Build your dashboard: ratings leaderboard, sector heatmap, F-Score breakdown
4. Set **Refresh** to auto-update as you analyse more stocks

---

## 🛠 Tech Stack

| Layer | Tool |
|-------|------|
| Language | Python 3.11+ |
| Data | yfinance (NSE via .NS suffix) — free, no API key |
| Dashboard | Streamlit + Plotly |
| Reporting | Power BI (via CSV export) |
| Unique Metric | Piotroski F-Score (Piotroski, 2000) |

---

## 💼 Interview Answer

> *"I built a live multi-factor equity screener for NSE-listed stocks. It scores companies across four dimensions — Technical, Fundamental, Momentum, and the Piotroski F-Score, an institutional-grade metric from a 2000 Stanford research paper used by hedge funds to identify financially strong companies. The dashboard is live, the scoring is quantitative, and results export directly to Power BI for reporting."*

---

MIT License
