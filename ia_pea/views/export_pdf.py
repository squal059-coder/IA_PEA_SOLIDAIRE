import streamlit as st

from ia_pea import data, portfolio, report, storage
from ia_pea.views.portefeuille import mode_banner


def render():
    st.title("📄 Rapports PDF")
    mode_banner()
    tx = storage.get_store().transactions()
    if tx.empty:
        st.info("Portefeuille vide : ajoutez des opérations dans la page Portefeuille.")
        return
    pos = portfolio.positions(tx)
    valued, fetched = portfolio.valuate(pos)
    tot = portfolio.totals(valued, pos)
    label = "Mode local" if storage.mode() == "local" else "Portefeuille de démonstration"
    pdf = report.portfolio_pdf(valued, tot, tx, label, data._now(), fetched)
    st.write("Le rapport contient la synthèse, les positions valorisées aux derniers cours (avec leur date), "
             "l'historique des transactions et l'avertissement réglementaire.")
    st.download_button("⬇️ Télécharger le rapport PDF", pdf, f"rapport_pea_{data._now():%Y%m%d}.pdf",
                       "application/pdf", key="pdf_download_btn")
