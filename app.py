import streamlit as st
from streamlit_option_menu import option_menu

from ia_pea import auth, session, ui
from ia_pea.views import (abonnements, accueil, actualites, admin, aide, analyse, assistant, compte, dashboard, export_pdf,
                          historique, legal, portefeuille, recherche, simulateur)

st.set_page_config(page_title="IA PEA Solidaire", page_icon="📈", layout="wide")
ui.inject_css()

PAGES = {
    "Accueil": ("house", accueil.render),
    "Dashboard": ("speedometer2", dashboard.render),
    "Recherche": ("search", recherche.render),
    "Analyse": ("graph-up", analyse.render),
    "Portefeuille": ("briefcase", portefeuille.render),
    "Assistant IA": ("robot", assistant.render),
    "Actualités": ("newspaper", actualites.render),
    "Simulateur": ("calculator", simulateur.render),
    "Historique": ("clock-history", historique.render),
    "Rapports PDF": ("file-earmark-pdf", export_pdf.render),
    "Abonnements": ("credit-card", abonnements.render),
    "Mon compte": ("person-circle", compte.render),
    "Aide et contact": ("question-circle", aide.render),
    "Informations légales": ("file-text", legal.render),
}

ctx = session.current()
pages = dict(PAGES)
if ctx.is_admin:
    pages["Administration"] = ("shield-lock", admin.render)

with st.sidebar:
    selected = option_menu(
        menu_title="IA PEA Solidaire",
        options=list(pages),
        icons=[icon for icon, _ in pages.values()],
        menu_icon="bank",
        default_index=0,
        styles={
            "container": {"padding": "5!important", "background-color": "#0e1117"},
            "icon": {"color": "#ff9900", "font-size": "18px"},
            "nav-link": {"font-size": "15px", "text-align": "left", "margin": "2px", "--hover-color": "#262730"},
            "nav-link-selected": {"background-color": "#ff9900", "color": "black"},
        },
    )
    if auth.auth_configured():
        if ctx.mode in ("compte", "suspendu"):
            st.caption(f"Connecté : {ctx.user['email']}")
            auth.logout_button()
        else:
            auth.login_button()
    st.caption("Outil d'information — n'est pas un conseiller en investissement agréé. Aucun ordre de bourse n'est passé.")

abonnements.handle_return(ctx)
pages[selected][1]()
ui.disclaimer()
