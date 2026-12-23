import streamlit as st

CARDS = [
    ("📊", "Données réelles et datées", "Cours, historiques et dividendes avec leur source et leur date. Aucune donnée inventée."),
    ("🧭", "ETF éligibles au PEA", "Une liste indicative d'ETF PEA, la recherche d'actions et d'ETF, et une analyse technique et fondamentale."),
    ("💼", "Votre portefeuille, suivi précisément", "PRU, plus-values, dividendes, performance réelle hors versements, comparaison aux indices."),
    ("🤖", "Un assistant IA pédagogique", "Des explications en français sur votre portefeuille, sa diversification et ses risques."),
    ("🔔", "Alertes et rapports", "Alertes de cours, rapports PDF et bilan mensuel généré par l'IA."),
    ("🔒", "Confidentialité", "Connexion Google, données isolées par utilisateur, export et suppression à tout moment."),
]

HERO = """
<div style="padding:28px 0 8px 0">
  <div style="color:#ff9900;font-family:'IBM Plex Mono',monospace;letter-spacing:.12em;font-size:.8rem">ASSISTANT D'INFORMATION PEA</div>
  <h1 style="font-size:2.6rem;line-height:1.15;margin:.3rem 0 0 0">Comprenez votre PEA.<br/>Décidez en connaissance de cause.</h1>
  <p style="color:#a8b0c0;font-size:1.1rem;max-width:720px;margin-top:1rem">
  IA PEA Solidaire réunit des données de marché réelles, le suivi de votre portefeuille et un assistant IA
  en français, pour vous aider à analyser — sans jamais décider à votre place.</p>
</div>
"""


def render():
    st.markdown(HERO, unsafe_allow_html=True)
    for row in (CARDS[:3], CARDS[3:]):
        cols = st.columns(3)
        for col, (icon, title, text) in zip(cols, row):
            with col.container(border=True):
                st.markdown(f"### {icon} {title}")
                st.write(text)
    st.markdown("#### Comment commencer ?")
    st.markdown("1. Explorez le **Dashboard** et la **Recherche** (sans inscription).\n"
                "2. Testez le **Portefeuille de démonstration**.\n"
                "3. Connectez-vous avec Google pour sauvegarder votre propre portefeuille, puis consultez les **Abonnements**.")
    st.info("IA PEA Solidaire n'est pas un conseiller en investissement financier agréé. Aucun rendement n'est garanti.")
