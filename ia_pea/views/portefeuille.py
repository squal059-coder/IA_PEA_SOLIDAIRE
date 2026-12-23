import plotly.graph_objects as go
import streamlit as st

from ia_pea import accounts, data, portfolio, session, ui
from ia_pea.storage import create_portfolio, delete_portfolio, list_portfolios
from ia_pea.views import perf_view, portefeuille_ops


def _eur(v):
    return "—" if v is None else f"{v:,.2f} €".replace(",", " ")


def mode_banner(ctx):
    if ctx.mode == "compte":
        st.success(f"🔒 Connecté : {ctx.user['email']} · formule {ctx.plan['label']} · données privées sauvegardées.")
    elif ctx.mode == "local":
        st.success("🔒 Mode local : données sauvegardées sur cet ordinateur, jamais envoyées en ligne.")
    else:
        st.warning("🧪 Mode démonstration : portefeuille fictif aux cours réels, propre à votre session et effacé à la fermeture. "
                   "Connectez-vous pour sauvegarder votre propre portefeuille.")


def _selector(ctx):
    pfs = list_portfolios(ctx.engine, ctx.user["id"])
    names = {p["id"]: p["name"] for p in pfs}
    c1, c2 = st.columns([3, 1])
    pid = c1.selectbox("Portefeuille", list(names), format_func=names.get, key="portfolio_id")
    with c2.popover("Gérer", width="stretch"):
        if len(pfs) < ctx.plan["max_portfolios"]:
            name = st.text_input("Nom du nouveau portefeuille", key="pf_new_name")
            if st.button("Créer", key="pf_create_btn") and name.strip():
                st.session_state["portfolio_id"] = create_portfolio(ctx.engine, ctx.user["id"], name.strip(), accounts.now_iso())
                st.rerun()
        else:
            st.caption(f"Formule {ctx.plan['label']} : {ctx.plan['max_portfolios']} portefeuille(s) maximum.")
        if len(pfs) > 1 and st.button("Supprimer ce portefeuille", key="pf_delete_btn"):
            delete_portfolio(ctx.engine, ctx.user["id"], pid)
            st.session_state.pop("portfolio_id", None)
            st.rerun()


def _metrics(tot):
    c = st.columns(3)
    c[0].metric("Valeur actuelle", _eur(tot["valeur"]))
    c[1].metric("Montant investi", _eur(tot["investi"]))
    c[2].metric("Plus/moins-value latente", _eur(tot["pv"]), None if tot["pv_pct"] is None else f"{tot['pv_pct']:+.2f} %")
    c = st.columns(3)
    c[0].metric("Plus/moins-values réalisées", _eur(tot["realise"]))
    c[1].metric("Dividendes perçus", _eur(tot["dividendes"]))
    c[2].metric("Performance totale", _eur(tot["pv"] + tot["realise"] + tot["dividendes"]))


def _table(valued):
    df = valued[["ticker", "nom", "quantite", "pru", "cours", "date_cours", "valeur", "pv", "pv_pct"]].copy()
    df.columns = ["Symbole", "Nom", "Quantité", "PRU (€)", "Cours (€)", "Date du cours", "Valeur (€)", "+/- value (€)", "+/- value (%)"]
    st.dataframe(df.round(2), hide_index=True, width="stretch")


def _pie(labels, values, title):
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.55, textinfo="label+percent",
                           marker=dict(colors=["#ff9900", "#00d4ff", "#00e676", "#b388ff", "#ff5252", "#ffd54f"])))
    fig.update_layout(title=title)
    return ui.dark_layout(fig, 320)


def _diversification(valued):
    d = portfolio.diversification(valued)
    if not d:
        return
    st.subheader("Diversification et risques")
    c1, c2 = st.columns(2)
    c1.plotly_chart(_pie(d["poids"]["ticker"], d["poids"]["poids"], "Par ligne"), width="stretch")
    c2.plotly_chart(_pie(d["zones"].index, d["zones"].values, "Par zone"), width="stretch")
    st.caption(f"Nombre de lignes équivalentes : {d['lignes_equivalentes']:.1f} "
               "(1 = tout sur une ligne ; plus le nombre est élevé, plus le portefeuille est réparti).")
    for c in d["constats"] or ["Aucune concentration excessive détectée selon les seuils indicatifs."]:
        st.markdown(f"- {c}")


def _triggered_alerts(store):
    for a in store.alerts().to_dict("records"):
        q = data.get_quote(a["ticker"])
        if not q["error"] and portfolio.alert_triggered(a["sens"], a["seuil"], q["price"]):
            st.error(f"🔔 {a['ticker']} : cours {q['price']:.2f} {'≥' if a['sens'] == '>=' else '≤'} seuil {a['seuil']:.2f} (clôture du {q['market_date']})")


def _synthese(store, tx):
    _triggered_alerts(store)
    pos = portfolio.positions(tx)
    valued, fetched = portfolio.valuate(pos)
    if valued.empty:
        st.info("Aucune position ouverte. Ajoutez un achat dans l'onglet « Opérations ».")
        return
    tot = portfolio.totals(valued, pos)
    _metrics(tot)
    if tot["incomplet"]:
        st.warning("Certains cours sont indisponibles : ces lignes sont exclues des totaux.")
    c1, c2 = st.columns([3, 1])
    with c1:
        if fetched:
            ui.source_caption(fetched, ", ".join(sorted(set(valued["date_cours"]))))
    if c2.button("🔄 Actualiser les cours", key="pf_refresh_btn"):
        data.get_history.clear()
        st.rerun()
    _table(valued)
    _diversification(valued)


def render():
    st.title("💼 Portefeuille PEA")
    ctx = session.current()
    if ctx.mode == "suspendu":
        st.error("Compte suspendu. Contactez l'administrateur.")
        return
    mode_banner(ctx)
    store = session.get_store(ctx)
    _selector(ctx)
    tx = store.transactions()
    tabs = st.tabs(["Synthèse", "Performances", "Opérations", "Dividendes", "Alertes", "Import / Export"])
    with tabs[0]:
        _synthese(store, tx)
    with tabs[1]:
        perf_view.render(tx, ctx.plan["perf_advanced"])
    with tabs[2]:
        portefeuille_ops.operations(store, tx)
    with tabs[3]:
        portefeuille_ops.dividends(store, tx)
    with tabs[4]:
        portefeuille_ops.alerts(store, ctx.plan["max_alerts"])
    with tabs[5]:
        portefeuille_ops.import_export(store, tx)
