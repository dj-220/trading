import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from datetime import datetime
from pathlib import Path

from screener.data import fetch
from screener.scorer import run as screen

# ── Config ───────────────────────────────────────────────────────────────────
st.set_page_config(page_title="NSE Stock Screener", page_icon="📊", layout="wide")

st.markdown("""
<style>
  [data-testid="stAppViewContainer"] { background: #0b0f1a; }
  [data-testid="stSidebar"]          { background: #0d1117; }
  .block-container { padding-top: 1.5rem; }
  h1  { color: #f0f6fc; }
  h2  { color: #cdd9e5; font-size: 1.05rem; }
  p, li, span { color: #8b949e; }
  .score-card {
    background: #161b22; border: 1px solid #30363d;
    border-radius: 12px; padding: 18px; text-align: center;
  }
  .score-label { font-size: 0.72rem; color: #8b949e; text-transform: uppercase; letter-spacing: .08em; }
  .score-value { font-size: 2rem;   font-weight: 800; margin: 4px 0; }
  .score-sub   { font-size: 0.78rem; color: #8b949e; }
  .metric-row  { display: flex; justify-content: space-between; padding: 7px 0;
                  border-bottom: 1px solid #21262d; font-size: 0.82rem; }
  .metric-row:last-child { border-bottom: none; }
  .metric-name  { color: #8b949e; }
  .metric-value { color: #e6edf3; font-weight: 600; }
  .f-row { display: flex; align-items: flex-start; gap: 10px;
            padding: 8px 0; border-bottom: 1px solid #21262d; font-size: 0.8rem; }
  .f-row:last-child { border-bottom: none; }
  .f-badge { flex-shrink: 0; width: 24px; height: 24px; border-radius: 50%;
              display: flex; align-items: center; justify-content: center;
              font-size: 0.68rem; font-weight: 800; }
  .f-pass { background: #0d4429; color: #3fb950; }
  .f-fail { background: #4c0519; color: #f85149; }
  .f-text { flex: 1; }
  .f-name { color: #e6edf3; font-weight: 600; }
  .f-detail { color: #8b949e; font-size: 0.73rem; margin-top: 1px; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 NSE Stock Screener")
    st.markdown("**Strategy:** Multi-Factor Rating")
    st.divider()
    st.markdown("**Scoring Weights**")
    st.markdown("🏦 Fundamental · **35%**")
    st.markdown("🔬 Piotroski F-Score · **20%**")
    st.markdown("📈 Technical · **25%**")
    st.markdown("🚀 Momentum · **20%**")
    st.divider()
    st.markdown("**Rating Scale**")
    st.markdown("🟢 75–100 · Strong Buy")
    st.markdown("🟩 60–75 · Buy")
    st.markdown("🟡 45–60 · Hold")
    st.markdown("🟠 30–45 · Sell")
    st.markdown("🔴 0–30  · Strong Sell")
    st.divider()
    st.caption("Data: Yahoo Finance (yfinance)")
    st.caption("Piotroski (2000) · JAR")

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 📊 NSE Stock Screener")
st.markdown("Type any NSE-listed stock below to get an instant multi-factor rating.")

col_inp, col_btn = st.columns([4, 1])
with col_inp:
    symbol = st.text_input(
        "Stock Symbol",
        placeholder="e.g.  RELIANCE   TCS   HDFCBANK   INFY   ICICIBANK",
        label_visibility="collapsed",
    )
with col_btn:
    go_btn = st.button("🔍 Analyse", type="primary", use_container_width=True)

st.caption("Just the ticker name — no .NS needed. Works for all Nifty 50 and beyond.")

# ── Analysis ──────────────────────────────────────────────────────────────────
if go_btn and symbol.strip():

    with st.spinner(f"Fetching live data for {symbol.upper()}..."):
        try:
            data   = fetch(symbol)
            result = screen(data)
        except Exception as e:
            st.error(f"Could not load **{symbol.upper()}**: {e}")
            st.stop()

    score  = result['final_score']
    color  = result['rating_color']
    rating = result['rating']
    t      = result['technical']
    f      = result['fundamental']
    p      = result['piotroski']
    m      = result['momentum']
    hist   = result['hist']

    # ── Company banner ────────────────────────────────────────────────────────
    mcap = result['market_cap']
    mcap_str = f"₹{mcap/1e7:,.0f} Cr" if mcap else "N/A"
    st.markdown(f"""
    <div style="background:#161b22;border:1px solid #30363d;border-radius:12px;
                padding:16px 20px;margin:12px 0;display:flex;justify-content:space-between;
                align-items:center;flex-wrap:wrap;gap:10px">
      <div>
        <div style="font-size:1.3rem;font-weight:800;color:#e6edf3">{result['company']}</div>
        <div style="color:#8b949e;font-size:0.82rem">{result['symbol']} · {result['sector']} · {result['industry']}</div>
      </div>
      <div style="text-align:right">
        <div style="font-size:1.5rem;font-weight:800;color:#e6edf3">₹{result['price']:,.2f}</div>
        <div style="color:#8b949e;font-size:0.78rem">Market Cap: {mcap_str}</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Score gauge + 4 pillar cards ─────────────────────────────────────────
    g_col, t_col, f_col, p_col, m_col = st.columns([2, 1, 1, 1, 1])

    with g_col:
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=score,
            number={'font': {'size': 48, 'color': color}, 'suffix': ''},
            gauge={
                'axis': {'range': [0, 100], 'tickcolor': '#8b949e',
                         'tickfont': {'color': '#8b949e', 'size': 10}},
                'bar': {'color': color, 'thickness': 0.25},
                'bgcolor': '#161b22',
                'bordercolor': '#30363d',
                'steps': [
                    {'range': [0,  30], 'color': '#3d0814'},
                    {'range': [30, 45], 'color': '#3d1e08'},
                    {'range': [45, 60], 'color': '#3d3008'},
                    {'range': [60, 75], 'color': '#0d3320'},
                    {'range': [75,100], 'color': '#082513'},
                ],
            }
        ))
        fig_gauge.update_layout(
            height=220, margin=dict(l=20, r=20, t=30, b=10),
            paper_bgcolor='rgba(0,0,0,0)', font_color='#e6edf3',
            annotations=[dict(text=rating, x=0.5, y=0.18, showarrow=False,
                              font=dict(size=13, color=color), xanchor='center')]
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    def pillar_card(col, label, icon, sc, color_override=None):
        c = color_override or ("#34d399" if sc >= 65 else "#fbbf24" if sc >= 45 else "#fb7185")
        col.markdown(f"""
        <div class="score-card">
          <div class="score-label">{icon} {label}</div>
          <div class="score-value" style="color:{c}">{sc}</div>
          <div class="score-sub">/ 100</div>
        </div>""", unsafe_allow_html=True)

    pillar_card(t_col,  "Technical",    "📈", t['score'])
    pillar_card(f_col,  "Fundamental",  "🏦", f['score'])

    # Piotroski card shows F-score out of 9
    fp = p['f_score']
    fc = "#34d399" if fp >= 7 else "#fbbf24" if fp >= 4 else "#fb7185"
    p_col.markdown(f"""
    <div class="score-card">
      <div class="score-label">🔬 Piotroski</div>
      <div class="score-value" style="color:{fc}">{fp}</div>
      <div class="score-sub">/ 9</div>
    </div>""", unsafe_allow_html=True)

    pillar_card(m_col,  "Momentum",     "🚀", m['score'])

    st.markdown("---")

    # ── Tabs ─────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs(["🔬 Piotroski F-Score", "📈 Technical", "🏦 Fundamental", "🚀 Momentum"])

    # ── TAB 1: Piotroski ─────────────────────────────────────────────────────
    with tab1:
        passed = sum(p['signals'].values())
        st.markdown(f"### Piotroski F-Score: **{passed} / 9**")
        st.caption("Source: Piotroski, J.D. (2000). *Value Investing: The Use of Historical Financial Statement Information to Separate Winners from Losers.* Journal of Accounting Research, 38, 1–41.")

        cats = {
            'Profitability': ['F1 · ROA Positive', 'F2 · Cash Flow Positive', 'F3 · ROA Improving', 'F4 · Earnings Quality'],
            'Leverage & Liquidity': ['F5 · Leverage Reduced', 'F6 · Liquidity Improved', 'F7 · No Share Dilution'],
            'Efficiency': ['F8 · Gross Margin Improved', 'F9 · Asset Turnover Improved'],
        }

        c1, c2, c3 = st.columns(3)
        for col, (cat_name, keys) in zip([c1, c2, c3], cats.items()):
            cat_passed = sum(p['signals'].get(k, 0) for k in keys)
            col.markdown(f"**{cat_name}** ({cat_passed}/{len(keys)})")
            rows_html = ""
            for k in keys:
                passed_flag = p['signals'].get(k, 0)
                badge_cls = "f-pass" if passed_flag else "f-fail"
                badge_txt = "✓" if passed_flag else "✗"
                detail    = p['details'].get(k, '')
                rows_html += f"""
                <div class="f-row">
                  <div class="f-badge {badge_cls}">{badge_txt}</div>
                  <div class="f-text">
                    <div class="f-name">{k}</div>
                    <div class="f-detail">{detail}</div>
                  </div>
                </div>"""
            col.markdown(rows_html, unsafe_allow_html=True)

    # ── TAB 2: Technical ─────────────────────────────────────────────────────
    with tab2:
        st.markdown(f"### Technical Score: **{t['score']} / 100**")

        # Sub-scores bar
        fig_t = go.Figure()
        names  = list(t['sub_scores'].keys())
        values = list(t['sub_scores'].values())
        colors = ["#34d399" if v >= 65 else "#fbbf24" if v >= 45 else "#fb7185" for v in values]
        fig_t.add_trace(go.Bar(x=names, y=values, marker_color=colors,
                                text=[f"{v}" for v in values], textposition='outside'))
        fig_t.update_layout(template='plotly_dark', height=220,
                             paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                             yaxis=dict(range=[0, 110], showgrid=False),
                             margin=dict(l=0, r=0, t=10, b=0), showlegend=False)
        st.plotly_chart(fig_t, use_container_width=True)

        # Metrics
        rows = "".join(f'<div class="metric-row"><span class="metric-name">{k}</span>'
                       f'<span class="metric-value">{v}</span></div>'
                       for k, v in t['metrics'].items())
        st.markdown(f'<div style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px">{rows}</div>',
                    unsafe_allow_html=True)

        # Price chart with EMA + RSI
        st.markdown("#### Price Chart (6 months)")
        plot = hist.tail(126).copy()
        close = plot['Close']
        plot['EMA50']  = close.ewm(span=50,  adjust=False).mean()
        plot['EMA200'] = close.ewm(span=200, adjust=False).mean()
        delta = close.diff()
        gain  = delta.clip(lower=0).ewm(span=14, adjust=False).mean()
        loss  = (-delta.clip(upper=0)).ewm(span=14, adjust=False).mean()
        plot['RSI'] = 100 - 100 / (1 + gain / loss)

        fig_price = make_subplots(rows=2, cols=1, shared_xaxes=True,
                                   row_heights=[0.65, 0.35], vertical_spacing=0.04)
        fig_price.add_trace(go.Candlestick(
            x=plot.index, open=plot['Open'], high=plot['High'],
            low=plot['Low'], close=plot['Close'],
            increasing_line_color='#3fb950', decreasing_line_color='#f85149',
            name='Price'), row=1, col=1)
        fig_price.add_trace(go.Scatter(x=plot.index, y=plot['EMA50'],
            line=dict(color='#58a6ff', width=1.5), name='EMA 50'), row=1, col=1)
        fig_price.add_trace(go.Scatter(x=plot.index, y=plot['EMA200'],
            line=dict(color='#f0883e', width=1.5), name='EMA 200'), row=1, col=1)
        fig_price.add_trace(go.Scatter(x=plot.index, y=plot['RSI'],
            line=dict(color='#bc8cff', width=1.5), name='RSI'), row=2, col=1)
        fig_price.add_hline(y=70, line=dict(color='#f85149', dash='dot', width=1), row=2, col=1)
        fig_price.add_hline(y=30, line=dict(color='#3fb950', dash='dot', width=1), row=2, col=1)
        fig_price.update_layout(
            template='plotly_dark', height=420, xaxis_rangeslider_visible=False,
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation='h', y=1.05))
        fig_price.update_yaxes(title_text='Price (₹)', row=1, col=1, gridcolor='#21262d')
        fig_price.update_yaxes(title_text='RSI', row=2, col=1, gridcolor='#21262d',
                                range=[0, 100])
        st.plotly_chart(fig_price, use_container_width=True)

    # ── TAB 3: Fundamental ────────────────────────────────────────────────────
    with tab3:
        st.markdown(f"### Fundamental Score: **{f['score']} / 100**")

        fig_f = go.Figure()
        fn = list(f['sub_scores'].keys())
        fv = list(f['sub_scores'].values())
        fc2 = ["#34d399" if v >= 65 else "#fbbf24" if v >= 45 else "#fb7185" for v in fv]
        fig_f.add_trace(go.Bar(x=fn, y=fv, marker_color=fc2,
                                text=[f"{v}" for v in fv], textposition='outside'))
        fig_f.update_layout(template='plotly_dark', height=220,
                             paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                             yaxis=dict(range=[0, 110], showgrid=False),
                             margin=dict(l=0, r=0, t=10, b=0), showlegend=False)
        st.plotly_chart(fig_f, use_container_width=True)

        rows = "".join(f'<div class="metric-row"><span class="metric-name">{k}</span>'
                       f'<span class="metric-value">{v}</span></div>'
                       for k, v in f['metrics'].items())
        st.markdown(f'<div style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px">{rows}</div>',
                    unsafe_allow_html=True)

    # ── TAB 4: Momentum ───────────────────────────────────────────────────────
    with tab4:
        st.markdown(f"### Momentum Score: **{m['score']} / 100**")

        fig_m = go.Figure()
        mn = list(m['sub_scores'].keys())
        mv = list(m['sub_scores'].values())
        mc = ["#34d399" if v >= 65 else "#fbbf24" if v >= 45 else "#fb7185" for v in mv]
        fig_m.add_trace(go.Bar(x=mn, y=mv, marker_color=mc,
                                text=[f"{v}" for v in mv], textposition='outside'))
        fig_m.update_layout(template='plotly_dark', height=220,
                             paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                             yaxis=dict(range=[0, 110], showgrid=False),
                             margin=dict(l=0, r=0, t=10, b=0), showlegend=False)
        st.plotly_chart(fig_m, use_container_width=True)

        rows = "".join(f'<div class="metric-row"><span class="metric-name">{k}</span>'
                       f'<span class="metric-value">{v}</span></div>'
                       for k, v in m['metrics'].items())
        st.markdown(f'<div style="background:#161b22;border:1px solid #30363d;border-radius:10px;padding:14px">{rows}</div>',
                    unsafe_allow_html=True)

    # ── CSV Export for Power BI ───────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 📤 Export for Power BI")

    export_row = {
        'Timestamp':         datetime.now().strftime('%Y-%m-%d %H:%M'),
        'Symbol':            result['symbol'],
        'Company':           result['company'],
        'Sector':            result['sector'],
        'Price':             result['price'],
        'Final Score':       result['final_score'],
        'Rating':            result['rating'].split(' ', 1)[-1],
        'Technical Score':   t['score'],
        'Fundamental Score': f['score'],
        'Piotroski Score':   p['f_score'],
        'Momentum Score':    m['score'],
        'RSI':               t['raw']['rsi'],
        'P/E Ratio':         f['raw']['pe'],
        'ROE %':             round(f['raw']['roe'] * 100, 2) if f['raw']['roe'] else None,
        'Revenue Growth %':  round(f['raw']['growth'] * 100, 2) if f['raw']['growth'] else None,
        'Debt/Equity':       f['raw']['de'],
        '6M Return %':       round(m['raw']['r6m'] * 100, 2) if m['raw']['r6m'] else None,
        '52W Position %':    round(m['raw']['pos52'], 1),
    }

    # Save to cumulative CSV
    export_path = Path(__file__).parent.parent / 'exports' / 'stock_ratings.csv'
    export_path.parent.mkdir(exist_ok=True)
    df_row = pd.DataFrame([export_row])
    write_header = not export_path.exists()
    df_row.to_csv(export_path, mode='a', header=write_header, index=False)

    # Download button
    csv_bytes = df_row.to_csv(index=False).encode()
    st.download_button(
        label="⬇️ Download this result as CSV",
        data=csv_bytes,
        file_name=f"{result['symbol']}_{datetime.now().strftime('%Y%m%d')}.csv",
        mime='text/csv',
    )
    st.caption(f"Result also auto-saved to `exports/stock_ratings.csv` — connect this file in Power BI for live reporting.")
