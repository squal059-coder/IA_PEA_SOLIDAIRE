import streamlit as st
from streamlit_option_menu import option_menu

from ia_pea import ui
from ia_pea.views import analyse, assistant, dashboard, export_pdf, historique, portefeuille, recherche, simulateur

st.set_page_config(page_title="IA PEA Solidaire", page_icon="📈", layout="wide")
ui.inject_css()

PAGES = {
    "Dashboard": ("speedometer2", dashboard.render),
    "Recherche": ("search", recherche.render),
    "Analyse": ("graph-up", analyse.render),
    "Portefeuille": ("briefcase", portefeuille.render),
    "Assistant IA": ("robot", assistant.render),
    "Simulateur": ("calculator", simulateur.render),
    "Historique": ("clock-history", historique.render),
    "Rapports PDF": ("file-earmark-pdf", export_pdf.render),
}

with st.sidebar:
    selected = option_menu(
        menu_title="IA PEA Solidaire",
        options=list(PAGES),
        icons=[icon for icon, _ in PAGES.values()],
        menu_icon="bank",
        default_index=0,
        styles={
            "container": {"padding": "5!important", "background-color": "#0e1117"},
            "icon": {"color": "#ff9900", "font-size": "18px"},
            "nav-link": {"font-size": "16px", "text-align": "left", "margin": "2px", "--hover-color": "#262730"},
            "nav-link-selected": {"background-color": "#ff9900", "color": "black"},
        },
    )
    st.caption("Assistant d'information PEA — aucun ordre de bourse n'est passé par l'application.")

PAGES[selected][1]()
ui.disclaimer()
