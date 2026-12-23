import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from ia_pea import analysis, data, ui
from ia_pea.pea import PEA_ETFS, pea_status


def _fmt(v, suffix=" %"):
    return "—" if v is None else f"{v:+.1f}{suffix}"


def _chart(df):
    close = df["Close"]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.72, 0.28], vertical_spacing=0.04)
    fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=close, name="Cours"), 1, 1)
    fig.add_trace(go.Scatter(x=df.index, y=analysis.sma(close, 50), name="MM50", line=dict(color="#00d4ff", width=1.4)), 1, 1)
    fig.add_trace(go.Scatter(x=df.index, y=analysis.sma(close, 200), name="MM200", line=dict(color="#ff9900", width=1.4)), 1, 1)
    fig.add_trace(go.Scatter(x=df.index, y=analysis.rsi(close), name="RSI 14", line=dict(color="#00e676", width=1.2)), 2, 1)
    fig.add_hline(y=70, line_dash="dot", line_color="#ff5252", row=2, col=1)
    fig.add_hline(y=30, line_dash="dot", line_color="#00e676", row=2, col=1)
    fig.update_layout(xaxis_rangeslider_visible=False)
    return ui.dark_layout(fig, 560)


def _metrics(s, currency):
    c = st.columns(4)
    c[0].metric(f"Dernier cours ({currency or '?'})", f"{s['dernier_cours']:.2f}")
    c[1].metric("Perf. 1 an", _fmt(s["perf"]["1 an"]))
    c[2].metric("Volatilité annuelle", "—" if s["volatilite"] is None else f"{s['volatilite']:.1f} %")
    c[3].metric("Baisse max. (période)", f"{s['drawdown_max']:.1f} %")
    c = st.columns(4)
    c[0].metric("Perf. 1 mois", _fmt(s["perf"]["1 mois"]))
    c[1].metric("Perf. 6 mois", _fmt(s["perf"]["6 mois"]))
    c[2].metric("RSI 14", "—" if s["rsi14"] is None else f"{s['rsi14']:.0f}")
    c[3].metric("Niveau de risque", s["niveau_risque"])


def _observations(s):
    pos, neg = analysis.observations(s)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**✅ Points favorables observés**")
        for p in pos or ["Aucun signal favorable notable."]:
            st.markdown(f"- {p}")
    with c2:
        st.markdown("**⚠️ Risques observés**")
        for n in neg:
            st.markdown(f"- {n}")
    st.caption("Constats techniques calculés sur l'historique réel. Ils ne constituent ni une prévision ni une recommandation.")


def _fundamentals(ticker):
    info = data.get_info(ticker)
    if info["error"] or not info["fields"]:
        st.info("Données fondamentales indisponibles pour cette valeur.")
        return
    rows = [{"Indicateur": k, "Valeur": str(v)} for k, v in info["fields"].items()]
    st.dataframe(rows, hide_index=True, width="stretch")
    ui.source_caption(info["fetched_at"])


def render():
    st.title("📉 Analyse technique et fondamentale")
    default = st.session_state.get("ticker", "CW8.PA")
    ticker = st.text_input("Symbole Yahoo Finance", value=default, key="analyse_ticker").strip().upper()
    if not ticker:
        return
    st.session_state["ticker"] = ticker
    res = data.get_history(ticker, "2y")
    if res["error"]:
        st.error(f"Données indisponibles pour {ticker} : {res['error']}")
        return
    df = res["df"]
    st.subheader(res["name"] or ticker)
    st.caption(f"Statut PEA : {pea_status(ticker, 'ETF' if ticker in PEA_ETFS else None, 'PAR' if ticker.endswith('.PA') else None)}")
    summary = analysis.technical_summary(df["Close"].iloc[-253:])
    _metrics(summary, res["currency"])
    ui.source_caption(res["fetched_at"], df.index[-1].strftime("%d/%m/%Y"))
    st.plotly_chart(_chart(df), width="stretch")
    st.subheader("Opportunités et risques")
    _observations(summary)
    st.subheader("Données fondamentales")
    _fundamentals(ticker)
