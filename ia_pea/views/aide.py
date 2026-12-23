import streamlit as st

from ia_pea.config import get_setting

FAQ = [
    ("IA PEA Solidaire est-il un conseiller financier ?",
     "Non. C'est un outil d'information et de pédagogie. Il ne fournit pas de conseil en investissement personnalisé, "
     "ne passe aucun ordre et ne garantit aucun rendement. Pour une décision, consultez un professionnel agréé (CIF ou PSI)."),
    ("D'où viennent les données ?",
     "Les cours proviennent de Yahoo Finance (cours différés), les actualités de Google Actualités et Yahoo Finance. "
     "Chaque donnée affiche sa source et sa date."),
    ("Mes données sont-elles privées ?",
     "Oui. Chaque portefeuille est rattaché à votre compte Google et isolé des autres utilisateurs. "
     "Les administrateurs ne voient aucune donnée financière. Vous pouvez exporter ou supprimer vos données à tout moment."),
    ("Comment fonctionne l'assistant IA ?",
     "Il répond en français à partir des données réelles affichées dans l'application. Ses réponses sont générées par une IA "
     "et peuvent contenir des erreurs : vérifiez toujours les informations importantes."),
    ("Quelle est la différence entre les formules ?",
     "La formule Gratuit permet 5 questions IA par jour, 1 portefeuille et 3 alertes. Premium étend ces limites et ajoute "
     "les analyses approfondies, les performances avancées et les rapports PDF complets. Voir la page Abonnements."),
    ("Comment résilier ?", "Depuis « Mon compte », bouton « Résilier mon abonnement ». La formule reste active jusqu'à la fin de la période payée."),
    ("Comment savoir si un ETF est éligible au PEA ?",
     "L'application indique un statut indicatif. Vérifiez toujours le DIC/KID de l'émetteur avant d'investir."),
]


def render():
    st.title("❓ Aide et contact")
    for q, a in FAQ:
        with st.expander(q):
            st.write(a)
    st.subheader("Contact")
    email = get_setting("CONTACT_EMAIL")
    if email:
        st.markdown(f"Écrivez-nous : [{email}](mailto:{email}) — réponse sous 72 h ouvrées.")
    else:
        st.info("Adresse de contact à configurer (CONTACT_EMAIL).")
    st.caption("Pour exercer vos droits RGPD (accès, rectification, suppression), utilisez « Mon compte » ou écrivez à l'adresse ci-dessus.")
