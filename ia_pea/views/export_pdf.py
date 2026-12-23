import streamlit as st

from ia_pea import data, portfolio, report, session
from ia_pea.views.portefeuille import mode_banner


def render():
    st.title("📄 Rapports PDF")
    ctx = session.current()
    if ctx.mode == "suspendu":
        st.error("Compte suspendu.")
        return
    mode_banner(ctx)
    tx = session.get_store(ctx).transactions()
    if tx.empty:
        st.info("Portefeuille vide : ajoutez des opérations dans la page Portefeuille.")
        return
    pos = portfolio.positions(tx)
    valued, fetched = portfolio.valuate(pos)
    tot = portfolio.totals(valued, pos)
    full = bool(ctx.plan["pdf_full"])
    label = {"compte": f"Formule {ctx.plan['label']}", "local": "Mode local", "demo": "Portefeuille de démonstration"}[ctx.mode]
    pdf = report.portfolio_pdf(valued, tot, tx, label, data._now(), fetched, full=full,
                               diversif=portfolio.diversification(valued) if not valued.empty else None)
    st.write("Le rapport contient la synthèse, les positions valorisées aux derniers cours (avec leur date), la diversification"
             + (", l'historique des transactions" if full else "") + " et l'avertissement réglementaire.")
    if not full:
        st.caption("Rapport simplifié avec la formule Gratuit. Le rapport complet est inclus dans la formule Premium.")
    st.download_button("⬇️ Télécharger le rapport PDF", pdf, f"rapport_pea_{data._now():%Y%m%d}.pdf",
                       "application/pdf", key="pdf_download_btn")
