import os

import streamlit as st

DISCLAIMER = (
    "IA PEA Solidaire est un outil d'information et d'aide à la réflexion. "
    "Il ne constitue pas un conseil en investissement personnalisé. "
    "Les performances passées ne préjugent pas des performances futures. "
    "Tout investissement comporte un risque de perte en capital."
)


def get_setting(name, default=None):
    """Lit un paramètre dans les variables d'environnement puis dans st.secrets."""
    value = os.environ.get(name)
    if value:
        return value
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default
