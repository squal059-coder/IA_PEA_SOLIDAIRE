import streamlit as st

from ia_pea import accounts, billing, session

FEATURES = [
    ("Questions IA / jour", "ai_daily", None),
    ("Portefeuilles", "max_portfolios", None),
    ("Alertes de cours", "max_alerts", None),
    ("Rapport PDF complet", "pdf_full", "bool"),
    ("Analyse IA approfondie", "ai_deep", "bool"),
    ("Performances avancées et indices", "perf_advanced", "bool"),
]


def handle_return(ctx):
    """Retour de Stripe Checkout : vérification serveur avant d'activer la formule."""
    sid = st.query_params.get("checkout")
    if not sid or ctx.mode != "compte":
        return
    try:
        plan, ref = billing.verify_checkout(sid, ctx.user)
        accounts.activate_subscription(ctx.engine, ctx.user["id"], plan, ref)
        st.success(f"Abonnement {plan} activé (mode test Stripe).")
    except billing.BillingError as e:
        st.error(str(e))
    st.query_params.clear()


def _card(col, plan, ctx):
    with col.container(border=True):
        st.subheader(plan["label"])
        price = plan["price_eur_month"]
        st.markdown(f"### {'0 €' if plan['name'] == 'gratuit' else (f'{price:.2f} € / mois' if price else 'Prix à venir')}")
        for label, key, kind in FEATURES:
            v = plan[key]
            st.markdown(f"- {label} : **{('Oui' if v else 'Non') if kind == 'bool' else v}**")
        if plan["name"] == "gratuit" or plan["name"] == ctx.plan["name"]:
            st.caption("Formule actuelle" if plan["name"] == ctx.plan["name"] else "Inclus à l'inscription")
        elif plan["name"] == "pro" or not billing.enabled():
            st.button("Bientôt disponible", key=f"sub_{plan['name']}_btn", disabled=True, width="stretch")
        elif ctx.mode != "compte":
            st.caption("Connectez-vous pour vous abonner.")
        elif st.button(f"Choisir {plan['label']} (test)", key=f"sub_{plan['name']}_btn", type="primary", width="stretch"):
            try:
                st.link_button("Continuer vers le paiement sécurisé Stripe (test)", billing.create_checkout(ctx.user, plan["name"]))
            except billing.BillingError as e:
                st.error(str(e))


def render():
    st.title("💳 Abonnements")
    ctx = session.current()
    st.write("Commencez gratuitement. Les formules payantes ajoutent des capacités, sans jamais promettre de rendement.")
    plans = accounts.list_plans(ctx.engine)
    cols = st.columns(len(plans))
    for col, plan in zip(cols, plans):
        _card(col, plan, ctx)
    st.caption("Paiements " + ("en MODE TEST Stripe : aucune somme réelle n'est prélevée." if billing.enabled()
                               else "non activés pour le moment.") + " Résiliation possible à tout moment depuis « Mon compte ».")
