import pandas as pd
import streamlit as st


def render():
    st.title("🕓 Historique des profils")
    st.caption("Pour protéger vos données, l'historique reste dans votre session et n'est jamais partagé. "
               "Téléchargez-le pour le conserver, puis réimportez-le plus tard.")
    rows = st.session_state.setdefault("historique", [])
    fichier = st.file_uploader("Réimporter un historique (CSV)", type="csv", key="hist_upload")
    if fichier is not None and st.button("Importer", key="hist_import_btn"):
        rows.extend(pd.read_csv(fichier).to_dict("records"))
        st.success("Historique importé.")
    if not rows:
        st.info("Aucun profil enregistré. Utilisez le Simulateur pour en ajouter.")
        return
    df = pd.DataFrame(rows)
    st.dataframe(df, hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    c1.download_button("⬇️ Télécharger (CSV)", df.to_csv(index=False).encode("utf-8"), "historique.csv", "text/csv", key="hist_download_btn")
    if c2.button("Vider l'historique", key="hist_clear_btn"):
        rows.clear()
        st.rerun()
