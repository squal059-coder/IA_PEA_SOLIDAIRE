import streamlit as st

from ia_pea import ai, data, performance, portfolio, report, session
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

    st.divider()
    _monthly(ctx, tx, valued, tot, fetched, label)


def _month_facts(tx):
    h, _ = performance.history(tx)
    if h.empty or len(h) < 2:
        return ""
    start = h[h.index >= h.index[-1] - __import__("pandas").Timedelta(days=30)].iloc[0]
    last = h.iloc[-1]
    return (f"Sur les 30 derniers jours (clôtures Yahoo Finance du {start.name:%d/%m/%Y} au {last.name:%d/%m/%Y}) : "
            f"performance hors versements {(last['indice'] / start['indice'] - 1) * 100:+.2f} %, "
            f"versements nets du mois {last['versements_nets'] - start['versements_nets']:.2f} EUR.")


def _monthly(ctx, tx, valued, tot, fetched, label):
    st.subheader("🗓️ Bilan mensuel IA")
    st.caption("Synthèse pédagogique générée par l'IA à partir de vos données réelles (compte pour 1 question IA).")
    provider = st.selectbox("Moteur d'IA", list(ai.PROVIDERS), index=1, key="monthly_provider")
    if not st.button("Générer le bilan du mois", key="monthly_btn"):
        return
    context = ai.portfolio_context(valued, tot, portfolio.diversification(valued), fetched or data._now()) + "\n" + _month_facts(tx)
    prompt = ("Rédige un bilan mensuel pédagogique (300 mots maximum) de ce portefeuille : évolution du mois, diversification, "
              "risques et points d'attention, avec une explication simple des indicateurs. Aucune recommandation d'achat ou de vente.")
    try:
        text = ai.ask(ctx, provider, [{"role": "system", "content": ai.SYSTEM_PROMPT + "\n\nCONTEXTE :\n" + context},
                                      {"role": "user", "content": prompt}], kind="bilan")
    except ai.AIError as e:
        st.error(str(e))
        return
    st.markdown(text)
    st.download_button("⬇️ Télécharger le bilan (PDF)", report.monthly_pdf(text, label, data._now()),
                       f"bilan_mensuel_{data._now():%Y%m}.pdf", "application/pdf", key="monthly_pdf_btn")
