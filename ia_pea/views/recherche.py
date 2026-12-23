import pandas as pd
import streamlit as st

from ia_pea import data
from ia_pea.pea import PEA_ETFS, PEA_NOTICE, pea_status


def _search_tab():
    q = st.text_input("Nom, symbole ou ISIN", placeholder="ex. Air Liquide, MSCI World, FR0010756098", key="search_q")
    if not q:
        return
    with st.spinner("Recherche…"):
        res = data.search(q)
    if res["error"]:
        st.error(f"Recherche indisponible : {res['error']}")
        return
    if not res["results"]:
        st.info("Aucune action ni ETF trouvé.")
        return
    df = pd.DataFrame([
        {
            "Symbole": r["symbol"],
            "Nom": r["name"],
            "Type": "ETF" if r["type"] == "ETF" else "Action",
            "Place": r["exchange_name"],
            "PEA": pea_status(r["symbol"], r["type"], r["exchange"]),
        }
        for r in res["results"]
    ])
    st.dataframe(df, hide_index=True, width="stretch")
    st.caption("Source : Yahoo Finance (recherche). " + PEA_NOTICE)
    choix = st.selectbox("Valeur à analyser", df["Symbole"], key="search_pick")
    if st.button("Ouvrir dans Analyse et Assistant IA", key="search_select_btn"):
        st.session_state["ticker"] = choix
        st.success(f"{choix} sélectionné : ouvrez la page « Analyse » ou « Assistant IA ».")


def _pea_tab():
    df = pd.DataFrame([{"Symbole": t, **v} for t, v in PEA_ETFS.items()])
    df.columns = ["Symbole", "Nom", "ISIN", "Indice", "Zone"]
    zone = st.multiselect("Filtrer par zone", sorted(df["Zone"].unique()), key="pea_zone")
    if zone:
        df = df[df["Zone"].isin(zone)]
    st.dataframe(df, hide_index=True, width="stretch")
    st.caption(PEA_NOTICE)


def render():
    st.title("🔎 Recherche d'actions et d'ETF")
    t1, t2 = st.tabs(["Rechercher", "ETF éligibles au PEA"])
    with t1:
        _search_tab()
    with t2:
        _pea_tab()
