import streamlit as st

from ia_pea.config import get_setting


def auth_configured():
    try:
        auth = st.secrets.get("auth")
    except Exception:
        return False
    return bool(auth and auth.get("cookie_secret") and (auth.get("google") or auth.get("client_id")))


def current_identity():
    """Identité vérifiée par Google (via st.login), ou None."""
    if not auth_configured() or not st.user.is_logged_in:
        return None
    email = st.user.get("email")
    if not email or st.user.get("email_verified") is False:
        return None
    return {"email": email, "name": st.user.get("name", "")}


def local_mode():
    return str(get_setting("STORAGE_MODE", "demo")).lower() == "local" and not auth_configured()


def login_button():
    if st.button("Se connecter avec Google", key="login_google_btn", type="primary", width="stretch"):
        st.login("google") if "google" in st.secrets["auth"] else st.login()


def logout_button():
    if st.button("Se déconnecter", key="logout_btn", width="stretch"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.logout()
