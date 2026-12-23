import pandas as pd
import streamlit as st

from ia_pea import data, ui
from ia_pea.pea import DEFAULT_WATCHLIST, PEA_ETFS, PEA_NOTICE


def _quotes_table(tickers):
    rows, errors, fetched = [], [], None
    for t in tickers:
        q = data.get_quote(t)
        if q["error"]:
            errors.append(f"{t} : {q['error']}")
            continue
        fetched = q["fetched_at"]
        rows.append({
            "Symbole": t,
            "Nom": q["name"] or PEA_ETFS.get(t, {}).get("nom", t),
            "Dernier cours": round(q["price"], 2),
            "Variation (%)": None if q["change_pct"] is None else round(q["change_pct"], 2),
            "Devise": q["currency"],
            "Date de clôture": q["market_date"],
        })
    return pd.DataFrame(rows), errors, fetched


def render():
    st.title("📊 Dashboard investisseur")
    st.write("Suivi des ETF éligibles au PEA, avec des données de marché réelles et datées.")

    choix = st.multiselect(
        "ETF surveillés",
        list(PEA_ETFS),
        default=st.session_state.get("watchlist", DEFAULT_WATCHLIST),
        format_func=lambda t: f"{t} — {PEA_ETFS[t]['indice']}",
        key="watchlist",
    )
    if not choix:
        st.info("Sélectionnez au moins un ETF.")
        return

    with st.spinner("Récupération des cours…"):
        df, errors, fetched = _quotes_table(choix)
    if not df.empty:
        st.dataframe(df, hide_index=True, width="stretch")
        ui.source_caption(fetched)
    for e in errors:
        st.warning(f"Donnée indisponible — {e}")
    st.caption(PEA_NOTICE)

    st.subheader("📈 Graphique")
    c1, c2 = st.columns([3, 1])
    etf = c1.selectbox("ETF à afficher", choix, key="dash_etf")
    periode = c2.selectbox("Période", ["1mo", "6mo", "1y", "5y"], index=1, key="dash_period",
                           format_func={"1mo": "1 mois", "6mo": "6 mois", "1y": "1 an", "5y": "5 ans"}.get)
    res = data.get_history(etf, periode)
    if res["error"]:
        st.warning(f"Impossible de récupérer l'historique : {res['error']}")
        return
    st.plotly_chart(ui.line_chart(res["df"], res["name"]), width="stretch")
    ui.source_caption(res["fetched_at"], res["df"].index[-1].strftime("%d/%m/%Y"))
