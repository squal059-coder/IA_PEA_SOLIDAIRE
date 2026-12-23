import streamlit as st

from ia_pea import accounts, ai, auth, billing, db, session


def _profile(ctx):
    u, p = ctx.user, ctx.plan
    c = st.columns(3)
    c[0].metric("Formule", p["label"])
    left, total = ai.remaining(ctx)
    c[1].metric("Questions IA restantes aujourd'hui", f"{max(left, 0)}/{total}")
    c[2].metric("Alertes / portefeuilles max.", f"{p['max_alerts']} / {p['max_portfolios']}")
    st.caption(f"Compte : {u['email']} · rôle {u['role']} · créé le {u['created_at'][:10]}")


def _plans(engine):
    st.subheader("Formules")
    rows = [{"Formule": p["label"], "Questions IA / jour": p["ai_daily"], "Portefeuilles": p["max_portfolios"], "Alertes": p["max_alerts"],
             "Rapport PDF complet": "Oui" if p["pdf_full"] else "Simplifié", "Analyse IA approfondie": "Oui" if p["ai_deep"] else "Non",
             "Performances avancées": "Oui" if p["perf_advanced"] else "Non"} for p in accounts.list_plans(engine)]
    st.dataframe(rows, hide_index=True, width="stretch")
    st.caption("Les abonnements payants ne sont pas encore ouverts.")


def _subscription(ctx):
    sub = accounts.active_subscription(ctx.engine, ctx.user["id"])
    if not sub:
        return
    if billing.enabled():
        try:
            if billing.is_ended(sub["provider_ref"]):
                accounts.end_subscription(ctx.engine, ctx.user["id"])
                st.info("Votre abonnement est terminé : retour à la formule Gratuit.")
                return
        except billing.BillingError as e:
            st.caption(str(e))
    st.subheader("Mon abonnement")
    st.write(f"Formule {sub['plan']} · statut : {sub['status']} · depuis le {sub['started_at'][:10]}")
    if sub["status"] == "actif" and st.button("Résilier mon abonnement", key="sub_cancel_btn"):
        try:
            billing.cancel_at_period_end(sub["provider_ref"]) if billing.enabled() else None
            accounts.request_cancel(ctx.engine, ctx.user["id"])
            st.success("Résiliation enregistrée : la formule reste active jusqu'à la fin de la période en cours.")
            st.rerun()
        except billing.BillingError as e:
            st.error(str(e))


def _consents(ctx):
    st.subheader("Alertes par e-mail")
    current = accounts.get_consent(ctx.engine, ctx.user["id"])
    choice = st.toggle(f"J'accepte de recevoir mes alertes de cours par e-mail à {ctx.user['email']}", value=current, key="consent_email")
    if choice != current:
        accounts.set_consent(ctx.engine, ctx.user["id"], choice)
        st.success("Préférence enregistrée." if choice else "Vous ne recevrez plus d'e-mails d'alerte.")
    st.caption("Consentement révocable à tout moment. Un seul e-mail par alerte et par jour, après la clôture.")


def _rgpd(ctx):
    st.subheader("Mes données personnelles (RGPD)")
    st.download_button("⬇️ Exporter toutes mes données (JSON)", accounts.export_user_data(ctx.engine, ctx.user["id"]).encode("utf-8"),
                       "mes_donnees_ia_pea.json", "application/json", key="account_export_btn")
    with st.expander("Supprimer mon compte et toutes mes données"):
        st.warning("Action définitive : portefeuilles, opérations, alertes et profil seront effacés.")
        confirm = st.text_input("Tapez SUPPRIMER pour confirmer", key="account_delete_confirm")
        if st.button("Supprimer définitivement", key="account_delete_btn", disabled=confirm != "SUPPRIMER"):
            accounts.delete_user(ctx.engine, ctx.user["id"])
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.success("Compte supprimé.")
            if auth.auth_configured():
                st.logout()


def render():
    st.title("👤 Mon compte")
    ctx = session.current()
    if ctx.mode == "demo":
        st.info("Vous utilisez la démonstration. Connectez-vous avec Google pour créer votre compte et sauvegarder vos données."
                if auth.auth_configured() else "Connexion Google non configurée : l'application fonctionne en démonstration.")
        _plans(db.main_engine())
        return
    if ctx.mode == "suspendu":
        st.error("Compte suspendu. Vous pouvez néanmoins exporter ou supprimer vos données.")
    _profile(ctx)
    _subscription(ctx)
    _consents(ctx)
    _plans(ctx.engine)
    _rgpd(ctx)
    st.caption("Données hébergées : base Neon (UE recommandée) ou fichier local. Aucune donnée n'est revendue. "
               "Politique de confidentialité et mentions légales à faire valider avant commercialisation.")
