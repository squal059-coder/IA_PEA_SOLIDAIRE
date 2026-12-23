import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ia_pea import accounts, session, ui


def _users(engine, me):
    rows = accounts.admin_users(engine)
    if not rows:
        st.info("Aucun utilisateur.")
        return
    df = pd.DataFrame(rows).rename(columns={"email": "E-mail", "name": "Nom", "role": "Rôle", "plan": "Formule", "status": "Statut",
                                            "created_at": "Créé le", "last_login": "Dernière connexion", "ia_30j": "Questions IA (30 j)",
                                            "portefeuilles": "Portefeuilles"})
    st.dataframe(df.drop(columns=["id"]), hide_index=True, width="stretch")
    st.caption("Aucune donnée financière n'est visible ici : seuls le profil et les volumes d'usage sont affichés.")
    labels = {r["id"]: r["email"] for r in rows}
    uid = st.selectbox("Utilisateur à modifier", list(labels), format_func=labels.get, key="adm_user")
    current = next(r for r in rows if r["id"] == uid)
    c = st.columns(3)
    plan = c[0].selectbox("Formule", [p["name"] for p in accounts.list_plans(engine)], key="adm_plan",
                          index=[p["name"] for p in accounts.list_plans(engine)].index(current["plan"]))
    role = c[1].selectbox("Rôle", accounts.ROLES, index=accounts.ROLES.index(current["role"]), key="adm_role")
    status = c[2].selectbox("Statut", accounts.STATUSES, index=accounts.STATUSES.index(current["status"]), key="adm_status")
    if st.button("Enregistrer", key="adm_save_user_btn"):
        if uid == me and (role != "admin" or status != "actif"):
            st.error("Vous ne pouvez pas retirer vos propres droits ni suspendre votre propre compte.")
        else:
            accounts.admin_update_user(engine, uid, plan=plan, role=role, status=status)
            st.success("Utilisateur mis à jour.")
            st.rerun()


def _plans(engine):
    df = pd.DataFrame(accounts.list_plans(engine))
    edited = st.data_editor(df, hide_index=True, disabled=["name"], key="adm_plans_editor", width="stretch")
    st.caption("price_eur_month : prix prévu, non utilisé tant que les paiements ne sont pas activés.")
    if st.button("Enregistrer les formules", key="adm_save_plans_btn"):
        for r in edited.to_dict("records"):
            accounts.update_plan(engine, r["name"], **{k: (None if pd.isna(v) else v) for k, v in r.items() if k != "name"})
        st.success("Formules mises à jour.")


def _ai(engine):
    s = accounts.get_settings(engine)
    c = st.columns(3)
    cap = c[0].number_input("Plafond global (questions IA / jour)", min_value=0, value=int(s["ai_global_daily_cap"]), key="adm_cap")
    gap = c[1].number_input("Délai minimal entre 2 questions (s)", min_value=0, value=int(s["ai_min_interval_s"]), key="adm_gap")
    price = c[2].number_input("Coût estimé (€ / 1000 jetons)", min_value=0.0, value=float(s["ai_cost_per_1k_tokens_eur"]),
                              format="%.4f", key="adm_price")
    if st.button("Enregistrer les réglages IA", key="adm_save_ai_btn"):
        for k, v in (("ai_global_daily_cap", cap), ("ai_min_interval_s", gap), ("ai_cost_per_1k_tokens_eur", price)):
            accounts.set_setting(engine, k, v)
        st.success("Réglages enregistrés.")
    stats = pd.DataFrame(accounts.ai_daily_stats(engine))
    if stats.empty:
        st.info("Aucune requête IA sur 30 jours.")
        return
    stats["jetons_estimes"] = (stats["caracteres"] / 4).round()
    stats["cout_estime_eur"] = (stats["jetons_estimes"] / 1000 * price).round(4)
    daily = stats.groupby("day")[["requetes", "cout_estime_eur"]].sum()
    fig = go.Figure(go.Bar(x=daily.index, y=daily["requetes"], marker_color="#ff9900", name="Requêtes"))
    st.plotly_chart(ui.dark_layout(fig, 280), width="stretch")
    st.dataframe(stats, hide_index=True, width="stretch")
    st.metric("Coût estimé sur 30 jours", f"{stats['cout_estime_eur'].sum():.2f} €")
    st.caption("Estimation : 1 jeton ≈ 4 caractères. Avec les offres gratuites de Gemini et Groq, le coût réel est de 0 €.")


def _subscriptions(engine):
    rows = accounts.list_subscriptions(engine)
    if not rows:
        st.info("Aucun abonnement. Les paiements ne sont pas activés (mode test Stripe uniquement, sur configuration).")
        return
    st.dataframe(pd.DataFrame(rows).drop(columns=["user_id"]), hide_index=True, width="stretch")
    active = {r["user_id"]: r["email"] for r in rows if r["status"] in ("actif", "résiliation demandée")}
    if active:
        uid = st.selectbox("Mettre fin à l'abonnement de", list(active), format_func=active.get, key="adm_sub_user")
        if st.button("Terminer l'abonnement (retour Gratuit)", key="adm_sub_end_btn"):
            accounts.end_subscription(engine, uid)
            st.rerun()


def render():
    st.title("🛡️ Administration")
    ctx = session.current()
    if not ctx.is_admin:
        st.error("Accès réservé aux administrateurs.")
        return
    tabs = st.tabs(["Utilisateurs", "Formules", "Abonnements", "Consommation IA", "Statistiques"])
    with tabs[0]:
        _users(ctx.engine, ctx.user["id"])
    with tabs[1]:
        _plans(ctx.engine)
    with tabs[2]:
        _subscriptions(ctx.engine)
    with tabs[3]:
        _ai(ctx.engine)
    with tabs[4]:
        stats = accounts.anonymous_stats(ctx.engine)
        cols = st.columns(4)
        for i, (k, v) in enumerate(stats.items()):
            cols[i % 4].metric(k, v)
        st.caption("Statistiques agrégées et anonymes.")
