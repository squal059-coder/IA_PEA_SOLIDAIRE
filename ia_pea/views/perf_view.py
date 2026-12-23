import plotly.graph_objects as go
import streamlit as st

from ia_pea import performance, ui


def _chart_value(h):
    fig = go.Figure([
        go.Scatter(x=h.index, y=h["versements_nets"], name="Versements nets", line=dict(color="#8892a6", dash="dot")),
        go.Scatter(x=h.index, y=h["valeur"], name="Valeur du portefeuille", line=dict(color="#ff9900", width=2)),
    ])
    fig.update_layout(title="Valeur vs versements")
    return ui.dark_layout(fig, 360)


def _chart_bench(h):
    fig = go.Figure(go.Scatter(x=h.index, y=h["indice"], name="Mon portefeuille (hors versements)", line=dict(color="#ff9900", width=2)))
    for (label, s), color in zip(performance.benchmarks(h.index[0]).items(), ["#00d4ff", "#00e676"]):
        fig.add_trace(go.Scatter(x=s.index, y=s, name=label, line=dict(color=color, width=1.4)))
    fig.update_layout(title="Performance comparée (base 100)")
    return ui.dark_layout(fig, 360)


def _periods(h):
    c1, c2 = st.columns(2)
    m = performance.periodic_returns(h["indice"], "ME")
    y = performance.periodic_returns(h["indice"], "YE")
    c1.markdown("**Performance mensuelle (%)**")
    c1.dataframe({"Mois": m.index.strftime("%m/%Y"), "Perf. (%)": m.values}, hide_index=True, width="stretch")
    c2.markdown("**Performance annuelle (%)**")
    c2.dataframe({"Année": y.index.strftime("%Y"), "Perf. (%)": y.values}, hide_index=True, width="stretch")


def render(tx, advanced):
    if tx.empty or (tx["type"] == "ACHAT").sum() == 0:
        st.info("Ajoutez des achats pour afficher les performances.")
        return
    with st.spinner("Calcul de l'historique…"):
        h, closes = performance.history(tx)
    if h.empty:
        st.warning("Historique de cours indisponible.")
        return
    last = h.iloc[-1]
    c = st.columns(4)
    c[0].metric("Versements nets", f"{last['versements_nets']:,.0f} €".replace(",", " "))
    c[1].metric("Valeur", f"{last['valeur']:,.0f} €".replace(",", " "))
    c[2].metric("Gain réel (dividendes inclus)", f"{last['gain']:,.0f} €".replace(",", " "))
    c[3].metric("Performance hors versements", f"{last['indice'] - 100:+.2f} %")
    day = h["indice"].pct_change().iloc[-1] * 100 if len(h) > 1 else 0
    st.caption(f"Dernière séance ({h.index[-1]:%d/%m/%Y}) : {day:+.2f} %. "
               "La performance « hors versements » (méthode TWR) neutralise l'effet de vos achats et ventes.")
    st.plotly_chart(_chart_value(h), width="stretch")
    if not advanced:
        st.info("Comparaison avec les indices et performances mensuelles/annuelles : formule Premium.")
        return
    st.plotly_chart(_chart_bench(h), width="stretch")
    _periods(h)
    st.caption("Source des cours : Yahoo Finance (clôtures quotidiennes). Les performances passées ne préjugent pas des performances futures.")
