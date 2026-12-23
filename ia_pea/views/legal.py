from pathlib import Path

import streamlit as st

DOCS = Path(__file__).resolve().parents[2] / "docs" / "legal"
TABS = {"Mentions légales": "mentions_legales.md", "Confidentialité": "confidentialite.md",
        "CGU": "cgu.md", "CGV (projet)": "cgv.md"}


def render():
    st.title("⚖️ Informations légales")
    st.warning("Documents en projet, à faire valider par un professionnel du droit avant toute commercialisation.")
    for tab, name in zip(st.tabs(list(TABS)), TABS.values()):
        with tab:
            st.markdown((DOCS / name).read_text(encoding="utf-8"))
